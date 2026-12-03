  // =====================================================================
  // Ernakulam flood prediction - training dataset (Google Earth Engine)
  //
  // Label  : August 2018 Kerala flood extent from Sentinel-1 SAR change detection
  // Features: flood conditioning factors (terrain, hydrology, land cover,
  //           vegetation, rainfall, soil, distance to water)
  //
  // Paste into https://code.earthengine.google.com and click Run,
  // then open the Tasks tab and Run the export.
  // =====================================================================

  // Study area (bounding box of the QGIS boundary layer; clipped to the boundary later in Python)
  var aoi = ee.Geometry.Rectangle([76.17, 10.03, 76.69, 10.31]);
  Map.centerObject(aoi, 11);

  var EXPORT_CRS = 'EPSG:32643';  // WGS 84 / UTM 43N, same as the QGIS analysis
  var EXPORT_SCALE = 30;          // metres, same as SRTM

  // ---------------------------------------------------------------------
  // 1. LABEL: 2018 flood extent from Sentinel-1 (VV, dB)
  // ---------------------------------------------------------------------
  function s1(start, end) {
    return ee.ImageCollection('COPERNICUS/S1_GRD')
      .filterBounds(aoi)
      .filterDate(start, end)
      .filter(ee.Filter.eq('instrumentMode', 'IW'))
      .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
      .select('VV');
  }

  var beforeCol = s1('2017-12-01', '2018-05-15');  // dry season reference
  var duringCol = s1('2018-08-09', '2018-08-24');  // flood (peak 15-20 Aug 2018)

  print('Sentinel-1 images before flood:', beforeCol.size());
  print('Sentinel-1 images during flood:', duringCol.size());
  print('Flood image dates:', duringCol.aggregate_array('system:time_start')
    .map(function (t) { return ee.Date(t).format('YYYY-MM-dd'); }).join(', '));
  print('Flood image tracks (relative orbit):', duringCol.aggregate_array('relativeOrbitNumber_start').distinct());

  // Speckle reduction (for display)
  var before = beforeCol.median().focal_median(50, 'circle', 'meters');
  var during = duringCol.min().focal_median(50, 'circle', 'meters');

  // Change detection per satellite track, so each flood image is compared with
  // dry-season images taken from the same viewing geometry.
  // Flooded = (backscatter dropped > 2 dB AND is low) OR (very dark now but not dark before)
  var beforeOrbits = beforeCol.aggregate_array('relativeOrbitNumber_start').distinct();
  var orbits = duringCol.aggregate_array('relativeOrbitNumber_start').distinct()
    .filter(ee.Filter.inList('item', beforeOrbits));  // only tracks that also have dry-season images
  print('Tracks used for change detection:', orbits);

  var floodedByOrbit = ee.ImageCollection(orbits.map(function (o) {
    var d = duringCol.filter(ee.Filter.eq('relativeOrbitNumber_start', o))
      .min().focal_median(50, 'circle', 'meters');
    var b = beforeCol.filter(ee.Filter.eq('relativeOrbitNumber_start', o))
      .median().focal_median(50, 'circle', 'meters');
    var ch = d.subtract(b);
    return ch.lt(-2).and(d.lt(-15))
      .or(d.lt(-18).and(b.gt(-15)))
      .rename('f').toByte();
  }));
  var floodedS1 = floodedByOrbit.max().unmask(0);

  // Note: Sentinel-1 had no pass during the peak (15-20 Aug 2018); the 9 and 21 Aug images
  // capture the early and receding flood. The Global Flood Database (MODIS) has no record of
  // this event here, so the label is a partial flood inventory, not the full maximum extent.
  var floodedRaw = floodedS1;

  // Remove permanent water (JRC: water > 80% of the time), steep slopes, and isolated noise
  var gsw = ee.Image('JRC/GSW1_4/GlobalSurfaceWater');
  var permanentWater = gsw.select('occurrence').gt(80).unmask(0);

  var dem = ee.Image('USGS/SRTMGL1_003').select('elevation');
  var slope = ee.Terrain.slope(dem);

  var flooded = floodedRaw
    .and(permanentWater.not())
    .and(slope.lt(5))
    .selfMask();
  flooded = flooded.updateMask(flooded.connectedPixelCount(8).gte(8));
  var floodLabel = flooded.unmask(0).rename('flood').toByte();

  // Raw Sentinel-1 detection before noise removal (for comparison)
  var validLand = permanentWater.not().and(slope.lt(5));
  var floodS1Band = floodedS1.and(validLand).rename('flood_s1').toByte();

  // ---------------------------------------------------------------------
  // 2. FEATURES
  // ---------------------------------------------------------------------
  // Terrain
  var elevation = dem.rename('elevation');
  var slopeBand = slope.rename('slope');

  // Hydrology (MERIT Hydro, 90 m): height above nearest drainage, upstream area
  var merit = ee.Image('MERIT/Hydro/v1_0_1');
  var hand = merit.select('hnd').rename('hand');
  var upa = merit.select('upa');  // km2
  // Topographic Wetness Index = ln( specific catchment area / tan(slope) )
  var twi = upa.multiply(1e6).divide(90)
    .divide(slope.multiply(Math.PI / 180).tan().add(0.001))
    .log()
    .rename('twi');

  // Land use / land cover (ESA WorldCover 10 m, 2020)
  var landcover = ee.ImageCollection('ESA/WorldCover/v100').first().select('Map').rename('landcover');

  // Vegetation: NDVI from Sentinel-2 before the monsoon (Jan-Apr 2018)
  function maskS2clouds(img) {
    var qa = img.select('QA60');
    var mask = qa.bitwiseAnd(1 << 10).eq(0).and(qa.bitwiseAnd(1 << 11).eq(0));
    return img.updateMask(mask);
  }
  var ndvi = ee.ImageCollection('COPERNICUS/S2_HARMONIZED')
    .filterBounds(aoi)
    .filterDate('2018-01-01', '2018-04-30')
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
    .map(maskS2clouds)
    .median()
    .normalizedDifference(['B8', 'B4'])
    .rename('ndvi');

  // Rainfall: CHIRPS total 1-20 August 2018 (mm)
  var rain = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
    .filterDate('2018-08-01', '2018-08-21')
    .sum()
    .rename('rain_aug2018');

  // Soil: clay content of the topsoil (OpenLandMap, %)
  var clay = ee.Image('OpenLandMap/SOL/SOL_CLAY-WFRACTION_USDA-3A1A1A_M/v02')
    .select('b0')
    .rename('clay');

  // Distance to permanent/seasonal water (JRC, metres)
  var water = gsw.select('occurrence').gt(50).unmask(0);
  var distWater = water.fastDistanceTransform(256).sqrt()
    .multiply(ee.Image.pixelArea().sqrt())
    .rename('dist_water');

  // ---------------------------------------------------------------------
  // 3. STACK + EXPORT
  // ---------------------------------------------------------------------
  var stack = ee.Image.cat([
    elevation, slopeBand, hand, twi, ndvi, landcover, rain, clay, distWater,
    permanentWater.rename('perm_water'), floodS1Band, floodLabel
  ]).toFloat().clip(aoi);

  print('Bands:', stack.bandNames());

  // Flooded area inside the box (km2), per source and combined
  function areaKm2(img, band) {
    return ee.Number(img.multiply(ee.Image.pixelArea()).divide(1e6)
      .reduceRegion({reducer: ee.Reducer.sum(), geometry: aoi, scale: EXPORT_SCALE, maxPixels: 1e10})
      .get(band)).format('%.1f');
  }
  print('Flooded area - Sentinel-1 only (km2):', areaKm2(floodS1Band, 'flood_s1'));
  print('Flooded area - FINAL label (km2):', areaKm2(floodLabel, 'flood'));

  Export.image.toDrive({
    image: stack,
    description: 'ernakulam_flood_dataset_2018',
    folder: 'GEE_flood',
    fileNamePrefix: 'ernakulam_flood_dataset_2018',
    region: aoi,
    scale: EXPORT_SCALE,
    crs: EXPORT_CRS,
    maxPixels: 1e10
  });

  // ---------------------------------------------------------------------
  // 4. MAP (to check visually)
  // ---------------------------------------------------------------------
  Map.addLayer(before.clip(aoi), {min: -25, max: 0}, 'S1 before (Feb-May 2018)', false);
  Map.addLayer(during.clip(aoi), {min: -25, max: 0}, 'S1 during (Aug 2018)', false);
  Map.addLayer(hand.clip(aoi), {min: 0, max: 30, palette: ['08306b', 'f7fbff']}, 'HAND', false);
  Map.addLayer(permanentWater.selfMask().clip(aoi), {palette: ['0000ff']}, 'Permanent water');
  Map.addLayer(floodS1Band.selfMask().clip(aoi), {palette: ['ff00ff']}, 'Sentinel-1 flood', false);
  Map.addLayer(flooded.clip(aoi), {palette: ['ff0000']}, 'FLOODED Aug 2018 (final label)');
  Map.addLayer(ee.Image().paint(aoi, 0, 2), {palette: ['000000']}, 'Study area box');
