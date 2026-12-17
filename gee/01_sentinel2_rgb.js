// [Üye 1] Silivri – güncel Sentinel-2 RGB görüntüsü ve görüntü tarihi.
// Google Earth Engine Code Editor'a yapıştırıp çalıştırın (code.earthengine.google.com).

var aoi = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM2_NAME', 'Silivri'));
Map.centerObject(aoi, 11);

var col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi)
  .filterDate('2026-09-01', '2026-12-15')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10))
  .sort('CLOUDY_PIXEL_PERCENTAGE');

// Tek bir sahne seç ki tarih net olsun (rapor ve config/project.json -> sentinel2_image_date).
var img = ee.Image(col.first());
var date = ee.Date(img.get('system:time_start')).format('YYYY-MM-dd');
print('Sentinel-2 görüntü tarihi:', date, 'bulut %:', img.get('CLOUDY_PIXEL_PERCENTAGE'));

Map.addLayer(img.clip(aoi), {bands: ['B4', 'B3', 'B2'], min: 0, max: 3000, gamma: 1.2}, 'Sentinel-2 RGB');
Map.addLayer(ee.Image().paint(aoi, 0, 2), {palette: 'yellow'}, 'Silivri sınırı');

// Rapor için PNG: Code Editor'da haritayı ekran görüntüsü alın veya thumbnail kullanın:
print(ui.Thumbnail(img.clip(aoi).visualize({bands: ['B4', 'B3', 'B2'], min: 0, max: 3000}),
  {dimensions: 1024, region: aoi.geometry().bounds()}));
