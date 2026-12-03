"""
Ernakulam Flood Risk & Community Reporting - FastAPI backend.

Run from the backend folder:
    .venv\\Scripts\\uvicorn main:app --reload
Then open http://localhost:8000 (web map) and http://localhost:8000/docs (API docs).
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

load_dotenv(BASE_DIR / ".env")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "change_me")
GEOSERVER_URL = os.getenv("GEOSERVER_URL", "http://localhost:8080/geoserver")
PROB_LAYER = os.getenv("PROB_LAYER", "flood_v2:flood_probability_v2")  # raster read by /api/predict
GEONODE_GEOSERVER_URL = os.getenv("GEONODE_GEOSERVER_URL", "http://localhost:8081/geoserver")
# Map workspaces the proxy may reach, and the GeoServer that holds each one
WMS_TARGETS = {"flood": GEOSERVER_URL, "flood_v2": GEOSERVER_URL, "geonode": GEONODE_GEOSERVER_URL}
LOW_PROBABILITY = 0.05  # reports below this ML probability are flagged for review

SEVERITIES = {"low", "medium", "high", "severe"}
STATUSES = {"pending", "verified", "rejected", "resolved"}
ALLOWED_PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_PHOTO_BYTES = 5 * 1024 * 1024

# Study-area bounding box (from boundary layer), used to reject reports far outside Ernakulam.
MIN_LON, MIN_LAT, MAX_LON, MAX_LAT = 76.17, 10.03, 76.69, 10.31

app = FastAPI(title="Ernakulam Flood Reporting API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@contextmanager
def get_cursor():
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "ernakulam_flood"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            yield cur
        conn.commit()
    finally:
        conn.close()


def require_admin(token: Optional[str]):
    if token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid admin token")


def row_to_feature(row: dict) -> dict:
    props = {k: v for k, v in row.items() if k not in ("lon", "lat")}
    for k in ("created_at", "verified_at"):
        if props.get(k):
            props[k] = props[k].isoformat()
    if props.get("photo_path"):
        props["photo_url"] = f"/uploads/{props['photo_path']}"
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [row["lon"], row["lat"]]},
        "properties": props,
    }


REPORT_COLUMNS = """
    id, reporter_name, description, depth_cm, severity, photo_path, status,
    admin_note, risk, ml_probability, needs_review, review_reason, on_map, created_at, verified_at,
    ST_X(geom) AS lon, ST_Y(geom) AS lat
"""


def ml_probability_at(lat: float, lon: float) -> Optional[float]:
    """Flood probability (0-1) of the ML model at a point, read from the GeoServer raster layer."""
    d = 0.0001
    params = urllib.parse.urlencode({
        "service": "WMS", "version": "1.1.1", "request": "GetFeatureInfo",
        "layers": PROB_LAYER, "query_layers": PROB_LAYER,
        "info_format": "application/json", "srs": "EPSG:4326",
        "bbox": f"{lon - d},{lat - d},{lon + d},{lat + d}",
        "width": 3, "height": 3, "x": 1, "y": 1,
    })
    try:
        with urllib.request.urlopen(f"{GEOSERVER_URL}/{PROB_LAYER.split(':')[0]}/wms?{params}", timeout=10) as r:
            features = json.load(r).get("features", [])
    except (urllib.error.URLError, ValueError):
        return None
    if not features:
        return None
    value = next(iter(features[0]["properties"].values()), None)
    return round(float(value), 3) if value is not None and value >= 0 else None


# ---------- Module 3: community reporting ----------

@app.post("/api/reports", status_code=201)
async def create_report(
    lat: float = Form(...),
    lon: float = Form(...),
    severity: str = Form(...),
    depth_cm: Optional[int] = Form(None),
    description: Optional[str] = Form(None),
    reporter_name: Optional[str] = Form(None),
    phone: Optional[str] = Form(None),
    photo: Optional[UploadFile] = File(None),
):
    if severity not in SEVERITIES:
        raise HTTPException(400, f"severity must be one of {sorted(SEVERITIES)}")
    if not (MIN_LON <= lon <= MAX_LON and MIN_LAT <= lat <= MAX_LAT):
        raise HTTPException(400, "Location is outside the study area")
    if depth_cm is not None and depth_cm < 0:
        raise HTTPException(400, "depth_cm cannot be negative")

    photo_path = None
    if photo and photo.filename:
        ext = ALLOWED_PHOTO_TYPES.get(photo.content_type)
        if not ext:
            raise HTTPException(400, "Photo must be JPEG, PNG or WebP")
        data = await photo.read()
        if len(data) > MAX_PHOTO_BYTES:
            raise HTTPException(400, "Photo must be smaller than 5 MB")
        photo_path = f"{uuid.uuid4().hex}{ext}"
        (UPLOAD_DIR / photo_path).write_bytes(data)

    ml_probability = await run_in_threadpool(ml_probability_at, lat, lon)
    needs_review = ml_probability is not None and ml_probability < LOW_PROBABILITY
    review_reason = (f"Model gives this spot only {ml_probability:.1%} flood probability - check the photo"
                     if needs_review else None)

    with get_cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO flood_reports
                (reporter_name, phone, description, depth_cm, severity, photo_path, ml_probability,
                 needs_review, review_reason, geom)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))
            RETURNING {REPORT_COLUMNS}
            """,
            (reporter_name, phone, description, depth_cm, severity, photo_path, ml_probability,
             needs_review, review_reason, lon, lat),
        )
        return row_to_feature(cur.fetchone())


