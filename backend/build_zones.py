"""
Zone-wise flood exposure for the admin dashboard.

Zones = localities around each OSM town/village (Voronoi cells clipped to the study area), because
OSM has no panchayat/village boundaries here. For each zone it counts people, buildings and roads
in the GIS high-risk zones (QGIS overlay, risk 4-5) and in the predicted future flood area
(v2 ML model, probability > 0.5), and stores the result in the `zones` table.

Run from the project folder with the ML environment (needs rasterio/geopandas):
    ml\\.venv\\Scripts\\python backend\\build_zones.py
"""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

os.environ.pop('PROJ_LIB', None)  # PostgreSQL's old PROJ database breaks rasterio
import geopandas as gpd
import numpy as np
import psycopg2
import rasterio
from dotenv import load_dotenv
from rasterio import features
from rasterio.warp import Resampling, reproject
from shapely import voronoi_polygons
from shapely.geometry import MultiPoint

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'processed'
GRID = DATA / 'ernakulam_flood_dataset_2018.tif'
PROB = ROOT / 'improvements' / 'ml_v2' / 'outputs' / 'flood_probability_v2.tif'
EVENTS = ROOT / 'improvements' / 'data' / 'flood_events.tif'
FUTURE_P = 0.5  # pixel counts as "flooded in a future event" above this ML probability
load_dotenv(ROOT / 'backend' / '.env')

# ---------- 1. zones from OSM towns and villages ----------
QUERY = '[out:json][timeout:120];node["place"~"^(town|village|city)$"](10.03,76.17,10.31,76.69);out;'
for url in ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter',
            'https://overpass.kumi.systems/api/interpreter']:
    try:
        req = urllib.request.Request(url, data=urllib.parse.urlencode({'data': QUERY}).encode(),
                                     headers={'User-Agent': 'ernakulam-flood-webgis/1.0 (course project)'})
        places = json.load(urllib.request.urlopen(req, timeout=180))['elements']
        break
    except Exception as e:  # public Overpass servers are often busy
        print(f'{url}: {e}')
else:
    raise SystemExit('All Overpass servers failed - try again later.')

with rasterio.open(GRID) as g:
    crs, transform, H, W = g.crs, g.transform, g.height, g.width
boundary = gpd.read_file(DATA / 'boundary.gpkg').to_crs(crs)
study = boundary.union_all()

pts = gpd.GeoDataFrame(
    {'name': [p['tags'].get('name:en') or p['tags'].get('name') for p in places],
     'place': [p['tags']['place'] for p in places]},
    geometry=gpd.points_from_xy([p['lon'] for p in places], [p['lat'] for p in places]), crs='EPSG:4326',
).to_crs(crs).dropna(subset=['name'])
# Voronoi from every place (also those just outside), so cells at the edge are the right shape
cells = gpd.GeoDataFrame(geometry=list(voronoi_polygons(MultiPoint(list(pts.geometry)), extend_to=study.buffer(5000)).geoms), crs=crs)
zones = gpd.sjoin(cells, pts, predicate='contains').drop(columns='index_right')
zones['geometry'] = zones.geometry.intersection(study)
zones = zones[~zones.geometry.is_empty & (zones.geometry.area > 0.05e6)].reset_index(drop=True)  # drop slivers < 0.05 km²
zones['zone_id'] = np.arange(1, len(zones) + 1)
print(f'{len(zones)} zones')

# ---------- 2. raster statistics on the 30 m grid ----------
def to_grid(path, band=1, resampling=Resampling.nearest):
    out = np.full((H, W), np.nan, dtype='float32')
    with rasterio.open(path) as r:
        reproject(r.read(band).astype('float32'), out, src_transform=r.transform, src_crs=r.crs, src_nodata=r.nodata,
                  dst_transform=transform, dst_crs=crs, dst_nodata=np.nan, resampling=resampling)
    return out

zone_px = features.rasterize(zip(zones.geometry, zones.zone_id), out_shape=(H, W), transform=transform, fill=0, dtype='int32')
prob = to_grid(PROB)
gis_risk = to_grid(DATA / 'flood_risk.tif')
with rasterio.open(EVENTS) as r:
    pop_band = list(r.descriptions).index('pop_density') + 1
pop = to_grid(EVENTS, pop_band, Resampling.bilinear)
pop = np.where(np.isfinite(pop), pop * 900, 0)  # people per 30 m pixel

