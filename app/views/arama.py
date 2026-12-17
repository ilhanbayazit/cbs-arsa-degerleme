"""İlanları bütçe, alan ve imar durumuna göre ara; en uygun değerlileri haritada göster."""
import streamlit as st
from streamlit_folium import st_folium

import core

st.subheader("🔎 İlan Arama")
v = core.active_version()
lst = core.listings_with_pred(v)

c1, c2, c3 = st.columns(3)
bmin, bmax = c1.slider("Bütçe (milyon TL)", 0.0, float(round(lst["fiyat_tl"].max() / 1e6 + 1)),
                       (0.0, float(round(lst["fiyat_tl"].quantile(0.6) / 1e6, 1))), step=0.1)
amin, amax = c2.slider("Alan (m²)", 0, int(lst["m2"].max()) + 1, (0, int(lst["m2"].quantile(0.9))), step=50)
imar = c3.multiselect("İmar durumu", sorted(lst["imar_durumu"].unique()))
top = st.slider("Haritada gösterilecek en uygun değerli ilan sayısı", 5, 50, 10)

f = lst[lst["fiyat_tl"].between(bmin * 1e6, bmax * 1e6) & lst["m2"].between(amin, amax)]
if imar:
    f = f[f["imar_durumu"].isin(imar)]
f = f.sort_values("value_ratio")
best = f.head(top)

st.markdown(f"**{len(f)}** ilan kriterlere uyuyor. En uygun değerli (istenen / tahmin oranı en düşük) **{len(best)}** ilan:")
c1, c2 = st.columns([3, 2])
with c1:
    m = core.base_map()
    core.add_listing_markers(m, f, radius=4)
    for rank, r in enumerate(best.itertuples(), 1):
        import folium
        folium.Marker([r.latitude, r.longitude], tooltip=f"{rank}. #{r.id} · oran {r.value_ratio:.2f}",
                      icon=folium.DivIcon(html=f"<div style='background:#111;color:#fff;border-radius:50%;width:20px;"
                                               f"height:20px;text-align:center;font-size:11px;line-height:20px'>{rank}</div>")).add_to(m)
    st_folium(m, height=520, use_container_width=True, returned_objects=[], key="ar_map")
with c2:
    show = best[["id", "imar_durumu", "m2", "fiyat_tl", "unit_tl_m2", "pred_tl_m2", "value_ratio", "value_class"]].copy()
    show.columns = ["#", "İmar", "m²", "Fiyat TL", "İstenen TL/m²", "Tahmin TL/m²", "Oran", "Sınıf"]
    st.dataframe(show.round({"İstenen TL/m²": 0, "Tahmin TL/m²": 0, "Oran": 2}), hide_index=True, use_container_width=True)
    st.download_button("Sonuçları CSV indir", f.to_csv(index=False).encode("utf-8-sig"), "arama_sonuclari.csv", "text/csv")
