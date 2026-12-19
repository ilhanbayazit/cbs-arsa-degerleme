
// Silivri Sentinel-2 RGB

var aoi = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM0_NAME', 'Turkey'))
  .filter(ee.Filter.eq('ADM2_NAME', 'Silivri'));

Map.centerObject(aoi, 10);

var col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi)
  .filterDate('2026-09-01', '2026-12-20')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 30))
  .sort('system:time_start', false);

print('Silivri sinir kaydi:', aoi.size());
print('Uygun goruntu sayisi:', col.size());

col.size().evaluate(function(n) {
  if (!n) {
    print('Uygun goruntu bulunamadi.');
    return;
  }

  var latest = ee.Image(col.first());
  var day = ee.Date(latest.get('system:time_start'))
    .format('YYYY-MM-dd');

  var start = ee.Date(day);
  var daily = col.filterDate(start, start.advance(1, 'day'));

  var img = daily.mosaic().clip(aoi);

  print('Sentinel-2 goruntu tarihi:', day);
  print('Ayni gun sahne sayisi:', daily.size());
  print('Sahne bulutluluk yuzdeleri:',
    daily.aggregate_array('CLOUDY_PIXEL_PERCENTAGE'));

  var coverage = daily.geometry()
    .intersection(aoi.geometry(), ee.ErrorMargin(10))
    .area(10).divide(aoi.geometry().area(10));

  print('Geometrik kapsama yuzdesi:', coverage.multiply(100));

  var rgb = {
    bands: ['B4', 'B3', 'B2'],
    min: 0,
    max: 3000,
    gamma: 1.2
  };

  Map.addLayer(img, rgb, 'Sentinel-2 RGB');

  Map.addLayer(
    ee.Image().byte().paint(aoi, 1, 2),
    {palette: ['yellow']},
    'Silivri siniri'
  );

  print(ui.Thumbnail(img.visualize(rgb), {
    dimensions: 1024,
    region: aoi.geometry().bounds(),
    format: 'png'
  }));
});
