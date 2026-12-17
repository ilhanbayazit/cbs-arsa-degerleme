"""Alıcılar için makul fiyat kontrolü (±%15)."""
import folium
import streamlit as st
from streamlit_folium import st_folium

import core
from arsa import config as C

TOL = C.PROJECT["fair_price_tolerance"]
st.subheader("⚖️ Makul Fiyat Kontrolü")
st.caption(f"Bir ilan seçin veya kendi ilanınızı girin. İstenen fiyat tahmini değerden %{TOL * 100:.0f}'ten fazla "
           "düşükse **Ucuz**, fazla yüksekse **Pahalı**, arasındaysa **Makul** etiketlenir.")

v = core.active_version()
lst = core.listings_with_pred(v)
mode = st.radio("Giriş", ["Kendi ilanımı gireceğim", "Mevcut ilanı seç"], horizontal=True)

if mode == "Mevcut ilanı seç":
    opts = lst.sort_values("id")
    pick = st.selectbox("İlan", opts["id"], format_func=lambda i: (
        lambda r: f"#{i} · {r.imar_durumu} · {r.m2:,.0f} m² · {r.fiyat_tl:,.0f} TL")(opts.set_index("id").loc[i]))
    r = opts.set_index("id").loc[pick]
    lat, lon = r["latitude"], r["longitude"]
    parcel = {k: r[k] for k in ["imar_durumu", "m2", "kaks", "gabari", "tapu_durumu"]}
    asking = float(r["fiyat_tl"])
else:
    st.markdown("**1) Konum:** haritaya tıklayın veya koordinat girin.")
    m = core.base_map(11)
    pt = st.session_state.get("fk_pt", tuple(C.PROJECT["study_area"]["center"]))
    folium.Marker(pt, icon=folium.Icon(color="red")).add_to(m)
    out = st_folium(m, height=380, use_container_width=True, returned_objects=["last_clicked"], key="fk_map")
    if out and out.get("last_clicked"):
        new = (out["last_clicked"]["lat"], out["last_clicked"]["lng"])
        if new != pt:
            st.session_state["fk_pt"] = pt = new
            st.rerun()
    c1, c2 = st.columns(2)
    lat = c1.number_input("Enlem", value=float(pt[0]), format="%.6f")
    lon = c2.number_input("Boylam", value=float(pt[1]), format="%.6f")
    st.markdown("**2) İlan bilgileri**")
    p = core.parcel_inputs("fk", show_price=True)
    asking = p.pop("fiyat_tl")
    parcel = p

w, s, e, n = C.PROJECT["study_area"]["bbox"]
if not (s <= lat <= n and w <= lon <= e):
    st.error("Konum çalışma alanının dışında. Tahmin yalnızca Silivri sınırları içinde geçerlidir.")
    st.stop()
if asking <= 0:
    st.info("Karşılaştırma için istenen fiyatı girin.")
    st.stop()

r = core.predict_point(lat, lon, parcel).iloc[0]
pred_total = r["pred_tl_m2"] * parcel["m2"]
ratio = asking / pred_total
label = "Ucuz" if ratio < 1 - TOL else "Pahalı" if ratio > 1 + TOL else "Makul"
color = core.VALUE_COLORS[label]

c1, c2, c3 = st.columns(3)
c1.metric("İstenen fiyat", f"{asking:,.0f} TL", f"{asking / parcel['m2']:,.0f} TL/m²", delta_color="off")
c2.metric("Tahmini değer", f"{pred_total:,.0f} TL", f"{r['pred_tl_m2']:,.0f} TL/m²", delta_color="off")
c3.metric("Fark", f"{(ratio - 1) * 100:+.1f}%")
st.markdown(f"<div style='padding:.8rem;border-radius:8px;background:{color};color:white;font-size:1.3rem;"
            f"text-align:center'><b>{label}</b> · makul aralık: {pred_total * (1 - TOL):,.0f} – "
            f"{pred_total * (1 + TOL):,.0f} TL</div>", unsafe_allow_html=True)
st.caption(f"Model: {v} ({core.current_model().meta['best_model']}), mekânsal CV RMSE ≈ "
           f"{core.current_model().meta['cv']['rmse']:,.0f} TL/m². Belirsizlik bu hata düzeyindedir.")
