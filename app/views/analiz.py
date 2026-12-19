"""Model karşılaştırması, SHAP açıklaması, Moran's I ve LISA."""
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import core
from arsa import config as C
from arsa.model import load_registry, shap_importance
from arsa.spatial_stats import lisa, morans_i

st.subheader("📊 Model ve Mekânsal Analiz")
model = core.current_model()
meta = model.meta
ds = core.training_dataset()

t1, t2, t3, t4 = st.tabs(["Model karşılaştırma", "SHAP", "Moran's I / LISA", "Model sürümleri"])

with t1:
    st.markdown(f"**Doğrulama:** {meta['cv']['scheme']} · eğitim satırı: {meta['n_train']} · hedef: log(TL/m²), "
                "metrikler TL/m² ölçeğinde")
    comp = pd.DataFrame(meta["comparison"]).rename(columns={"model": "Model", "r2": "R²", "rmse": "RMSE (TL/m²)",
                                                            "mae": "MAE (TL/m²)", "params": "En iyi parametreler"})
    st.dataframe(comp.round({"R²": 3, "RMSE (TL/m²)": 0, "MAE (TL/m²)": 0}), hide_index=True, use_container_width=True)
    st.success(f"En iyi model: **{meta['best_model']}** (sürüm {model.version}, {meta['created']})")
    allres = model.dir / "cv_results.csv"
    if allres.exists():
        with st.expander("Tüm hiperparametre denemeleri"):
            st.dataframe(pd.read_csv(allres).round(3), hide_index=True, use_container_width=True)

with t2:
    @st.cache_data
    def _shap(version):
        imp, values, sample = shap_importance(core.model(version), ds)
        return imp
    imp = _shap(core.active_version())
    doc = {k: v[1] for k, v in C.FEATURE_DOCS.items()}
    st.markdown("Ortalama |SHAP| değeri: özniteliğin log(TL/m²) tahminine ortalama katkısı.")
    st.bar_chart(imp.sort_values(), horizontal=True)
    st.dataframe(pd.DataFrame({"öznitelik": imp.index, "ortalama |SHAP|": imp.values.round(4),
                               "açıklama": [doc.get(i, "") for i in imp.index]}), hide_index=True, use_container_width=True)
    png = core.current_ds().outputs / "shap_summary.png"
    if png.exists():
        st.image(str(png), caption="SHAP özet grafiği (scripts/04_train_models.py)")

with t3:
    k = st.slider("Komşu sayısı (kNN ağırlık)", 4, 16, 8)
    import numpy as np
    @st.cache_data
    def _moran(key, n, k):
        v = np.log(ds[C.TARGET])
        r = morans_i(v, ds["x"], ds["y"], k=k)
        Ii, p, cl = lisa(v, ds["x"], ds["y"], k=k)
        return r, cl, p
    r, cl, p = _moran(core.active_version(), len(ds), k)
    c1, c2, c3 = st.columns(3)
    c1.metric("Global Moran's I", f"{r.I:.3f}")
    c2.metric("z-skoru", f"{r.z:.2f}")
    c3.metric("p (permütasyon)", f"{r.p_sim:.3f}")
    st.caption("Değişken: log(TL/m²). I > 0 ve p < 0.05 → birim fiyatlar mekânsal olarak kümeleniyor.")
    colors = {"HH": "#d7191c", "LL": "#2c7bb6", "HL": "#fdae61", "LH": "#abd9e9", "Anlamsız": "#bbbbbb"}
    m = core.base_map()
    for (lat, lon, c) in zip(ds["latitude"], ds["longitude"], cl):
        folium.CircleMarker([lat, lon], radius=5, color="#333", weight=0.5, fill=True, fill_color=colors[c],
                            fill_opacity=0.9, tooltip=c).add_to(m)
    st_folium(m, height=480, use_container_width=True, returned_objects=[], key="lisa_map")
    st.markdown(" ".join(f"<span style='color:{c}'>●</span> {k_} ({(cl == k_).sum()})" for k_, c in colors.items()),
                unsafe_allow_html=True)

with t4:
    reg = load_registry(core.current_ds().models)
    rows = [{"sürüm": x["version"], "tarih": x["created"], "model": x["best_model"], "n": x["n_train"],
             "R²": round(x["cv"]["r2"], 3), "RMSE": round(x["cv"]["rmse"]), "not": x.get("note", ""),
             "aktif": "✅" if x["version"] == reg["active"] else ""} for x in reg["versions"]]
    st.dataframe(pd.DataFrame(rows[::-1]), hide_index=True, use_container_width=True)