@app.get("/api/predict")
def predict(lat: float, lon: float):
    """Flood risk at a point: ML probability (Random Forest) and the QGIS weighted-overlay risk class."""
    if not (MIN_LON <= lon <= MAX_LON and MIN_LAT <= lat <= MAX_LAT):
        raise HTTPException(400, "Location is outside the study area")
    with get_cursor() as cur:
        cur.execute(
            "SELECT risk FROM flood_risk_zones WHERE ST_Intersects(geom, ST_SetSRID(ST_MakePoint(%s, %s), 4326)) LIMIT 1",
            (lon, lat),
        )
        row = cur.fetchone()
    return {
        "lat": lat,
        "lon": lon,
        "ml_probability": ml_probability_at(lat, lon),
        "ml_model": "Random Forest v2 (spatially cross-validated, retrained with verified reports)",
        "risk": row["risk"] if row else None,
    }


@app.get("/api/reports")
def list_reports(status: Optional[str] = None):
    """GeoJSON of reports. Public map uses ?status=public (verified and not hidden); admin passes ?status=all."""
    status = status or "public"
    with get_cursor() as cur:
        if status == "all":
            cur.execute(f"SELECT {REPORT_COLUMNS} FROM flood_reports ORDER BY created_at DESC")
        elif status == "public":
            cur.execute(f"SELECT {REPORT_COLUMNS} FROM flood_reports WHERE status = 'verified' AND on_map "
                        "ORDER BY created_at DESC")
        elif status in STATUSES:
            cur.execute(
                f"SELECT {REPORT_COLUMNS} FROM flood_reports WHERE status = %s ORDER BY created_at DESC",
                (status,),
            )
        else:
            raise HTTPException(400, "Unknown status")
        return {"type": "FeatureCollection", "features": [row_to_feature(r) for r in cur.fetchall()]}


# ---------- Module 4: admin ----------

class StatusUpdate(BaseModel):
    status: str
    admin_note: Optional[str] = None


@app.patch("/api/reports/{report_id}")
def update_report(report_id: int, body: StatusUpdate, x_admin_token: Optional[str] = Header(None)):
    require_admin(x_admin_token)
    if body.status not in STATUSES:
        raise HTTPException(400, f"status must be one of {sorted(STATUSES)}")
    with get_cursor() as cur:
        cur.execute(
            f"""
            UPDATE flood_reports
            SET status = %s,
                admin_note = COALESCE(%s, admin_note),
                verified_at = CASE WHEN %s IN ('verified', 'rejected') THEN now() ELSE verified_at END
            WHERE id = %s
            RETURNING {REPORT_COLUMNS}
            """,
            (body.status, body.admin_note, body.status, report_id),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "Report not found")
        return row_to_feature(row)


class MapUpdate(BaseModel):
    on_map: bool


