"""Entry point: `streamlit run streamlit_app.py` (also the Streamlit Community Cloud entry file).

The header (title, members, advisor) and the disclaimer are rendered here, so they
appear on every page.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import streamlit as st

from arsa import config as C

st.set_page_config(page_title=C.PROJECT["short_title"], page_icon="🗺️", layout="wide")

import core  # noqa: E402  (after set_page_config)

V = "app/views/"
pages = {
    "Harita ve Tahmin": [
        st.Page(V + "harita.py", title="Değer Haritası", icon="🗺️", default=True),
        st.Page(V + "fiyat_kontrol.py", title="Makul Fiyat Kontrolü", icon="⚖️"),
        st.Page(V + "arama.py", title="İlan Arama", icon="🔎"),
        st.Page(V + "senaryo.py", title="Senaryolar", icon="🧪"),
        st.Page(V + "endeks.py", title="Fiyat Endeksi", icon="📈"),
    ],
    "Veri ve Model": [
        st.Page(V + "analiz.py", title="Model ve Mekânsal Analiz", icon="📊"),
        st.Page(V + "veri_yukle.py", title="Veri Yükle ve Yeniden Eğit", icon="⬆️"),
        st.Page(V + "indir.py", title="Sonuçları İndir", icon="⬇️"),
        st.Page(V + "hakkinda.py", title="Hakkında", icon="ℹ️"),
    ],
}
pg = st.navigation(pages)
core.page_setup()
pg.run()
core.footer()
