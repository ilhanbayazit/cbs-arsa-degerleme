// [Üye 1] Uzaktan algılama öznitelikleri -> tek çok bantlı GeoTIFF (30 m, EPSG:32635).
// Bant adları src/arsa/config.py içindeki RS_FEATURES ile AYNI olmalı.
// Çıktı: Google Drive / cbs_arsa / silivri_rs_features.tif
// Sonra: python scripts/10_gee_raster_to_grid.py silivri_rs_features.tif

var aoi = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM2_NAME', 'Silivri')).geometry();
var START = '2026-06-01', END = '2026-12-15';

// --- Sentinel-2 medyan kompozit ve indeksler ---
function maskS2(img) {
  var scl = img.select('SCL');
  var ok = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10));
  return img.updateMask(ok).divide(10000);
}
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi).filterDate(START, END)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 30))
  .map(maskS2).median();
var ndvi = s2.normalizedDifference(['B8', 'B4']).rename('ndvi');
var ndbi = s2.normalizedDifference(['B11', 'B8']).rename('ndbi');
var mndwi = s2.normalizedDifference(['B3', 'B11']).rename('mndwi');

// --- VIIRS gece ışıkları (son 12 ay ortalaması) ---
var viirs = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG')
  .filterDate('2025-11-01', '2026-11-01').select('avg_rad').mean().rename('viirs');

// --- Yükseklik ve eğim (Copernicus DEM GLO-30) ---
var dem = ee.ImageCollection('COPERNICUS/DEM/GLO30').select('DEM').filterBounds(aoi).mosaic()
  .setDefaultProjection('EPSG:4326', null, 30);
var elevation = dem.rename('elevation');
var slope = ee.Terrain.slope(dem).rename('slope');

// --- Arazi örtüsü payları (Dynamic World) ---
var dw = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(aoi).filterDate(START, END)
  .select('label').mode();
var built = dw.eq(6).rename('built_frac');
var trees = dw.eq(1).rename('tree_frac');

// --- Yapılaşma değişimi (GHSL built surface 2015 -> 2025) ---
var ghsl = ee.ImageCollection('JRC/GHSL/P2023A/GHS_BUILT_S');
var b15 = ghsl.filter(ee.Filter.eq('system:index', '2015')).first();
var b25 = ghsl.filter(ee.Filter.eq('system:index', '2025')).first();
var change = b25.subtract(b15).divide(10000).max(0).rename('built_change'); // m² / 100x100 m hücre -> oran

// --- Nokta çevresi ortalaması: komşuluk ortalaması (tampon) ---
function focal(img, r) { return img.reduceNeighborhood(ee.Reducer.mean(), ee.Kernel.circle(r, 'meters')).rename(img.bandNames()); }
var stack = ee.Image.cat([
  focal(ndvi, 150), focal(ndbi, 150), focal(mndwi, 150),
  viirs, elevation, slope,
  focal(built, 500), focal(trees, 500), focal(change, 500)
]).toFloat().clip(aoi);

print('Bantlar:', stack.bandNames());
Map.centerObject(aoi, 11);
Map.addLayer(stack.select('ndvi'), {min: -0.1, max: 0.8, palette: ['brown', 'yellow', 'green']}, 'NDVI (150 m ort.)');

Export.image.toDrive({
  image: stack, description: 'silivri_rs_features', folder: 'cbs_arsa',
  fileNamePrefix: 'silivri_rs_features', region: aoi, scale: 30, crs: 'EPSG:32635', maxPixels: 1e10
});
