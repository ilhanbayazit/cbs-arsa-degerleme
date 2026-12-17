"""Yeni ilan / öznitelik verisi yükleme (CSV, GeoJSON), doğrulama, yeniden eğitim ve sürümleme."""
from datetime import datetime

import numpy as np
import pandas as pd
import streamlit as st

import core
from arsa import config as C
from arsa.model import LoadedModel, load_registry, set_active, train_all
from arsa.schema import TEMPLATE_COLUMNS, encode_listing_features, public_view, read_any, validate_listings

st.subheader("⬆️ Veri Yükle ve Modeli Güncelle")

# ---------------------------------------------------------------- 1) Upload
st.markdown("### 1) Yeni ilan verisi yükle")
tmpl = (C.TEMPLATES / "ilan_sablonu.csv")
c1, c2 = st.columns([2, 1])
c1.markdown(
    "Şablona uygun **CSV** (virgül veya noktalı virgül) ya da **GeoJSON (Point)** yükleyin. "
    f"Zorunlu sütunlar: `imar_durumu, m2, fiyat_tl, latitude, longitude`. İsteğe bağlı: `{', '.join(c for c in TEMPLATE_COLUMNS if c not in ('imar_durumu', 'm2', 'fiyat_tl', 'latitude', 'longitude'))}`. "
    "Öznitelik sütunları (örn. `ndvi`, `d_school`) dosyada varsa kullanılır, yoksa yerel katmanlardan hesaplanır. "
    "**Satıcı adı / telefon sütunu kabul edilmez.**"
)
if tmpl.exists():
    c2.download_button("Şablonu indir (CSV)", tmpl.read_bytes(), "ilan_sablonu.csv", "text/csv")

up = st.file_uploader("Dosya seç", type=["csv", "geojson", "json"])
if up is not None:
    try:
        raw = read_any(up, up.name)
    except Exception as e:
        st.error(f"Dosya okunamadı: {e}")
        st.stop()
    res = validate_listings(raw)
    for e in res.errors:
        st.error(e)
    for w in res.warnings:
        st.warning(w)
    if res.ok:
        df = core.store().add_location_features(res.df, keep_existing=True)
        df = encode_listing_features(df)
        start = int(core.training_dataset()["id"].max()) + 1
        df["id"] = np.arange(start, start + len(df))
        df["is_demo"] = 0
        old = core.current_model()
        df["pred_old_model"] = old.predict(df)
        st.success(f"{len(df)} satır geçerli. Öznitelikler yerel katmanlardan hesaplandı.")
        st.dataframe(df[["id", "imar_durumu", "m2", "fiyat_tl", C.TARGET, "pred_old_model", "latitude", "longitude"]]
                     .round(1), hide_index=True, use_container_width=True)
        st.map(df.rename(columns={"latitude": "lat", "longitude": "lon"})[["lat", "lon"]])
        if st.button("Bu veriyi eğitim setine ekle", type="primary"):
            C.UPLOADS.mkdir(parents=True, exist_ok=True)
            name = f"upload_{datetime.now():%Y%m%d_%H%M%S}.csv"
            public_view(df).drop(columns=["pred_old_model"]).to_csv(C.UPLOADS / name, index=False)
            st.success(f"Kaydedildi: data/uploads/{name}. Şimdi aşağıdan modeli yeniden eğitin.")
            st.rerun()

# ---------------------------------------------------------------- 2) Uploaded data
up_df = core.uploaded_dataset()
st.markdown("### 2) Yüklenmiş veriler")
if len(up_df):
    st.dataframe(up_df.groupby("source").size().rename("satır").reset_index(), hide_index=True)
    if st.button("Yüklenen tüm verileri sil"):
        for f in C.UPLOADS.glob("*.csv"):
            f.unlink()
        st.rerun()
else:
    st.caption("Henüz yüklenmiş veri yok.")

# ---------------------------------------------------------------- 3) Retrain
st.markdown("### 3) Modeli yeniden eğit")
ds = core.training_dataset()
quick = st.toggle("Hızlı eğitim (her model için tek parametre seti)", value=True)
note = st.text_input("Sürüm notu", value=f"Uygulamadan yeniden eğitim, {len(up_df)} yüklenen satır")
if st.button(f"Yeniden eğit ({len(ds)} satır)", type="primary"):
    before = core.current_model()
    log = st.empty()
    lines = []
    with st.spinner("RF / XGBoost / LightGBM mekânsal blok CV ile eğitiliyor..."):
        res = train_all(ds, quick=quick, note=note, log=lambda s: (lines.append(s), log.code("\n".join(lines[-8:]))))
    after = LoadedModel(res.version)
    st.session_state["last_retrain"] = (before.version, after.version)
    st.rerun()

if "last_retrain" in st.session_state:
    b, a = st.session_state["last_retrain"]
    mb, ma = core.model(b), core.model(a)
    st.success(f"Yeni model sürümü **{a}** ({ma.meta['created']}) aktif. Haritalar ve endeks bu sürümle güncellendi.")
    c1, c2, c3 = st.columns(3)
    c1.metric("R² (mekânsal CV)", f"{ma.meta['cv']['r2']:.3f}", f"{ma.meta['cv']['r2'] - mb.meta['cv']['r2']:+.3f} vs {b}")
    c2.metric("RMSE TL/m²", f"{ma.meta['cv']['rmse']:,.0f}", f"{ma.meta['cv']['rmse'] - mb.meta['cv']['rmse']:+,.0f} vs {b}",
              delta_color="inverse")
    c3.metric("Eğitim satırı", ma.meta["n_train"], ma.meta["n_train"] - mb.meta["n_train"])
    g_b, g_a = core.grid_pred(b, "Konut"), core.grid_pred(a, "Konut")
    st.markdown(f"Izgara medyanı (Konut): **{g_b['pred_tl_m2'].median():,.0f}** → **{g_a['pred_tl_m2'].median():,.0f}** TL/m²")
    st.page_link("app/views/harita.py", label="Güncellenmiş haritayı aç", icon="🗺️")

# ---------------------------------------------------------------- 4) Versions
st.markdown("### 4) Model sürümleri")
reg = load_registry()
vers = [x["version"] for x in reg["versions"]][::-1]
tbl = pd.DataFrame([{"sürüm": x["version"], "tarih": x["created"], "model": x["best_model"], "n": x["n_train"],
                     "R²": round(x["cv"]["r2"], 3), "RMSE": round(x["cv"]["rmse"]), "not": x.get("note", "")}
                    for x in reg["versions"]][::-1])
st.dataframe(tbl, hide_index=True, use_container_width=True)
c1, c2 = st.columns([2, 1])
pick = c1.selectbox("Aktif sürümü değiştir (geri alma)", vers, index=vers.index(reg["active"]) if reg["active"] in vers else 0)
if c2.button("Aktif yap") and pick != reg["active"]:
    set_active(pick)
    st.rerun()
