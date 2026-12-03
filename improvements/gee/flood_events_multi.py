"""
Python version of flood_events_multi.js: flood extent for several events (Sentinel-1 change detection)
plus WorldPop population, downloaded straight to improvements/data/flood_events.tif on exactly the
same 30 m grid as data/processed/ernakulam_flood_dataset_2018.tif (no Google Drive step).

Run from the project folder:
    ml\\.venv\\Scripts\\python improvements\\gee\\flood_events_multi.py
Needs Earth Engine credentials on this computer (`earthengine authenticate`, once).
"""
import os
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

os.environ.pop('PROJ_LIB', None)  # PostgreSQL's old PROJ database breaks rasterio
import ee
import numpy as np
import rasterio

PROJECT = os.getenv('EE_PROJECT', 'geometric-wall-477105-i2')
ROOT = Path(__file__).resolve().parents[2]
GRID = ROOT / 'data' / 'processed' / 'ernakulam_flood_dataset_2018.tif'
OUT = ROOT / 'improvements' / 'data' / 'flood_events.tif'

EVENTS = [
    ('flood_2018', ('2017-12-01', '2018-05-15'), ('2018-08-09', '2018-08-24')),  # Aug 2018 Kerala floods
    ('flood_2019', ('2018-12-01', '2019-05-15'), ('2019-08-07', '2019-08-20')),  # Aug 2019 floods
    ('flood_2021', ('2020-12-01', '2021-05-15'), ('2021-10-14', '2021-10-25')),  # Oct 2021 heavy rain
    ('flood_2024', ('2023-12-01', '2024-05-15'), ('2024-07-28', '2024-08-06')),  # Jul-Aug 2024, Periyar at Aluva
]

ee.Initialize(project=PROJECT)
aoi = ee.Geometry.Rectangle([76.17, 10.03, 76.69, 10.31])


def s1(start, end):
    return (ee.ImageCollection('COPERNICUS/S1_GRD').filterBounds(aoi).filterDate(start, end)
            .filter(ee.Filter.eq('instrumentMode', 'IW'))
            .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
            .select('VV'))


gsw = ee.Image('JRC/GSW1_4/GlobalSurfaceWater')
permanent_water = gsw.select('occurrence').gt(80).unmask(0)
slope = ee.Terrain.slope(ee.Image('USGS/SRTMGL1_003'))
valid_land = permanent_water.Not().And(slope.lt(5))


def flood_extent(name, before, during):
    """Same rules as the 2018 script: per-track change detection, minus permanent water, slopes and specks."""
    before_col, during_col = s1(*before), s1(*during)
    before_orbits = before_col.aggregate_array('relativeOrbitNumber_start').distinct()
    orbits = (during_col.aggregate_array('relativeOrbitNumber_start').distinct()
              .filter(ee.Filter.inList('item', before_orbits)))
    dates = during_col.aggregate_array('system:time_start').map(lambda t: ee.Date(t).format('YYYY-MM-dd'))
    print(f'{name}: flood images {dates.getInfo()}')

    def per_orbit(o):
        d = during_col.filter(ee.Filter.eq('relativeOrbitNumber_start', o)).min().focal_median(50, 'circle', 'meters')
        b = before_col.filter(ee.Filter.eq('relativeOrbitNumber_start', o)).median().focal_median(50, 'circle', 'meters')
        return d.subtract(b).lt(-2).And(d.lt(-15)).Or(d.lt(-18).And(b.gt(-15))).rename('f').toByte()

    by_orbit = ee.ImageCollection(orbits.map(per_orbit))
    raw = ee.Image(ee.Algorithms.If(orbits.size().gt(0), by_orbit.max(), ee.Image(0).rename('f'))).unmask(0)
    flooded = raw.And(valid_land).selfMask()
    flooded = flooded.updateMask(flooded.connectedPixelCount(8).gte(8))
    return flooded.unmask(0).rename(name).toFloat()


pop = (ee.ImageCollection('WorldPop/GP/100m/pop')
       .filter(ee.Filter.eq('country', 'IND')).filter(ee.Filter.eq('year', 2020)).first())
pop_density = pop.divide(ee.Image.pixelArea().reproject(pop.projection())).rename('pop_density').toFloat()

bands = [flood_extent(*e) for e in EVENTS] + [permanent_water.rename('perm_water').toFloat(), pop_density]
names = [e[0] for e in EVENTS] + ['perm_water', 'pop_density']

with rasterio.open(GRID) as g:
    profile, t, W, H = g.profile, g.transform, g.width, g.height

TILE_ROWS, TILE_COLS = 4, 2  # small tiles keep each request inside Earth Engine's on-the-fly compute limit


def download_tile(img, r0, r1, c0, c1, path):
    grid = {'crs': 'EPSG:32643', 'format': 'GEO_TIFF', 'dimensions': f'{c1 - c0}x{r1 - r0}',
            'crs_transform': [t.a, t.b, t.c + c0 * t.a, t.d, t.e, t.f + r0 * t.e]}
    for attempt in range(4):
        try:
            urllib.request.urlretrieve(img.getDownloadURL(grid), path)
            with rasterio.open(path) as r:
                return r.read(1).astype('float32')
        except Exception as e:  # 503/429 when Earth Engine is busy: wait and retry
            if attempt == 3:
                raise
            print(f'  retry {attempt + 1} ({e})')
            time.sleep(15 * (attempt + 1))


arrays = []
with tempfile.TemporaryDirectory() as tmp:
    for name, img in zip(names, bands):
        a = np.zeros((H, W), dtype='float32')
        rows = np.linspace(0, H, TILE_ROWS + 1, dtype=int)
        cols = np.linspace(0, W, TILE_COLS + 1, dtype=int)
        for r0, r1 in zip(rows[:-1], rows[1:]):
            for c0, c1 in zip(cols[:-1], cols[1:]):
                a[r0:r1, c0:c1] = download_tile(img, r0, r1, c0, c1, Path(tmp) / f'{name}_{r0}_{c0}.tif')
        arrays.append(a)
        extra = f', flooded {(a == 1).sum() * 900 / 1e6:.1f} km²' if name.startswith('flood_') else ''
        print(f'downloaded {name}{extra}')

OUT.parent.mkdir(parents=True, exist_ok=True)
profile.update(count=len(arrays), dtype='float32', nodata=None, compress='deflate')
with rasterio.open(OUT, 'w', **profile) as dst:
    for i, (name, a) in enumerate(zip(names, arrays), start=1):
        dst.write(a, i)
        dst.set_band_description(i, name)
print(f'saved {OUT}')
