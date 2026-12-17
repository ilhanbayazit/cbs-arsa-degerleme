# Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi

## Proje Bilgileri

- **Üniversite:** Karabük Üniversitesi
- **Bölüm:** Bilgisayar Mühendisliği
- **Ders:** Coğrafi Bilgi Sistemleri
- **Ders Kodu:** BSM419
- **Danışman:** Dr. Öğr. Üyesi Sohaib K. M. Abujayyab
- **Yıl:** 2026

## Grup Üyeleri

| Ad Soyad | Öğrenci Numarası |
|---|---|
| İlhan Bayazıt | 2110205068 |

## Projenin Amacı

Bu proje, Coğrafi Bilgi Sistemleri (CBS) ve makine öğrenmesi yöntemleri kullanılarak arsa birim fiyatlarının (TL/m²) tahmin edilmesini amaçlamaktadır.

Geliştirilecek web tabanlı karar destek sistemi, arazi alıcılarına, değerleme uzmanlarına, belediyelere ve şehir planlamacılarına yardımcı olacaktır.

## Çalışma Alanı

- **Ülke:** Türkiye
- **İl:** İstanbul
- **İlçe:** Henüz belirlenmedi
- **Minimum ilan sayısı:** 300
- **Minimum öznitelik sayısı:** 15

## Veri Kaynakları

- Sahibinden
- Hepsiemlak
- Emlakjet
- TKGM Parsel Sorgu
- Google Earth Engine
- Sentinel-2
- OpenStreetMap

## Kullanılacak Teknolojiler

| Alan | Teknoloji |
|---|---|
| Programlama | Python |
| Veri işleme | Pandas, NumPy |
| Coğrafi analiz | GeoPandas, QGIS, PySAL |
| Uzaktan algılama | Google Earth Engine |
| Makine öğrenmesi | Scikit-learn, XGBoost, LightGBM |
| Model açıklanabilirliği | SHAP |
| Web uygulaması | Streamlit |
| Haritalama | Folium |
| Akademik arşiv | Zenodo |

## Proje Aşamaları

- [ ] Çalışma alanının belirlenmesi
- [ ] 300 gerçek arsa ilanının toplanması
- [ ] Parsel koordinatlarının belirlenmesi
- [ ] Sentinel-2 RGB görüntüsünün hazırlanması
- [ ] Coğrafi özniteliklerin çıkarılması
- [ ] Mekânsal regresyon veri setinin oluşturulması
- [ ] Global Moran's I analizi
- [ ] LISA analizi
- [ ] Makine öğrenmesi modellerinin eğitilmesi
- [ ] Hiperparametre optimizasyonu
- [ ] Mekânsal blok çapraz doğrulama
- [ ] SHAP analizi
- [ ] Arazi değer haritalarının oluşturulması
- [ ] Web tabanlı karar destek sistemi
- [ ] Uygulamanın çevrimiçi yayınlanması
- [ ] Zenodo arşivi ve DOI oluşturulması
- [ ] Final proje raporunun hazırlanması

## Makine Öğrenmesi Modelleri

- Random Forest
- XGBoost
- LightGBM

### Model Performansı

| Model | R² | RMSE (TL/m²) |
|---|---|---|
| Random Forest | - | - |
| XGBoost | - | - |
| LightGBM | - | - |

## Kurulum

Proje geliştirme aşamasındadır. Kurulum ve çalıştırma talimatları eklenecektir.

## Canlı Web Uygulaması

Henüz yayınlanmadı.

## Zenodo DOI

Projenin son sürümü tamamlandığında eklenecektir.

## Veri Gizliliği

- İlanlar manuel olarak toplanacaktır.
- Satıcı adları ve telefon numaraları kaydedilmeyecektir.
- Ham ilan verileri herkese açık depoda paylaşılmayacaktır.
- İlan numaraları ve URL adresleri özel rapor ekinde saklanacaktır.
- Yalnızca model için gerekli veriler paylaşılacaktır.

## Yasal Uyarı

Bu proje akademik amaçlarla geliştirilmektedir. Sistem tarafından üretilen değer tahminleri yalnızca yol gösterici niteliktedir ve lisanslı bir değerleme uzmanının resmî ekspertiz raporu yerine geçmez.
