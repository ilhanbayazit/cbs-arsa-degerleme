"""Senaryolar: emsal (KAKS) değişimi, yeni metro/istasyon veya park ekleme."""
import folium
import numpy as np
import streamlit as st
from streamlit_folium import st_folium

import core
from arsa import config as C
from arsa.features import to_xy
from arsa.predict import predict_grid, reference_parcel

st.subheader("🧪 Senaryo Analizi")
st.caption("Bir senaryo tanımlayın; model tüm ızgarada yeniden tahmin yapar ve değer değişimini gösterir. "
           "Tüm hesap yerel katmanlarla yapılır.")

v = core.active_version()
model, store = core.current_model(), core.store()
ds = core.training_dataset()

c1, c2 = st.columns([1, 2])
with c1:
    imar = st.selectbox("İmar varsayımı", C.IMAR_CLASSES, index=C.IMAR_CLASSES.index("Konut"))
    base = reference_parcel(ds, imar)
    st.markdown("**Emsal (KAKS) senaryosu**")
    kaks_new = st.slider("Yeni KAKS", 0.0, 3.0, float(base["kaks"]), 0.05,
                         help=f"Mevcut referans KAKS: {base['kaks']:.2f}")
    st.markdown("**Yeni tesis ekle** (haritaya tıklayın)")
    kind = st.radio("Eklenecek", ["Metro / raylı istasyon", "Park"], horizontal=True)
    pts = st.session_state.setdefault("sc_pts", [])
    if st.button("Eklenen tesisleri temizle"):
        pts.clear()
    radius = st.slider("Etki raporu yarıçapı (m)", 250, 5000, 1500, 250)

with c2:
    m = core.base_map()
    for p in pts:
        folium.Marker([p["lat"], p["lon"]], tooltip=p["kind"],
                      icon=folium.Icon(color="purple" if p["kind"].startswith("Metro") else "green")).add_to(m)
    out = st_folium(m, height=380, use_container_width=True, returned_objects=["last_clicked"], key="sc_map")
    if out and out.get("last_clicked"):
        c = out["last_clicked"]
        if not pts or (pts[-1]["lat"], pts[-1]["lon"]) != (c["lat"], c["lng"]):
            pts.append({"lat": c["lat"], "lon": c["lng"], "kind": kind})
            st.rerun()

extra = {}
for p in pts:
    layer = "transit" if p["kind"].startswith("Metro") else "park"
    x, y = to_xy(p["lat"], p["lon"])
    extra.setdefault(layer, []).append([float(x), float(y)])
extra = {k: np.array(v_) for k, v_ in extra.items()}

if not pts and abs(kaks_new - base["kaks"]) < 1e-9:
    st.info("KAKS'ı değiştirin veya haritaya bir tesis ekleyin.")
    st.stop()

with st.spinner("Senaryo hesaplanıyor..."):
    before = core.grid_pred(v, imar)
    after = predict_grid(model, store, base, extra=extra or None, overrides={"kaks": kaks_new})
    delta = before[["lat", "lon", "x", "y"]].copy()
    delta["pct"] = (after["pred_tl_m2"].to_numpy() / before["pred_tl_m2"].to_numpy() - 1) * 100

lim = max(1.0, float(np.nanpercentile(np.abs(delta["pct"]), 99)))
m2 = core.base_map()
core.add_grid_layer(m2, delta, "pct", -lim, lim, "Değişim %", cmap="RdBu_r")
for p in pts:
    folium.Marker([p["lat"], p["lon"]], tooltip=p["kind"]).add_to(m2)
st_folium(m2, height=480, use_container_width=True, returned_objects=[], key="sc_res")
st.markdown(core.legend_html("Tahmini değer değişimi (%)", -lim, lim, "RdBu_r", "{:+.1f}"), unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
c1.metric("Ortalama değişim (tüm alan)", f"{delta['pct'].mean():+.2f}%")
if pts:
    px, py = to_xy(np.array([p["lat"] for p in pts]), np.array([p["lon"] for p in pts]))
    d = np.min(np.hypot(delta["x"].to_numpy()[:, None] - px[None], delta["y"].to_numpy()[:, None] - py[None]), axis=1)
    near = d <= radius
    c2.metric(f"{radius} m içi ortalama değişim", f"{delta['pct'][near].mean():+.2f}%" if near.any() else "-")
    c3.metric(f"{radius} m içi hücre sayısı", int(near.sum()))
st.caption("Not: Senaryo etkisi modelin öğrendiği ilişkilere dayanır; nedensel bir kanıt değildir.")
