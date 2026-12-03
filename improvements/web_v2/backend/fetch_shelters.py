"""
Load possible flood shelters (schools, colleges, community halls, shelters, town halls)
from OpenStreetMap into the shelters table, with the flood risk of the spot each stands on.

Run from this folder:  ..\\..\\..\\backend\\.venv\\Scripts\\python fetch_shelters.py
"""
import json
import urllib.parse
import urllib.request

from main import get_cursor, MIN_LAT, MIN_LON, MAX_LAT, MAX_LON

KINDS = 'school|college|community_centre|shelter|townhall'
QUERY = f"""
[out:json][timeout:120];
nwr["amenity"~"^({KINDS})$"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
out center;
"""

MIRRORS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
           'https://overpass.private.coffee/api/interpreter']

elements = None
for url in MIRRORS:  # public Overpass servers are often busy; try the next one
    req = urllib.request.Request(url, data=urllib.parse.urlencode({'data': QUERY}).encode(),
                                 headers={'User-Agent': 'ernakulam-flood-webgis/1.0 (course project)'})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            elements = json.load(r)['elements']
        break
    except urllib.error.URLError as e:
        print(f'{url}: {e}')
if elements is None:
    raise SystemExit('All Overpass servers failed - try again later.')

rows = []
for e in elements:
    lat, lon = (e['lat'], e['lon']) if 'lat' in e else (e['center']['lat'], e['center']['lon'])
    tags = e.get('tags', {})
    rows.append((f"{e['type']}/{e['id']}", tags.get('name') or tags.get('name:en'), tags['amenity'], lon, lat))

with get_cursor() as cur:
    for osm_id, name, kind, lon, lat in rows:
        cur.execute(
            """
            INSERT INTO shelters (osm_id, name, kind, geom)
            VALUES (%s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))
            ON CONFLICT (osm_id) DO UPDATE SET name = EXCLUDED.name, kind = EXCLUDED.kind, geom = EXCLUDED.geom
            """,
            (osm_id, name, kind, lon, lat),
        )
    # Keep only shelters inside the study area, then record the risk zone each one stands in
    cur.execute("DELETE FROM shelters s WHERE NOT EXISTS (SELECT 1 FROM boundary b WHERE ST_Intersects(b.geom, s.geom))")
    cur.execute("""
        UPDATE shelters s SET risk = (
            SELECT z.risk FROM flood_risk_zones z WHERE ST_Intersects(z.geom, s.geom) LIMIT 1)
    """)
    cur.execute("SELECT kind, count(*) AS n, count(*) FILTER (WHERE risk <= 2) AS safe FROM shelters GROUP BY kind ORDER BY n DESC")
    for r in cur.fetchall():
        print(f"{r['kind']:18s} {r['n']:5d} total, {r['safe']:5d} in low/moderate risk zones")
