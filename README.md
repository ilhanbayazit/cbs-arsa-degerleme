# Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi

## Proje Bilgileri

- **Üniversite:** Karabük Üniversitesi
- **Bölüm:** Bilgisayar Mühendisliği
- **Ders:** Coğrafi Bilgi Sistemleri
- **Ders Kodu:** BSM419
- **Danışman:** Dr. Öğr. Üyesi Sohaib K. M. Abujayyab
- **Yıl:** 2026
- **Canlı uygulama:** Henüz yayınlanmadı _(Streamlit Cloud bağlantısı buraya)_
- **Zenodo DOI:** Projenin son sürümü tamamlandığında eklenecektir

## Grup Üyeleri

| Ad Soyad | Öğrenci Numarası | Sorumluluk |
|---|---|---|
| İlhan Bayazıt | 2110205068 | _(belirlenecek)_ |
| Üye 2 Ad Soyad | - | _(belirlenecek)_ |
| Üye 3 Ad Soyad | - | _(belirlenecek)_ |
| Üye 4 Ad Soyad | - | _(belirlenecek)_ |

Önerilen iş bölümü (dört bağımsız parça): **(1)** GEE uzaktan algılama öznitelikleri, **(2)** OSM erişilebilirlik
öznitelikleri + veri seti birleştirme + Moran's I / LISA, **(3)** RF / XGBoost / LightGBM, mekânsal blok CV, SHAP,
ızgara tahmini ve fiyat endeksi, **(4)** Streamlit web uygulaması. Ayrıntı: [CONTRIBUTING.md](CONTRIBUTING.md).

> Uygulamadaki isimler, numaralar ve tarihler **tek yerden** değişir: [`config/project.json`](config/project.json).
> Uygulamanın her sayfası başlığı, üyeleri ve danışmanı oradan okur.

## Projenin Amacı

Bu proje, Coğrafi Bilgi Sistemleri (CBS) ve makine öğrenmesi yöntemleri kullanılarak arsa birim fiyatlarının (TL/m²) tahmin edilmesini amaçlamaktadır.

Geliştirilecek web tabanlı karar destek sistemi, arazi alıcılarına, değerleme uzmanlarına, belediyelere ve şehir planlamacılarına yardımcı olacaktır.

## Çalışma Alanı

- **Ülke:** Türkiye
- **İl:** İstanbul
- **İlçe:** Silivri
- **Minimum ilan sayısı:** 300
- **Minimum öznitelik sayısı:** 15 (iskelette 22 öznitelik tanımlı, bkz. [docs/data_dictionary.md](docs/data_dictionary.md))

## Veri Kaynakları

- Sahibinden, Hepsiemlak, Emlakjet (ilanlar **elle** toplanır)
- TKGM Parsel Sorgu (parsel konumu kontrolü)
- Google Earth Engine, Sentinel-2, VIIRS, Copernicus DEM, Dynamic World, GHSL
- OpenStreetMap

## Kullanılacak Teknolojiler

| Alan | Teknoloji |
|---|---|
| Programlama | Python |
| Veri işleme | Pandas, NumPy |
| Coğrafi analiz | GeoPandas, QGIS, PySAL, pyproj |
| Uzaktan algılama | Google Earth Engine |
| Makine öğrenmesi | Scikit-learn, XGBoost, LightGBM |
| Model açıklanabilirliği | SHAP |
| Web uygulaması | Streamlit |
| Haritalama | Folium |
| Akademik arşiv | Zenodo |

## Proje Aşamaları

