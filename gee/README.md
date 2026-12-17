# Google Earth Engine (Üye 1)

1. https://code.earthengine.google.com → `01_sentinel2_rgb.js` yapıştır → çalıştır. Konsoldaki tarihi `config/project.json` → `sentinel2_image_date` alanına yaz, haritanın ekran görüntüsünü rapora koy.
2. `02_export_features.js` → çalıştır → Tasks sekmesinden export'u başlat (Drive / cbs_arsa).
3. İnen GeoTIFF: `python scripts/10_gee_raster_to_grid.py silivri_rs_features.tif`

GEE yalnızca veri hazırlarken kullanılır; web uygulaması çalışırken GEE çağrılmaz.
