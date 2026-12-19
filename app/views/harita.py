"""Değer haritası: tıkla-tahmin et, ilan seç, imar / değer sınıfı filtresi."""
import numbers

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import core
from arsa import config as C


def _fmt(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "-"
    if isinstance(v, numbers.Real):
        return f"{v:,.2f}".rstrip("0").rstrip(".") if abs(v) < 100 else f"{v:,.0f}"
    return str(v)


def feature_table(row) -> pd.DataFrame:
    """All remote-sensing and accessibility features of one row, rounded, with unit and source."""
    rows = []
    for grp, feats in [("Uzaktan algılama (GEE)", C.RS_FEATURES), ("Erişilebilirlik (OSM)", C.OSM_FEATURES)]:
        for f_ in feats:
            v = row.get(f_) if hasattr(row, "get") else row[f_]
            unit, doc = C.FEATURE_DOCS.get(f_, ("", ""))
            val = "-" if v is None or pd.isna(v) else (f"{v:,.0f}" if unit == "m" else f"{v:,.3f}")
            rows.append({"grup": grp, "öznitelik": f_, "değer": val, "birim": unit, "açıklama": doc})
    return pd.DataFrame(rows)

st.subheader("🗺️ Arazi Değer Haritası")
st.caption("Haritada herhangi bir noktaya tıklayın: o konum için tahmini TL/m² hesaplanır. "
           "Bir ilan noktasına tıklarsanız ilan ayrıntıları gösterilir.")

v = core.active_version()
lst = core.listings_with_pred(v)

with st.sidebar:
    st.markdown("**Filtreler**")
    imar_sel = st.multiselect("İmar durumu", sorted(lst["imar_durumu"].unique()), key="h_imar")
    cls_sel = st.multiselect("Değer sınıfı", ["Ucuz", "Makul", "Pahalı"], key="h_cls")
    grid_imar = st.selectbox("Isı haritası için imar varsayımı", C.IMAR_CLASSES, index=C.IMAR_CLASSES.index("Konut"))
    layer = st.radio("Arka plan katmanı", ["Tahmini TL/m²", "Yok"], horizontal=True)

f = lst
if imar_sel:
    f = f[f["imar_durumu"].isin(imar_sel)]
if cls_sel:
    f = f[f["value_class"].isin(cls_sel)]

g = core.grid_pred(v, grid_imar)
vmin, vmax = g["pred_tl_m2"].quantile([0.02, 0.98])
m = core.base_map()
if layer != "Yok":
    core.add_grid_layer(m, g, "pred_tl_m2", vmin, vmax, "Tahmini TL/m²")
core.add_listing_markers(m, f)
click = st.session_state.get("h_click")
if click:
    folium.Marker([click[0], click[1]], icon=folium.Icon(color="blue", icon="info-sign")).add_to(m)

c1, c2 = st.columns([3, 2])
with c1:
    out = st_folium(m, height=560, use_container_width=True, returned_objects=["last_clicked", "last_object_clicked"],
                    key="h_map")
    if layer != "Yok":
        st.markdown(core.legend_html(f"Tahmini birim değer (TL/m²), imar = {grid_imar}", vmin, vmax), unsafe_allow_html=True)
    st.caption(f"Gösterilen ilan: {len(f)} / {len(lst)} · Renk: "
               "<span style='color:#1a9641'>●</span> Ucuz  <span style='color:#f4c542'>●</span> Makul  "
               "<span style='color:#d7191c'>●</span> Pahalı (±%15)", unsafe_allow_html=True)

obj = (out or {}).get("last_object_clicked")
clk = (out or {}).get("last_clicked")
# Decide what the user clicked last: a listing marker (object) or an empty map spot.
if obj and obj != st.session_state.get("h_prev_obj"):
    st.session_state["h_mode"] = "listing"
elif clk and clk != st.session_state.get("h_prev_clk"):
    st.session_state["h_mode"] = "point"
st.session_state["h_prev_obj"], st.session_state["h_prev_clk"] = obj, clk
mode = st.session_state.get("h_mode")

feat_df = None
with c2:
    sel = core.nearest_listing(f, obj["lat"], obj["lng"]) if obj else None
    if mode == "listing" and sel is None:   # clicked a non-listing marker (e.g. the last clicked point)
        mode = "point"
    if mode == "listing" and sel is not None:
        st.markdown(f"### İlan #{int(sel['id'])}")
        st.metric("İstenen birim fiyat", f"{sel['unit_tl_m2']:,.0f} TL/m²")
        st.metric("Tahmini birim değer", f"{sel['pred_tl_m2']:,.0f} TL/m²",
                  delta=f"{(sel['value_ratio'] - 1) * 100:+.1f}% istenen/tahmin", delta_color="inverse")
        st.markdown(f"**Değer sınıfı:** {sel['value_class']}")
        info = {k: sel.get(k) for k in ["imar_durumu", "m2", "fiyat_tl", "kaks", "gabari", "tapu_durumu", "kimden",
                                         "ilan_tarihi"] if k in sel.index}
        st.markdown("**İlan bilgileri**")
        st.dataframe(pd.DataFrame({"alan": list(info), "değer": [_fmt(v) for v in info.values()]}),
                     hide_index=True, use_container_width=True)
        feat_df, feat_title = feature_table(sel), f"İlan #{int(sel['id'])}: tüm öznitelikler"
    elif mode == "point" and clk:
        st.session_state["h_click"] = (clk["lat"], clk["lng"])
        st.markdown("### Seçilen konum")
        st.caption(f"{clk['lat']:.5f}, {clk['lng']:.5f}")
        parcel = core.parcel_inputs("hp", core.reference_parcel(core.training_dataset(), grid_imar))
        r = core.predict_point(clk["lat"], clk["lng"], parcel).iloc[0]
        st.metric("Tahmini birim değer", f"{r['pred_tl_m2']:,.0f} TL/m²")
        st.metric("Tahmini toplam değer", f"{r['pred_price_tl']:,.0f} TL")
        idx = r["pred_tl_m2"] / g["pred_tl_m2"].median() * 100
        st.metric("Fiyat endeksi (medyan = 100)", f"{idx:.0f}")
        feat_df, feat_title = feature_table(r), "Seçilen konumun öznitelikleri (yerel katmanlardan)"
    else:
        st.info("Tahmin için haritada bir yere tıklayın.")

if feat_df is not None:
    st.markdown(f"#### {feat_title} ({len(feat_df)})")
    st.dataframe(feat_df, hide_index=True, use_container_width=True, height=36 * (len(feat_df) + 1) + 3,
                 column_config={"açıklama": st.column_config.TextColumn(width="large")})