@app.patch("/api/reports/{report_id}/map")
def set_report_on_map(report_id: int, body: MapUpdate, x_admin_token: Optional[str] = Header(None)):
    """Show or hide a report on the public map; its status is not changed."""
    require_admin(x_admin_token)
    with get_cursor() as cur:
        cur.execute(f"UPDATE flood_reports SET on_map = %s WHERE id = %s RETURNING {REPORT_COLUMNS}",
                    (body.on_map, report_id))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "Report not found")
        return row_to_feature(row)


@app.delete("/api/reports/{report_id}", status_code=204)
def delete_report(report_id: int, x_admin_token: Optional[str] = Header(None)):
    require_admin(x_admin_token)
    with get_cursor() as cur:
        cur.execute("DELETE FROM flood_reports WHERE id = %s RETURNING photo_path", (report_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "Report not found")
    if row["photo_path"]:
        (UPLOAD_DIR / row["photo_path"]).unlink(missing_ok=True)


@app.get("/api/zones")
def list_zones():
    """Zone-wise exposure (built by build_zones.py): people, buildings and roads at risk per locality."""
    with get_cursor() as cur:
        cur.execute("SELECT to_regclass('zones') IS NOT NULL AS ok")
        if not cur.fetchone()["ok"]:
            raise HTTPException(404, "Zone statistics not built yet - run backend/build_zones.py")
        cur.execute("SELECT *, ST_AsGeoJSON(geom, 5) AS geojson FROM zones ORDER BY rank")
        rows = cur.fetchall()
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": json.loads(r["geojson"]),
         "properties": {k: v for k, v in r.items() if k not in ("geom", "geojson")}}
        for r in rows]}


@app.get("/api/stats")
def stats():
    with get_cursor() as cur:
        cur.execute("SELECT status, count(*) AS n FROM flood_reports GROUP BY status")
        by_status = {r["status"]: r["n"] for r in cur.fetchall()}
        cur.execute("SELECT severity, count(*) AS n FROM flood_reports GROUP BY severity")
        by_severity = {r["severity"]: r["n"] for r in cur.fetchall()}
        cur.execute("SELECT risk, buildings FROM buildings_by_risk")
        buildings = cur.fetchall()
        cur.execute("SELECT risk, length_km FROM roads_by_risk")
        roads = [{"risk": r["risk"], "length_km": float(r["length_km"])} for r in cur.fetchall()]
    return {
        "reports_by_status": by_status,
        "reports_by_severity": by_severity,
        "buildings_by_risk": buildings,
        "roads_by_risk": roads,
    }


@app.get("/api/health")
def health():
    with get_cursor() as cur:
        cur.execute("SELECT PostGIS_Version() AS postgis")
        return {"status": "ok", **cur.fetchone()}


# ---------- Early warning (#9) ----------

# IMD 24-hour rainfall categories (mm), highest first
RAIN_LEVELS = [(204.5, "extremely heavy", "red"), (115.6, "very heavy", "orange"), (64.5, "heavy", "yellow")]
_forecast = {"at": 0.0, "data": None}


@app.get("/api/alerts")
def alerts():
    """3-day rainfall forecast (Open-Meteo) with an IMD warning level per day; cached for 30 minutes."""
    if time.time() - _forecast["at"] > 1800:
        # shortcut: one forecast point at the centre of the study area; use a grid if rain varies a lot across it
        url = ("https://api.open-meteo.com/v1/forecast?latitude=10.17&longitude=76.43"
               "&daily=precipitation_sum&timezone=Asia%2FKolkata&forecast_days=3")
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                daily = json.load(r)["daily"]
            _forecast.update(at=time.time(), data=daily)
        except (urllib.error.URLError, KeyError, ValueError):
            if _forecast["data"] is None:
                raise HTTPException(502, "Rainfall forecast is unavailable")
    daily = _forecast["data"]
    days = []
    for date, rain in zip(daily["time"], daily["precipitation_sum"]):
        rain = rain or 0.0
        name, color = next(((n, c) for limit, n, c in RAIN_LEVELS if rain >= limit), (None, "green"))
        days.append({"date": date, "rain_mm": rain, "level": name, "color": color})
    worst = next((d for _, n, _ in RAIN_LEVELS for d in days if d["level"] == n), None)
    message = (f"{worst['level'].capitalize()} rain forecast on {worst['date']} ({worst['rain_mm']:.0f} mm). "
               "Areas with high flood probability may flood." if worst else "No heavy rain in the next 3 days.")
    return {"source": "Open-Meteo forecast, IMD rainfall categories", "days": days,
            "alert": worst is not None, "message": message}