future = np.nan_to_num(prob) > FUTURE_P
gis_high = np.nan_to_num(gis_risk) >= 4
n = len(zones) + 1
def per_zone(weights):
    return np.bincount(zone_px.ravel(), weights=weights.ravel(), minlength=n)[1:]

zones['area_km2'] = per_zone(np.ones((H, W))) * 900 / 1e6
zones['future_flood_km2'] = per_zone(future) * 900 / 1e6
zones['gis_high_km2'] = per_zone(gis_high) * 900 / 1e6
zones['people'] = per_zone(pop)
zones['people_future'] = per_zone(pop * future)
zones['people_gis_high'] = per_zone(pop * gis_high)
zones['mean_probability'] = per_zone(np.nan_to_num(prob)) / np.maximum(per_zone(np.isfinite(prob)), 1)

# ---------- 3. buildings and roads ----------
b = gpd.read_file(DATA / 'buildings_risk.gpkg').to_crs(crs)
b['geometry'] = b.geometry.centroid
rows, cols = rasterio.transform.rowcol(transform, b.geometry.x, b.geometry.y)
rows, cols = np.clip(rows, 0, H - 1), np.clip(cols, 0, W - 1)
b['zone_id'], b['future'] = zone_px[rows, cols], future[rows, cols]
b = b[b.zone_id > 0]
zones = zones.merge(b.groupby('zone_id').agg(buildings=('zone_id', 'size'),
                                              buildings_future=('future', 'sum'),
                                              buildings_gis_high=('risk', lambda r: int((r >= 4).sum()))),
                    on='zone_id', how='left')

r = gpd.read_file(DATA / 'roads_risk.gpkg').to_crs(crs)
r = r[r.risk >= 4]
roads = gpd.overlay(r[['risk', 'geometry']], zones[['zone_id', 'geometry']], how='intersection', keep_geom_type=True)
roads['km'] = roads.length / 1000
zones = zones.merge(roads.groupby('zone_id').km.sum().rename('roads_gis_high_km'), on='zone_id', how='left')
zones = zones.fillna({'buildings': 0, 'buildings_future': 0, 'buildings_gis_high': 0, 'roads_gis_high_km': 0})

zones = zones.sort_values('people_future', ascending=False).reset_index(drop=True)
zones['rank'] = np.arange(1, len(zones) + 1)

# Self-check: zone totals must match the study-area totals
assert abs(zones.people.sum() - pop[zone_px > 0].sum()) < 1, 'population totals do not match'
assert zones.buildings.sum() == len(b), 'building totals do not match'

# ---------- 4. save to PostGIS ----------
out = zones.to_crs(4326)
conn = psycopg2.connect(host=os.getenv('DB_HOST'), port=os.getenv('DB_PORT'), dbname=os.getenv('DB_NAME'),
                        user=os.getenv('DB_USER'), password=os.getenv('DB_PASSWORD'))
with conn, conn.cursor() as cur:
    cur.execute('DROP TABLE IF EXISTS zones')
    cur.execute("""
        CREATE TABLE zones (
            id SERIAL PRIMARY KEY, rank INTEGER, name TEXT, place TEXT,
            area_km2 REAL, future_flood_km2 REAL, gis_high_km2 REAL, mean_probability REAL,
            people INTEGER, people_future INTEGER, people_gis_high INTEGER,
            buildings INTEGER, buildings_future INTEGER, buildings_gis_high INTEGER, roads_gis_high_km REAL,
            geom GEOMETRY(MultiPolygon, 4326))
    """)
    for z in out.itertuples():
        cur.execute(
            """INSERT INTO zones (rank, name, place, area_km2, future_flood_km2, gis_high_km2, mean_probability,
                                  people, people_future, people_gis_high, buildings, buildings_future,
                                  buildings_gis_high, roads_gis_high_km, geom)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, ST_Multi(ST_GeomFromText(%s, 4326)))""",
            (z.rank, z.name, z.place, z.area_km2, z.future_flood_km2, z.gis_high_km2, z.mean_probability,
             round(z.people), round(z.people_future), round(z.people_gis_high), int(z.buildings),
             int(z.buildings_future), int(z.buildings_gis_high), z.roads_gis_high_km, z.geometry.wkt))
conn.close()

print(f"saved {len(out)} zones; people {zones.people.sum():,.0f}, in future flood area {zones.people_future.sum():,.0f}")
print(zones.head(10)[['rank', 'name', 'people', 'people_future', 'buildings_future', 'future_flood_km2']].round(1).to_string(index=False))
