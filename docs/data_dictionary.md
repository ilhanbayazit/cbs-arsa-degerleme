# Veri sözlüğü (`regression_dataset.csv`)

Her satır bir satılık arsa ilanını ve ilana ait temsilî konum noktasını ifade eder. Koordinat sistemi: `latitude/longitude` WGS84 (EPSG:4326),
`x/y` UTM 35N (EPSG:32635, metre).

> Not: `ilan_no` ve `url` herkese açık veri setinde **yoktur** (ders kuralı). Bunlar yalnızca
> `data/raw/regression_dataset_private.csv` dosyasında tutulur ve rapora özel ek olarak verilir. Kamu veri setinde `id` sıra numarasıdır.

## Kimlik ve hedef

| Sütun | Birim | Kaynak / açıklama |
|---|---|---|
| id | - | Anonim sıra numarası |
| latitude, longitude | derece | İlan konum bilgisi; resmî kadastro parsel merkezi doğruluğu garanti edilmez |
| x, y | m | UTM 35N izdüşümlü koordinat |
| fiyat_tl | TL | İlan fiyatı |
| m2 | m² | Parsel alanı |
| **unit_tl_m2** | TL/m² | **Hedef (etiket)** = fiyat_tl / m2 |
| imar_durumu, tapu_durumu | metin | İlan ayrıntıları |
| ilan_tarihi | tarih | İlan yayın tarihi |
| is_demo | 0/1 | 1 = sentetik demo satırı (gerçek veride 0) |

## Öznitelikler (model girdileri)

| Sütun | Birim | Kaynak | Tarih | Çözünürlük |
|---|---|---|---|---|
| imar_code | kod | İlan: imar durumu (`config.IMAR_CLASSES` sırası) | ilan tarihi | parsel |
| kaks | oran | İlan: KAKS / emsal (yoksa 0) | ilan tarihi | parsel |
| gabari | m | İlan: gabari (yoksa 0, "Serbest" = 99) | ilan tarihi | parsel |
| log_m2 | ln(m²) | İlan: parsel alanı | ilan tarihi | parsel |
| tapu_code | kod | İlan: tapu durumu | ilan tarihi | parsel |
| ndvi | - | Sentinel-2 SR medyan (COPERNICUS/S2_SR_HARMONIZED), 150 m tampon ort. | 2026-06-01 → 2026-12-17 | 10 m → 30 m |
| ndbi | - | Sentinel-2 SR, (B11−B8)/(B11+B8), 150 m tampon ort. | 2026-06-01 → 2026-12-17 | 20 m → 30 m |
| mndwi | - | Sentinel-2 SR, (B3−B11)/(B3+B11), 150 m tampon ort. | 2026-06-01 → 2026-12-17 | 20 m → 30 m |
| viirs | nW/cm²/sr | NOAA VIIRS DNB aylık (VCMSLCFG), 11 mevcut aylık görüntünün ortalaması | 2025-11 → 2026-10 | ~460 m |
| elevation | m | Copernicus DEM GLO-30 | 2011–2015 | 30 m |
| slope | derece | GLO-30'dan `ee.Terrain.slope` | 2011–2015 | 30 m |
| built_frac | oran | Dynamic World "built" sınıf payı, 500 m tampon | 2026-06-01 → 2026-12-17 | 10 m |
| tree_frac | oran | Dynamic World "trees" sınıf payı, 500 m tampon | 2026-06-01 → 2026-12-17 | 10 m |
| built_change | oran | GHSL GHS_BUILT_S 2015 → 2025 artışı, 500 m tampon | 2015, 2025 | 100 m |
| d_center | m | OSM: Silivri ilçe merkezine öklid uzaklık | 2026-12-19 | vektör |
| d_mainroad | m | OSM: trunk/primary/secondary yol | 2026-12-19 | vektör |
| d_highway | m | OSM: motorway | 2026-12-19 | vektör |
| d_transit | m | OSM: bus_stop, railway station/halt | 2026-12-19 | vektör |
| d_school | m | OSM: amenity=school/university/college | 2026-12-19 | vektör |
| d_hospital | m | OSM: amenity=hospital/clinic/doctors | 2026-12-19 | vektör |
| d_park | m | OSM: leisure=park/garden | 2026-12-19 | vektör |
| d_coast | m | OSM: natural=coastline | 2026-12-19 | vektör |

Veri kaynakları 19.12.2026 tarihinde işlenmiştir. Nihai raster 30 m çözünürlükte, EPSG:32635 koordinat sistemindedir.


## Yöntemsel sınırlılıklar

- Eksik KAKS ve gabari bilgilerinin sıfır olarak kodlanması, gerçek değerlerinin sıfır olduğu anlamına gelmez.
- İlan fiyatları gerçekleşmiş satış fiyatları değildir.
- OSM uzaklıkları kuş uçuşu mesafelerdir; yolculuk mesafesi veya süresi değildir.
- Uzaktan algılama öznitelikleri yerel raster ızgarasından alınır.
- Kaynak verilerin doğal çözünürlüğü ile nihai 30 m analiz çözünürlüğü birbirinden farklı olabilir.
