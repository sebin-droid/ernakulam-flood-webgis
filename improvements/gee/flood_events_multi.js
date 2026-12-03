// =====================================================================
// Ernakulam flood prediction v2 - flood extents for several events
//
// Same Sentinel-1 change detection as gee/flood_dataset_2018.js, run for
// every event in EVENTS. Exports one band per event (flood_YYYY) on the same
// 30 m EPSG:32643 grid as ernakulam_flood_dataset_2018.tif.
//
// Paste into https://code.earthengine.google.com, Run, then Tasks -> RUN.
// Save the result as: improvements/data/flood_events.tif
// =====================================================================

var aoi = ee.Geometry.Rectangle([76.17, 10.03, 76.69, 10.31]);
Map.centerObject(aoi, 11);

var EXPORT_CRS = 'EPSG:32643';
var EXPORT_SCALE = 30;

// Dry-season reference and flood window for each event
var EVENTS = [
  {name: 'flood_2018', before: ['2017-12-01', '2018-05-15'], during: ['2018-08-09', '2018-08-24']},  // Aug 2018 Kerala floods
  {name: 'flood_2019', before: ['2018-12-01', '2019-05-15'], during: ['2019-08-07', '2019-08-20']},  // Aug 2019 floods
  {name: 'flood_2021', before: ['2020-12-01', '2021-05-15'], during: ['2021-10-14', '2021-10-25']},  // Oct 2021 heavy rain
  {name: 'flood_2024', before: ['2023-12-01', '2024-05-15'], during: ['2024-07-28', '2024-08-06']}   // Jul-Aug 2024, Periyar at Aluva overflowed
];

function s1(start, end) {
  return ee.ImageCollection('COPERNICUS/S1_GRD')
    .filterBounds(aoi)
    .filterDate(start, end)
    .filter(ee.Filter.eq('instrumentMode', 'IW'))
    .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
    .select('VV');
}

var gsw = ee.Image('JRC/GSW1_4/GlobalSurfaceWater');
var permanentWater = gsw.select('occurrence').gt(80).unmask(0);
var slope = ee.Terrain.slope(ee.Image('USGS/SRTMGL1_003'));
var validLand = permanentWater.not().and(slope.lt(5));

// Same rules as the 2018 script: per-track change detection, then remove
// permanent water, steep slopes and specks smaller than 8 pixels.
function floodExtent(ev) {
  var beforeCol = s1(ev.before[0], ev.before[1]);
  var duringCol = s1(ev.during[0], ev.during[1]);
  var beforeOrbits = beforeCol.aggregate_array('relativeOrbitNumber_start').distinct();
  var orbits = duringCol.aggregate_array('relativeOrbitNumber_start').distinct()
    .filter(ee.Filter.inList('item', beforeOrbits));

  print(ev.name, 'flood image dates:', duringCol.aggregate_array('system:time_start')
    .map(function (t) { return ee.Date(t).format('YYYY-MM-dd'); }));

  var byOrbit = ee.ImageCollection(orbits.map(function (o) {
    var d = duringCol.filter(ee.Filter.eq('relativeOrbitNumber_start', o))
      .min().focal_median(50, 'circle', 'meters');
    var b = beforeCol.filter(ee.Filter.eq('relativeOrbitNumber_start', o))
      .median().focal_median(50, 'circle', 'meters');
    return d.subtract(b).lt(-2).and(d.lt(-15))
      .or(d.lt(-18).and(b.gt(-15)))
      .rename('f').toByte();
  }));
  // An event with no usable image pair gives an empty (all zero) band
  var raw = ee.Image(ee.Algorithms.If(orbits.size().gt(0), byOrbit.max(), ee.Image(0).rename('f')))
    .unmask(0);
  var flooded = raw.and(validLand).selfMask();
  flooded = flooded.updateMask(flooded.connectedPixelCount(8).gte(8));
  return flooded.unmask(0).rename(ev.name).toByte();
}

var bands = EVENTS.map(floodExtent);

// Population (WorldPop 2020, ~100 m) as people per m², so any export resolution sums correctly
var pop = ee.ImageCollection('WorldPop/GP/100m/pop')
  .filter(ee.Filter.eq('country', 'IND')).filter(ee.Filter.eq('year', 2020)).first();
var popDensity = pop.divide(ee.Image.pixelArea().reproject(pop.projection())).rename('pop_density');

var stack = ee.Image.cat(bands.concat([permanentWater.rename('perm_water'), popDensity])).toFloat().clip(aoi);
print('Bands:', stack.bandNames());

bands.forEach(function (img, i) {
  var name = EVENTS[i].name;
  print(name + ' flooded area (km2):', ee.Number(img.multiply(ee.Image.pixelArea()).divide(1e6)
    .reduceRegion({reducer: ee.Reducer.sum(), geometry: aoi, scale: EXPORT_SCALE, maxPixels: 1e10})
    .get(name)).format('%.1f'));
  Map.addLayer(img.selfMask().clip(aoi), {palette: [['ff0000', 'ff8c00', 'ffd700', 'ff00ff'][i]]}, name, i === 0);
});
Map.addLayer(permanentWater.selfMask().clip(aoi), {palette: ['0000ff']}, 'Permanent water');

Export.image.toDrive({
  image: stack,
  description: 'ernakulam_flood_events',
  folder: 'GEE_flood',
  fileNamePrefix: 'flood_events',
  region: aoi,
  scale: EXPORT_SCALE,
  crs: EXPORT_CRS,
  maxPixels: 1e10
});
