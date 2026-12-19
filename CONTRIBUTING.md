# Çalışma düzeni (4 kişi)

Teslim: **20 Aralık 2026**. Commit geçmişi her üyenin katkısını göstermeli, bu yüzden herkes **kendi GitHub hesabıyla** commit atar.

## Git akışı

```powershell
git clone https://github.com/ilhanbayazit/cbs-arsa-degerleme.git
cd cbs-arsa-degerleme
git config user.name "Ad Soyad"; git config user.email "github-epostaniz"
git checkout -b uye1-gee          # uye2-osm, uye3-model, uye4-app
# ... çalış ...
git add <dosyalar>; git commit -m "GEE: NDVI/NDBI export"
git push -u origin uye1-gee       # GitHub'da Pull Request aç, bir arkadaş baksın, main'e birleştir
git checkout main; git pull       # her gün başında
```

Aynı dosyada iki kişi çalışmasın. Ortak dosyalar (`src/arsa/config.py`, `src/arsa/features.py`, `src/arsa/schema.py`)
değişecekse önce grupta konuşun.

## Görevler ve "bitti" tanımı

### Herkes: ilan toplama (en az 300 toplam, kişi başı ~80)
- [ ] `data/templates/ilan_sablonu.csv` biçiminde kendi dosyanız: `data/raw/ilanlar_<ad>.csv` (git'e girmez, grup içinde paylaşın)
- [ ] Satıcı adı / telefon YOK, URL ve ilan no VAR, koordinat = parsel merkezi
- [ ] Birleştirme: tek Excel/CSV yapın, `python scripts/01_import_dataset.py <dosya> --label "Ad"` hatasız geçsin

### Üye 1: GEE uzaktan algılama
- [ ] `gee/01_sentinel2_rgb.js`: RGB görüntü + tarih -> rapora ekran görüntüsü, tarihi `config/project.json`'a yaz
- [ ] `gee/02_export_features.js`: GeoTIFF export (bant adları = `RS_FEATURES`)
- [ ] `python scripts/10_gee_raster_to_grid.py silivri_rs_features.tif` -> `data/layers/grid_features.parquet`
  (dosya > 100 MB olursa `--step 2` kullanın)
- [ ] `docs/data_dictionary.md` içindeki RS tarih/çözünürlük satırlarını güncelle

### Üye 2: OSM + veri seti + mekânsal istatistik
- [ ] `pip install -r requirements-dev.txt`; `python scripts/11_build_osm_layers.py` -> `data/layers/osm_layers.csv`
- [ ] `python scripts/02_merge_dataset.py` -> `regression_dataset.csv`, `value_points.gpkg/.shp/.geojson`
- [ ] `python scripts/03_spatial_autocorrelation.py` -> Moran's I + LISA haritası (rapora)
- [ ] İsteğe bağlı: `esda` ile sonucu çapraz kontrol et (notebooks/)

### Üye 3: Modeller
- [ ] `python scripts/04_train_models.py` -> karşılaştırma tablosu, en iyi model, SHAP grafiği
- [ ] Hiperparametre ızgaralarını `src/arsa/model.py` `MODEL_SPECS` içinde genişlet / ayarla
- [ ] `python scripts/05_predict_grid.py` -> ızgara tahmini ve endeks
- [ ] Rapor için: model tablosu, SHAP yorumu, harita görselleri

### Üye 4: Web uygulaması
- [ ] `streamlit run streamlit_app.py`: tüm sayfaları gerçek veriyle test et
- [ ] Streamlit Community Cloud'a yayınla, bağlantıyı README ve `config/project.json` (`hosted_url`) içine yaz
- [ ] Gerekirse mahalle sınırlarıyla endeks (isteğe bağlı)

### Son gün (hep birlikte)
- [ ] `config/project.json`: gerçek ad, numara, tarih
- [ ] GitHub Release + Zenodo DOI, rozet README'ye
- [ ] Rapor: kapak (başlık, üyeler, numaralar, danışman), GitHub + DOI + uygulama bağlantısı; URL/ilan no listesi özel ek
