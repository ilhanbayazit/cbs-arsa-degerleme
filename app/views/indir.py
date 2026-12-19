"""Değerleme sonuçlarını indir."""
import json

import pandas as pd
import streamlit as st

import core
from arsa import config as C

st.subheader("⬇️ Sonuçları İndir")
v = core.active_version()
vf = v.replace("/", "_")
lst = core.listings_with_pred(v)
cols = ["id", "latitude", "longitude", "imar_durumu", "m2", "fiyat_tl", "unit_tl_m2", "pred_tl_m2", "pred_price_tl",
        "value_ratio", "value_class"]
out = lst[cols].round(2).assign(latitude=lst.latitude.round(6), longitude=lst.longitude.round(6))

st.markdown(f"Model sürümü: **{v}** ({core.current_model().meta['best_model']}, {core.current_model().meta['created']})")
c1, c2, c3 = st.columns(3)
c1.download_button("İlan değerlemeleri (CSV)", out.to_csv(index=False).encode("utf-8-sig"), f"ilan_degerleme_{vf}.csv", "text/csv")
gj = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
     "properties": {k: r[k] for k in cols if k not in ("latitude", "longitude")}} for r in out.to_dict("records")]}
c2.download_button("İlan değerlemeleri (GeoJSON)", json.dumps(gj, ensure_ascii=False, default=float).encode("utf-8"),
                   f"ilan_degerleme_{vf}.geojson", "application/geo+json")
imar = c3.selectbox("Izgara için imar", C.IMAR_CLASSES, index=C.IMAR_CLASSES.index("Konut"))
g = core.grid_pred(v, imar)[["lat", "lon", "pred_tl_m2", "index"]].round({"lat": 6, "lon": 6, "pred_tl_m2": 3, "index": 3})
c3.download_button("Izgara tahmini + endeks (CSV)", g.to_csv(index=False).encode("utf-8-sig"),
                   f"izgara_tahmin_{imar}_{vf}.csv", "text/csv")
st.dataframe(out.head(50), hide_index=True, use_container_width=True)
st.caption("İndirilen sonuçlar yalnızca yol göstericidir; resmî ekspertiz değildir.")