- [x] Çalışma alanının belirlenmesi (Silivri)
- [ ] 300 gerçek arsa ilanının toplanması
- [ ] Parsel koordinatlarının belirlenmesi
- [ ] Sentinel-2 RGB görüntüsünün hazırlanması (`gee/01_sentinel2_rgb.js` hazır)
- [ ] Coğrafi özniteliklerin çıkarılması (`gee/02_export_features.js`, `scripts/11_build_osm_layers.py` hazır)
- [ ] Mekânsal regresyon veri setinin oluşturulması (`scripts/02_merge_dataset.py` hazır)
- [ ] Global Moran's I analizi (kod hazır)
- [ ] LISA analizi (kod hazır)
- [ ] Makine öğrenmesi modellerinin eğitilmesi (kod hazır)
- [ ] Hiperparametre optimizasyonu (kod hazır)
- [ ] Mekânsal blok çapraz doğrulama (kod hazır)
- [ ] SHAP analizi (kod hazır)
- [ ] Arazi değer haritalarının oluşturulması (kod hazır)
- [x] Web tabanlı karar destek sistemi (demo veriyle çalışıyor)
- [ ] Uygulamanın çevrimiçi yayınlanması
- [ ] Zenodo arşivi ve DOI oluşturulması
- [ ] Final proje raporunun hazırlanması

"Kod hazır" = boru hattı sentetik demo verisiyle uçtan uca çalışıyor; gerçek veriyle çalıştırılınca işaretlenecek.

## Makine Öğrenmesi Modelleri

- Random Forest
- XGBoost
- LightGBM

Hedef log(TL/m²); doğrulama 2 km'lik mekânsal bloklarla GroupKFold (5 kat); her model için küçük bir hiperparametre ızgarası.

### Model Performansı

| Model | R² | RMSE (TL/m²) |
|---|---|---|
| Random Forest | - | - |
| XGBoost | - | - |
| LightGBM | - | - |

## Kurulum

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Gerçek veri yokken uygulama ilk açılışta **sentetik demo verisi** üretir, veri setini birleştirir ve modeli eğitir
(1-2 dk). Bu sırada her sayfada "DEMO MODU" uyarısı görünür. Gerçek veri geldiğinde demo kendiliğinden devre dışı kalır.

Boru hattını elle çalıştırmak için:

```powershell
python scripts/00_make_demo_data.py          # yalnızca demo
python scripts/02_merge_dataset.py           # ilanlar + öznitelikler -> data/processed/regression_dataset.csv
python scripts/03_spatial_autocorrelation.py # Moran's I + LISA -> outputs/
python scripts/04_train_models.py            # RF / XGB / LGBM + SHAP -> models/vNNN, outputs/
python scripts/05_predict_grid.py            # ızgara TL/m² + endeks -> outputs/
python -m pytest -q
```

## Veri Setleri

Her ilan seti `data/datasets/<ad>/` altında kendi veri seti, modeli ve sonuçlarıyla durur; sitede kenar çubuğundaki
**Veri seti** menüsünden geçiş yapılır. Şu an: **Silivri-300** (300 gerçek ilan, varsayılan) ve **Demo (sentetik)**.

Yeni bir set eklemek için iki yol var:

- Sitede **Veri Yükle ve Yeniden Eğit** sayfası → Excel / CSV / GeoJSON yükle → "Yeni veri seti oluştur".
- Komut satırı:

```powershell
python scripts/01_import_dataset.py "C:\Users\...\Downloads\Yeni-Set.xlsx" --label "Yeni Set"
```

Excel'de "İlanlar" sayfası okunur. Evet/Hayır sütunları (elektrik, su, denize_yakin, ...) ve yol cephesi varsa modele
öznitelik olarak girer. Her setin `raw/` klasörü (URL, ilan no, ada/parsel) ve modelleri git'e girmez; yalnızca
`meta.json` ve herkese açık `processed/regression_dataset.csv` commit edilir. Diğer betikler de `--dataset <ad>` alır.

## Klasör Yapısı

