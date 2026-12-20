# Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi

[![DOI](https://zenodo.org/badge/github/1500653245.svg)](https://doi.org/10.5281/zenodo.25421098)

**Proje sürümü:** v1.0.3 | **Aktif model:** LightGBM v001

## Proje Bilgileri

| Bilgi | Açıklama |
|---|---|
| Üniversite | Karabük Üniversitesi |
| Bölüm | Bilgisayar Mühendisliği |
| Ders | Coğrafi Bilgi Sistemleri |
| Ders kodu | BSM419 |
| Öğrenci | İlhan Bayazıt |
| Öğrenci numarası | 2110205068 |
| Danışman | Dr. Öğr. Üyesi Sohaib K. M. Abujayyab |
| Yıl | 2026 |

## Proje Bağlantıları

- [Canlı Streamlit uygulaması](https://ilhanbayazit-arsa-degerleme.streamlit.app/)
- [GitHub kaynak kodları](https://github.com/ilhanbayazit/cbs-arsa-degerleme)
- [GitHub v1.0.3 sürümü](https://github.com/ilhanbayazit/cbs-arsa-degerleme/releases/tag/v1.0.3)
- [Zenodo v1.0.3 akademik arşivi](https://doi.org/10.5281/zenodo.25429220)
- [Zenodo tüm sürümler](https://doi.org/10.5281/zenodo.25421098)

## Projenin Amacı

Bu proje, Coğrafi Bilgi Sistemleri (CBS), uzaktan algılama ve makine öğrenmesi yöntemlerini birleştirerek arsa birim fiyatlarını (TL/m²) tahmin etmeyi amaçlamaktadır.

Geliştirilen web tabanlı karar destek sistemi; konumsal değer tahmini, ilan karşılaştırması, mekânsal analiz, senaryo değerlendirmesi ve arazi değer haritalarının oluşturulmasını sağlar.

## Çalışma Alanı ve Veri Seti

| Özellik | Değer |
|---|---|
| Çalışma alanı | Silivri, İstanbul, Türkiye |
| Gerçek ilan sayısı | 300 |
| İlan yayın tarihleri | 5–19 Aralık 2026 |
| Veri toplama tarihi | 19 Aralık 2026 |
| Sentinel-2 RGB tarihi | 17 Aralık 2026 |
| Model özniteliği | 22 |
| Izgara çözünürlüğü | 30 metre |
| Geçerli ızgara hücresi | 955.411 |
| Koordinat sistemi | WGS 84 / UTM Zone 35N (EPSG:32635) |
| Aktif veri seti | silivri-300-final |

## Veri Kaynakları

- Herkese açık emlak ilanları
- Google Earth Engine
- Sentinel-2 yüzey yansıması
- VIIRS gece ışıkları
- Copernicus DEM
- Dynamic World
- GHSL yapılaşma verileri
- OpenStreetMap

## Model Öznitelikleri

### İlan öznitelikleri (5)

imar_code, kaks, gabari, log_m2, tapu_code

### OpenStreetMap öznitelikleri (8)

d_center, d_coast, d_highway, d_hospital, d_mainroad, d_park, d_school, d_transit

### Uzaktan algılama öznitelikleri (9)

elevation, slope, ndvi, ndbi, mndwi, viirs, tree_frac, built_frac, built_change

Ayrıntılı açıklamalar: [Veri sözlüğü](docs/data_dictionary.md).

## Makine Öğrenmesi ve Model Performansı

Random Forest, XGBoost ve LightGBM algoritmaları karşılaştırılmıştır.

Model hedefi log(TL/m²) olarak tanımlanmış, hiperparametre optimizasyonu ve doğrulama işlemleri 2 km mekânsal bloklara dayalı 5 katlı GroupKFold yöntemiyle gerçekleştirilmiştir.

| Model | R² | RMSE (TL/m²) | MAE (TL/m²) |
|---|---:|---:|---:|
| Random Forest | 0.680755 | 4587.82 | 2423.69 |
| XGBoost | 0.678165 | 4606.39 | 2327.35 |
| **LightGBM** | **0.686396** | **4547.11** | 2378.21 |

LightGBM, en yüksek R² ve en düşük RMSE değerleri nedeniyle aktif model olarak seçilmiştir. En düşük MAE değerini XGBoost vermiştir.

Hiperparametre seçimi ve performans değerlendirmesi aynı çapraz doğrulama düzenine dayanmaktadır. Sonuçlar bağımsız test performansı olarak değerlendirilmemelidir.

## Mekânsal Otokorelasyon Analizi

| Gösterge | Sonuç |
|---|---:|
| Global Moran I | 0.586 |
| Z skoru | 22.70 |
| Permütasyon p değeri | 0.001 |
| Komşu sayısı | 8 |

### LISA Küme Sonuçları

| Küme | İlan sayısı |
|---|---:|
| High-High | 71 |
| Low-Low | 68 |
| High-Low | 6 |
| Low-High | 3 |
| Anlamsız | 152 |
| Toplam | 300 |

Sonuçlar, ilan birim fiyatlarında pozitif mekânsal otokorelasyon bulunduğunu göstermektedir.

## SHAP Model Açıklanabilirliği

Ortalama mutlak SHAP değerlerine göre en etkili beş öznitelik:

| Öznitelik | Ortalama mutlak SHAP |
|---|---:|
| İmar durumu | 0.330221 |
| Arsa alanı (logaritmik) | 0.173371 |
| Kıyıya uzaklık | 0.148151 |
| Gece ışıkları | 0.142596 |
| Yapılaşma oranı | 0.136931 |

SHAP değerleri logaritmik model çıktısına yapılan katkıları göstermektedir. Nedensellik kanıtı değildir.

## Arazi Değer Haritaları

- 30 metre çözünürlüklü düzenli ızgara
- 955.411 benzersiz ızgara hücresi
- İmar durumuna göre değer tahmini
- Fiyat endeksi: medyan = 100
- Makul fiyat toleransı: ±%15
- CSV ve GeoJSON çıktılarında 6 ondalık koordinat hassasiyeti

## Web Uygulaması

Uygulama aşağıdaki işlevleri içerir:

1. Değer haritası ve konumsal tahmin
2. Makul fiyat kontrolü
3. Bütçe, alan ve imar durumuna göre ilan arama
4. KAKS, metro ve park senaryoları
5. Fiyat endeksi haritası
6. Model karşılaştırması, SHAP, Moran I ve LISA
7. Veri yükleme, doğrulama ve yeniden eğitim
8. Model sürüm yönetimi
9. CSV ve GeoJSON sonuç indirme

Tahmin işlemleri yerel öznitelik katmanları kullanılarak gerçekleştirilir. Çalışma sırasında GEE veya Overpass API çağrısı yapılması gerekmez. Çevrimiçi harita altlığı isteğe bağlıdır.

## Kullanılan Teknolojiler

| Alan | Teknoloji |
|---|---|
| Programlama | Python |
| Veri işleme | Pandas, NumPy |
| Coğrafi veri işleme | GeoPandas, pyproj, Rasterio |
| Uzaktan algılama | Google Earth Engine |
| Mekânsal analiz | PySAL |
| Makine öğrenmesi | Scikit-learn, XGBoost, LightGBM |
| Açıklanabilirlik | SHAP |
| Web uygulaması | Streamlit |
| Haritalama | Folium |
| Sürüm kontrolü | Git, GitHub |
| Akademik arşiv | Zenodo |

## Kurulum ve Çalıştırma

Python ortamını oluşturun:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Yerel uygulama adresi: http://localhost:8501

### Akademik Analizleri Yeniden Üretme

```powershell
python scripts/03_spatial_autocorrelation.py --dataset silivri-300-final
python scripts/04_train_models.py --dataset silivri-300-final
python scripts/05_predict_grid.py --dataset silivri-300-final
```

Yeniden eğitim işlemi yeni bir model sürümü oluşturabilir.

### Yeni Veri Seti Ekleme

Web uygulamasındaki Veri Yükle ve Yeniden Eğit sayfasından Excel, CSV veya GeoJSON dosyası yüklenebilir.

Komut satırı alternatifi:

```powershell
python scripts/01_import_dataset.py "Yeni-Set.xlsx" --label "Yeni Set"
```

Veri giriş şablonu: `data/templates/ilan_sablonu.csv`

## Proje Klasör Yapısı

```text
cbs-arsa-degerleme/
├── app/                     Streamlit sayfaları
├── config/                  Proje yapılandırması
├── data/
│   ├── datasets/            Veri setleri, modeller ve sonuçlar
│   ├── layers/              Yerel coğrafi öznitelik katmanları
│   └── templates/           Veri giriş şablonları
├── docs/                    Teknik belgeler ve veri sözlüğü
├── gee/                     Google Earth Engine betikleri
├── notebooks/               Analiz defterleri
├── scripts/                 Veri hazırlama ve eğitim betikleri
├── src/arsa/                Temel uygulama modülleri
├── tests/                   Yazılım testleri
├── streamlit_app.py         Uygulama giriş noktası
├── requirements.txt         Python bağımlılıkları
└── README.md                Proje açıklaması
```

## Veri Erişimi ve Gizlilik

İşlenmiş model verileri ve gerekli çalışma zamanı katmanları proje deposu ve akademik arşiv kapsamında paylaşılmaktadır.

- Ham ilan dosyaları özel tutulur.
- Satıcı adı ve telefon numarası paylaşılmaz.
- İlan numaraları ve kaynak URL adresleri özel rapor ekinde saklanır.
- Herkese açık veri setinde model için gerekli değişkenler kullanılır.
- Veri toplama yöntemi manuel ilan derlemesine dayanmaktadır.

## Bilimsel Sınırlılıklar

- İlan fiyatları gerçekleşmiş satış fiyatları değildir.
- İlan koordinatları resmî kadastro doğruluğunu garanti etmez.
- Eksik KAKS ve gabari değerlerinin işlenmesi model sonuçlarını etkileyebilir.
- Veri seti 300 ilan ve Silivri ilçesi ile sınırlıdır.
- Mekânsal çapraz doğrulama bağımsız dış test yerine geçmez.
- Senaryo tahminleri kesin veya nedensel fiyat değişimi olarak yorumlanmamalıdır.

## Akademik Arşiv ve Atıf

Bayazıt, İ. (2026). Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi (v1.0.3). Zenodo.

https://doi.org/10.5281/zenodo.25429220

Danışman: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab.

## Lisans

Proje kaynak kodları MIT lisansı kapsamında yayımlanmıştır. Üçüncü taraf veri kaynaklarının kendi lisans ve kullanım koşulları geçerlidir.

## Yasal Uyarı

Bu proje akademik amaçlarla geliştirilmiştir. Sistem tarafından üretilen değer tahminleri yalnızca yol gösterici niteliktedir ve lisanslı bir değerleme uzmanının resmî ekspertiz raporu yerine geçmez.