# ---------- Shelters and safe routes (#10) ----------

@app.get("/api/shelters")
def list_shelters():
    with get_cursor() as cur:
        cur.execute("SELECT id, name, kind, risk, ST_X(geom) AS lon, ST_Y(geom) AS lat FROM shelters")
        rows = cur.fetchall()
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
         "properties": {"id": r["id"], "name": r["name"], "kind": r["kind"], "risk": r["risk"],
                        "safe": r["risk"] is not None and r["risk"] <= 2}}
        for r in rows]}


ROUTE_EDGES = "SELECT id, source, target, cost, cost AS reverse_cost FROM road_edges_noded"


@app.get("/api/route-to-shelter")
def route_to_shelter(lat: float, lon: float):
    """Road route to the nearest shelter in a low/moderate risk zone, avoiding high-risk roads where possible."""
    if not (MIN_LON <= lon <= MAX_LON and MIN_LAT <= lat <= MAX_LAT):
        raise HTTPException(400, "Location is outside the study area")
    point = "ST_SetSRID(ST_MakePoint(%s, %s), 4326)"
    with get_cursor() as cur:
        cur.execute(f"SELECT id FROM road_edges_noded_vertices_pgr ORDER BY the_geom <-> {point} LIMIT 1", (lon, lat))
        start = cur.fetchone()["id"]
        cur.execute(f"""
            SELECT s.id, s.name, s.kind, s.risk, ST_X(s.geom) AS lon, ST_Y(s.geom) AS lat,
                   (SELECT v.id FROM road_edges_noded_vertices_pgr v ORDER BY v.the_geom <-> s.geom LIMIT 1) AS vid
            FROM shelters s WHERE s.risk <= 2
            ORDER BY s.geom <-> {point} LIMIT 5
        """, (lon, lat))
        candidates = {r["vid"]: r for r in cur.fetchall()}
        if not candidates:
            raise HTTPException(404, "No safe shelter found")
        cur.execute("SELECT end_vid, agg_cost FROM pgr_dijkstraCost(%s, %s::bigint, %s::bigint[], directed := false) "
                    "ORDER BY agg_cost LIMIT 1", (ROUTE_EDGES, start, list(candidates)))
        best = cur.fetchone()
        if not best:
            raise HTTPException(404, "No road route to a safe shelter from here")
        cur.execute("""
            SELECT ST_AsGeoJSON(ST_LineMerge(ST_Collect(e.geom ORDER BY d.seq))) AS geojson,
                   sum(e.length_m) AS length_m,
                   coalesce(sum(e.length_m) FILTER (WHERE e.risk >= 4), 0) AS risky_m
            FROM pgr_dijkstra(%s, %s::bigint, %s::bigint, directed := false) d
            JOIN road_edges_noded e ON e.id = d.edge
        """, (ROUTE_EDGES, start, best["end_vid"]))
        route = cur.fetchone()
    shelter = candidates[best["end_vid"]]
    return {
        "shelter": {k: shelter[k] for k in ("id", "name", "kind", "risk", "lat", "lon")},
        "route": json.loads(route["geojson"]) if route["geojson"] else None,
        "length_km": round((route["length_m"] or 0) / 1000, 2),
        "high_risk_km": round(route["risky_m"] / 1000, 2),
    }


# Pass map requests through to GeoServer, so phones only need this one address (works over https tunnels).
@app.get("/geoserver/{workspace}/wms")
def geoserver_wms(workspace: str, request: Request):
    if workspace not in WMS_TARGETS:
        raise HTTPException(404, "Unknown map workspace")
    url = f"{WMS_TARGETS[workspace]}/{workspace}/wms?{request.url.query}"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return Response(content=r.read(), media_type=r.headers.get("Content-Type"))
    except urllib.error.URLError:
        raise HTTPException(502, "GeoServer is not running")


# Photos, then the web/mobile/admin pages (mounted last so /api routes win).
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
