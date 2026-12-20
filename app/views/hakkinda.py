"""Proje, yöntem ve veri kaynakları."""
from pathlib import Path
import pandas as pd
import streamlit as st

import core
from arsa import config as C

P = C.PROJECT
st.subheader("ℹ️ Hakkında")
st.markdown(f"""
**{P['title']}**

- **Ders:** {P['course']}
- **Danışman:** {P['advisor']}
- **Çalışma alanı:** {P['study_area']['name']}
- **İlan toplama dönemi:** {P['listing_collection']['start_date']} – {P['listing_collection']['end_date']} (elle toplandı; bot / otomatik veri çekme kullanılmadı)
- **Sentinel-2 görüntü tarihi:** {P['sentinel2_image_date']}
- **GitHub:** {P['github_url']}  {('· **DOI:** ' + P['zenodo_doi']) if P['zenodo_doi'] else ''}
""")
st.markdown("#### Çalışma Alanı — Sentinel-2 Uydu Görüntüsü")

image_path = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "image"
    / "silivri_sentinel2_2026-12-17_etiketli.png"
)

if image_path.exists():
    st.image(
        str(image_path),
        caption="Silivri, İstanbul | Sentinel-2 RGB | 17.12.2026 | Kaynak: Copernicus / Google Earth Engine",
        use_container_width=True
    )
else:
    st.warning("Uydu görüntüsü dosyası bulunamadı.")

st.markdown("#### Grup üyeleri")
st.dataframe(pd.DataFrame(P["members"]).rename(columns={"name": "Ad Soyad", "student_no": "Öğrenci No", "role": "Sorumluluk"}),
             hide_index=True, use_container_width=True)
st.markdown("""
#### Yöntem
1. Satılık arsa ilanları elle toplandı; satıcı adı / telefon kaydedilmedi. Hedef: `unit_tl_m2 = Fiyat / m²`.
2. Her ilan noktası için ilan öznitelikleri, Google Earth Engine uzaktan algılama öznitelikleri ve OpenStreetMap erişilebilirlik öznitelikleri hesaplandı.
3. Birim fiyatın mekânsal özilişkisi Global Moran's I ve LISA ile test edildi.
4. Random Forest, XGBoost ve LightGBM; mekânsal blok çapraz doğrulama ile karşılaştırıldı, en iyi model SHAP ile açıklandı.
5. En iyi model tüm alan ızgarasında çalıştırılarak TL/m² ve fiyat endeksi (medyan = 100) haritaları üretildi.

#### Çevrimdışı arka uç
Uygulama çalışırken GEE, Google Maps veya başka bir harici API çağrılmaz. Tüm öznitelik katmanları
(`grid_features.parquet`, `osm_layers.csv`) ve model sunucuda saklanır; tıklanan her konumun öznitelikleri yerelde hesaplanır.
Altlık harita isteğe bağlıdır (kenar çubuğundan kapatılabilir).
""")
st.markdown("#### Öznitelik sözlüğü")
st.dataframe(pd.DataFrame([{"sütun": k, "birim": u, "kaynak / açıklama": d} for k, (u, d) in C.FEATURE_DOCS.items()]),
             hide_index=True, use_container_width=True)