```
config/project.json              proje başlığı, üyeler, danışman, çalışma alanı, tarihler
data/templates/ilan_sablonu.csv  elle veri girişi şablonu
data/datasets/<ad>/               veri setleri (raw/ özel ve git dışı, processed/ herkese açık)
data/layers/                     çalışma zamanı katmanları: grid_features.parquet, osm_layers.csv
gee/                             GEE Code Editor betikleri (Sentinel-2 RGB, öznitelik export)       (1)
scripts/10_gee_raster_to_grid.py GEE GeoTIFF -> data/layers/grid_features.parquet                   (1)
scripts/11_build_osm_layers.py   OSM -> data/layers/osm_layers.csv (bir kez, veri hazırlarken)      (2)
scripts/02_merge_dataset.py      regression_dataset.csv, value_points.gpkg/.shp/.geojson/.csv       (2)
scripts/03_spatial_autocorrelation.py, src/arsa/spatial_stats.py   Moran's I, LISA                  (2)
src/arsa/model.py, scripts/04_train_models.py   modeller, blok CV, sürümleme, SHAP                  (3)
src/arsa/predict.py, scripts/05_predict_grid.py ızgara tahmini, endeks, ±%15 etiket                 (3)
streamlit_app.py, app/           web uygulaması                                                     (4)
src/arsa/features.py             herhangi bir konum için yerel öznitelik hesabı (ortak)
src/arsa/schema.py               şablon, doğrulama, gizlilik kuralları (ortak)
docs/data_dictionary.md          veri sözlüğü
```

Parçalar arası tek sözleşme: sütun adları `src/arsa/config.py` içindeki `RS_FEATURES`, `OSM_LAYERS`,
`LISTING_FEATURES` ile aynı olmalı (örneğin GEE export bant adları = `RS_FEATURES`).

## Web Uygulaması Sayfaları

Değer Haritası (tıkla-tahmin, ilan seçimi, imar / değer sınıfı filtresi) · Makul Fiyat Kontrolü (±%15: Ucuz / Makul / Pahalı) ·
İlan Arama (bütçe, m², imar; en uygun değerliler) · Senaryolar (KAKS değişimi, yeni metro / park) ·
Fiyat Endeksi (medyan = 100) · Model ve Mekânsal Analiz (karşılaştırma tablosu, SHAP, Moran's I / LISA, sürümler) ·
Veri Yükle ve Yeniden Eğit (CSV / GeoJSON doğrulama, yeniden eğitim, önce/sonra doğruluk, sürüm geri alma) · Sonuçları İndir · Hakkında

**Çalışma zamanında harici API yok:** uygulama çalışırken GEE, Google Maps, Overpass vb. çağrılmaz. Raster öznitelikler
`grid_features.parquet` (30 m ızgara, tampon ortalamaları), vektör öznitelikler `osm_layers.csv` (çizgiler 25 m aralıklı
noktalara dönüştürülmüş) olarak sunucuda saklanır; tıklanan her konumun öznitelikleri yerelde hesaplanır.
OpenStreetMap altlık haritası isteğe bağlıdır ve kenar çubuğundan kapatılabilir.

## Canlı Web Uygulaması

Henüz yayınlanmadı. Yayına alma: share.streamlit.io → New app → `ilhanbayazit/cbs-arsa-degerleme`, branch `main`,
file `streamlit_app.py`, Advanced settings → Python 3.12. Gerçek veri hazır olunca `.gitignore` içindeki
`data/processed/` ve `outputs/` satırlarını silip `data/layers/` ve `data/processed/` dosyalarını commit edin.

## Zenodo DOI

Projenin son sürümü tamamlandığında eklenecektir (zenodo.org → GitHub entegrasyonu → Release; tüm üyeler yazar,
açıklamada "Danışman: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab").

## Veri Gizliliği

- İlanlar manuel olarak toplanacaktır. Bot, scraper veya otomatik veri çekme kullanılmaz; sitelerin kullanım koşullarına uyulur.
- Satıcı adları ve telefon numaraları kaydedilmeyecektir (doğrulayıcı bu sütunları ve telefon numarasına benzeyen metni reddeder).
- Ham ilan verileri herkese açık depoda paylaşılmayacaktır (`data/raw/` git'e girmez).
- İlan numaraları ve URL adresleri özel rapor ekinde saklanacaktır.
- Yalnızca model için gerekli veriler paylaşılacaktır (koordinat, fiyat, m², imar, tarih + öznitelikler).

## Yasal Uyarı

Bu proje akademik amaçlarla geliştirilmektedir. Sistem tarafından üretilen değer tahminleri yalnızca yol gösterici niteliktedir ve lisanslı bir değerleme uzmanının resmî ekspertiz raporu yerine geçmez.
