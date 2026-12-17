"""Arazi fiyat endeksi haritası (çalışma alanı medyanı = 100)."""
import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import core
from arsa import config as C

st.subheader("📈 Arazi Fiyat Endeksi")
st.caption("Her ızgara hücresinin tahmini TL/m² değeri, çalışma alanı medyanına bölünüp 100 ile çarpılır. "
           "100 = Silivri medyanı; 150 = medyanın %50 üstü.")

v = core.active_version()
imar = st.selectbox("İmar varsayımı (referans parsel)", C.IMAR_CLASSES, index=C.IMAR_CLASSES.index("Konut"))
g = core.grid_pred(v, imar)
med = g["pred_tl_m2"].median()

BINS = [0, 60, 80, 95, 105, 120, 150, np.inf]
LABELS = ["< 60", "60–80", "80–95", "95–105", "105–120", "120–150", "> 150"]
g = g.assign(index_class=pd.cut(g["index"], BINS, labels=LABELS, right=False).cat.codes.astype(float))

m = core.base_map()
core.add_grid_layer(m, g, "index_class", 0, len(LABELS) - 1, "Fiyat endeksi")
st_folium(m, height=560, use_container_width=True, returned_objects=[], key="ix_map")

import matplotlib
cm = matplotlib.colormaps["RdYlGn_r"]
items = "".join(
    f"<span style='display:inline-block;margin-right:12px'><span style='display:inline-block;width:14px;height:14px;"
    f"background:{matplotlib.colors.to_hex(cm(i / (len(LABELS) - 1)))};border:1px solid #888;vertical-align:middle'></span> {lab}</span>"
    for i, lab in enumerate(LABELS))
st.markdown(f"<b>Fiyat endeksi (medyan = 100 = {med:,.0f} TL/m²)</b><br>{items}", unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Medyan (endeks 100)", f"{med:,.0f} TL/m²")
c2.metric("En düşük %10", f"{np.percentile(g['index'], 10):.0f}")
c3.metric("En yüksek %10", f"{np.percentile(g['index'], 90):.0f}")
c4.metric("Hücre sayısı", f"{len(g):,}")
dist = pd.Series(pd.Categorical.from_codes(g["index_class"].astype(int), LABELS)).value_counts().reindex(LABELS)
st.bar_chart(dist, x_label="Endeks sınıfı", y_label="Hücre sayısı")
