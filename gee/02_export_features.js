
 // Silivri - Final uzaktan algilama oznitelikleri
 // 9 bant, 30 m, EPSG:32635
 // Veri tarihi: 19.12.2026

var aoi = ee.FeatureCollection(
  'projects/project-41e3d0a7-b5f5-443c-87a/assets/silivri_boundary'
).geometry();

var START = '2026-06-01';
var END = '2026-12-18';
var CRS = 'EPSG:32635';

// 1. Sentinel-2
function maskS2(img) {
  var scl = img.select('SCL');
  var ok = scl.neq(0)
    .and(scl.neq(1))
    .and(scl.neq(3))
    .and(scl.neq(7))
    .and(scl.neq(8))
    .and(scl.neq(9))
    .and(scl.neq(10))
    .and(scl.neq(11));

  return img.select(['B3', 'B4', 'B8', 'B11'])
    .updateMask(ok).divide(10000);
}

var s2Collection = ee.ImageCollection(
  'COPERNICUS/S2_SR_HARMONIZED'
)
  .filterBounds(aoi)
  .filterDate(START, END)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 30));

var s2 = s2Collection.map(maskS2).median()
  .setDefaultProjection(CRS, null, 30);

var ndvi = s2.normalizedDifference(['B8', 'B4'])
  .rename('ndvi');

var ndbi = s2.normalizedDifference(['B11', 'B8'])
  .rename('ndbi');

var mndwi = s2.normalizedDifference(['B3', 'B11'])
  .rename('mndwi');

// 2. VIIRS gece isiklari
var viirsCollection = ee.ImageCollection(
  'NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG'
).filterDate('2025-11-01', '2026-11-01');

var viirs = viirsCollection.select('avg_rad')
  .mean().rename('viirs');

// 3. Copernicus DEM
var dem = ee.ImageCollection('COPERNICUS/DEM/GLO30')
  .filterBounds(aoi.buffer(1000))
  .select('DEM')
  .mosaic()
  .reproject({crs: CRS, scale: 30});

var elevation = dem.rename('elevation');
var slope = ee.Terrain.slope(dem).rename('slope');

// 4. Dynamic World
var dwCollection = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1')
  .filterBounds(aoi.buffer(1000))
  .filterDate(START, END);

var dw = dwCollection.select('label').mode()
  .setDefaultProjection(CRS, null, 10);

var built = dw.eq(6).rename('built_frac');
var trees = dw.eq(1).rename('tree_frac');

// 5. GHSL yapilasma degisimi
var ghsl = ee.ImageCollection('JRC/GHSL/P2023A/GHS_BUILT_S');

var b15 = ghsl.filter(ee.Filter.eq('system:index', '2015'))
  .first().select('built_surface');

var b25 = ghsl.filter(ee.Filter.eq('system:index', '2025'))
  .first().select('built_surface');

var change = b25.subtract(b15)
  .divide(10000).max(0).rename('built_change');

// 6. Mekansal komsuluk ortalamalari
function focal(img, radius, scale) {
  return img.reproject({crs: CRS, scale: scale})
    .reduceNeighborhood(
      ee.Reducer.mean(),
      ee.Kernel.circle(radius, 'meters')
    ).rename(img.bandNames());
}

// 7. Nihai raster
var stack = ee.Image.cat([
  elevation,
  slope,
  focal(ndvi, 150, 30),
  focal(ndbi, 150, 30),
  focal(mndwi, 150, 30),
  viirs,
  focal(trees, 500, 10),
  focal(built, 500, 10),
  focal(change, 500, 100)
]).toFloat().clip(aoi);

print('Sentinel-2:', s2Collection.size());
print('VIIRS:', viirsCollection.size());
print('Dynamic World:', dwCollection.size());
print('Bantlar:', stack.bandNames());

Map.centerObject(aoi, 11);
Map.addLayer(stack.select('ndvi'), {
  min: -0.1,
  max: 0.8,
  palette: ['brown', 'yellow', 'green']
}, 'NDVI');

Export.image.toDrive({
  image: stack,
  description: 'silivri_rs_features_v2',
  folder: 'cbs_arsa',
  fileNamePrefix: 'silivri_rs_features_v2',
  region: aoi,
  scale: 30,
  crs: CRS,
  maxPixels: 1e10
});
