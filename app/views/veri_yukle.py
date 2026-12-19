"""Yeni veri seti oluşturma, mevcut sete ilan ekleme (XLSX / CSV / GeoJSON), yeniden eğitim ve sürümleme."""
from datetime import datetime

import numpy as np
import pandas as pd
import streamlit as st

import core
from arsa import config as C
from arsa import datasets as D
from arsa.model import load_registry, set_active, train_all
from arsa.pipeline import PipelineError, build_dataset, import_listings
from arsa.schema import TEMPLATE_COLUMNS, encode_listing_features, public_view, read_any, validate_listings

ds = core.current_ds()
st.subheader("⬆️ Veri Yükle ve Modeli Güncelle")
st.caption(f"Seçili veri seti: **{ds.label}** (`data/datasets/{ds.name}`). Veri setini kenar çubuğundan değiştirebilirsiniz.")

tmpl = C.TEMPLATES / "ilan_sablonu.csv"
c1, c2 = st.columns([2, 1])
c1.markdown(
    "Şablona uygun **Excel (.xlsx)**, **CSV** (virgül veya noktalı virgül) ya da **GeoJSON (Point)** yükleyin. "
    "Excel'de 'İlanlar' adlı sayfa varsa o okunur. Zorunlu sütunlar: `imar_durumu, m2, fiyat_tl, latitude, longitude`. "
    f"İsteğe bağlı: `{', '.join(c for c in TEMPLATE_COLUMNS if c not in ('imar_durumu', 'm2', 'fiyat_tl', 'latitude', 'longitude'))}` "
    "ve Evet/Hayır sütunları (`elektrik, su, dogalgaz, denize_yakin, ...`). Öznitelik sütunları (örn. `ndvi`, `d_school`) "
    "dosyada varsa kullanılır, yoksa yerel katmanlardan hesaplanır. **Satıcı adı / telefon sütunu kabul edilmez.**"
)
if tmpl.exists():
    c2.download_button("Şablonu indir (CSV)", tmpl.read_bytes(), "ilan_sablonu.csv", "text/csv")

up = st.file_uploader("Dosya seç", type=["xlsx", "csv", "geojson", "json"])
target = st.radio("Bu dosya ne olsun?", ["Yeni veri seti oluştur", f"Seçili sete ({ds.label}) ilan olarak ekle"],
                  horizontal=True)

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
        st.success(f"{len(res.df)} satır geçerli.")
        prev_cols = [c for c in ["imar_durumu", "m2", "fiyat_tl", C.TARGET, "mahalle", "latitude", "longitude"] if c in res.df]
        st.dataframe(res.df[prev_cols].round(1), hide_index=True, use_container_width=True, height=250)
        st.map(res.df.rename(columns={"latitude": "lat", "longitude": "lon"})[["lat", "lon"]])

        if target.startswith("Yeni"):
            stem = up.name.rsplit(".", 1)[0]
            label = st.text_input("Veri seti adı", value=stem)
            name = D.slugify(label)
            exists = D.Dataset(name).dir.exists()
            st.caption(f"Klasör: `data/datasets/{name}`" + (" (bu ad zaten var, üzerine yazılacak)" if exists else ""))
            quick = st.toggle("Hızlı eğitim", value=False, help="Kapalı: tam hiperparametre ızgarası (1-2 dk)")
            if st.button("Veri setini oluştur ve modeli eğit", type="primary"):
                up.seek(0)
                try:
                    with st.spinner("Veri seti oluşturuluyor, öznitelikler hesaplanıyor..."):
                        new = import_listings(None, label, name, fileobj=up, filename=up.name, overwrite=exists)
                        df = build_dataset(new, core.store(), log=lambda s: None)
                    with st.spinner("RF / XGBoost / LightGBM eğitiliyor (mekânsal blok CV)..."):
                        r = train_all(df, new.models, quick=quick, note=f"Uygulamadan oluşturuldu: {up.name}",
                                      log=lambda s: None)
                except PipelineError as e:
                    st.error(str(e))
                    st.stop()
                st.session_state["_pending_dataset"] = new.name
                st.session_state.pop("_ready", None)
                st.success(f"'{label}' oluşturuldu ({len(df)} ilan, en iyi model {r.best_model}, "
                           f"R² {r.meta['cv']['r2']:.3f}). Kenar çubuğunda seçili.")
                st.rerun()
        else:
            df = core.store().add_location_features(res.df, keep_existing=True)
            df = encode_listing_features(df)
            start = int(core.training_dataset()["id"].max()) + 1
            df["id"] = np.arange(start, start + len(df))
            df["is_demo"] = int(ds.is_demo)
            df["pred_old_model"] = core.current_model().predict(df)
            st.caption("Mevcut modelin bu ilanlar için tahmini (TL/m²) yukarıdaki tabloya eklenecek sütun: pred_old_model")
            if st.button("Bu veriyi seçili sete ekle", type="primary"):
                ds.uploads.mkdir(parents=True, exist_ok=True)
                fname = f"upload_{datetime.now():%Y%m%d_%H%M%S}.csv"
                public_view(df).drop(columns=["pred_old_model"]).to_csv(ds.uploads / fname, index=False)
                st.success(f"Kaydedildi: data/datasets/{ds.name}/uploads/{fname}. Şimdi aşağıdan modeli yeniden eğitin.")
                st.rerun()

# ---------------------------------------------------------------- Uploaded data
up_df = core.uploaded_dataset()
st.markdown(f"### {ds.label}: sonradan eklenen ilanlar")
if len(up_df):
    st.dataframe(up_df.groupby("source").size().rename("satır").reset_index(), hide_index=True)
    if st.button("Eklenen ilanları sil"):
        for f in ds.uploads.glob("*.csv"):
            f.unlink()
        st.rerun()
else:
    st.caption("Eklenmiş ilan yok.")

# ---------------------------------------------------------------- Retrain
st.markdown(f"### {ds.label}: modeli yeniden eğit")
train_df = core.training_dataset()
quick = st.toggle("Hızlı eğitim (her model için tek parametre seti)", value=True, key="rt_quick")
note = st.text_input("Sürüm notu", value=f"Uygulamadan yeniden eğitim, {len(up_df)} eklenen satır")
if st.button(f"Yeniden eğit ({len(train_df)} satır)", type="primary"):
    before = core.active_version()
    log = st.empty()
    lines = []
    with st.spinner("RF / XGBoost / LightGBM mekânsal blok CV ile eğitiliyor..."):
        r = train_all(train_df, ds.models, quick=quick, note=note,
                      log=lambda s: (lines.append(s), log.code("\n".join(lines[-8:]))))
    st.session_state["last_retrain"] = (before, f"{ds.name}/{r.version}")
    st.rerun()

lr = st.session_state.get("last_retrain")
if lr and lr[0].split("/")[0] == ds.name:
    b, a = lr
    mb, ma = core.model(b), core.model(a)
    st.success(f"Yeni model sürümü **{ma.version}** ({ma.meta['created']}) aktif. Haritalar ve endeks bu sürümle güncellendi.")
    c1, c2, c3 = st.columns(3)
    c1.metric("R² (mekânsal CV)", f"{ma.meta['cv']['r2']:.3f}", f"{ma.meta['cv']['r2'] - mb.meta['cv']['r2']:+.3f} vs {mb.version}")
    c2.metric("RMSE TL/m²", f"{ma.meta['cv']['rmse']:,.0f}", f"{ma.meta['cv']['rmse'] - mb.meta['cv']['rmse']:+,.0f} vs {mb.version}",
              delta_color="inverse")
    c3.metric("Eğitim satırı", ma.meta["n_train"], ma.meta["n_train"] - mb.meta["n_train"])
    g_b, g_a = core.grid_pred(b, "Konut"), core.grid_pred(a, "Konut")
    st.markdown(f"Izgara medyanı (Konut): **{g_b['pred_tl_m2'].median():,.0f}** → **{g_a['pred_tl_m2'].median():,.0f}** TL/m²")
    st.page_link("app/views/harita.py", label="Güncellenmiş haritayı aç", icon="🗺️")

# ---------------------------------------------------------------- Versions
st.markdown(f"### {ds.label}: model sürümleri")
reg = load_registry(ds.models)
vers = [x["version"] for x in reg["versions"]][::-1]
tbl = pd.DataFrame([{"sürüm": x["version"], "tarih": x["created"], "model": x["best_model"], "n": x["n_train"],
                     "R²": round(x["cv"]["r2"], 3), "RMSE": round(x["cv"]["rmse"]), "not": x.get("note", "")}
                    for x in reg["versions"]][::-1])
st.dataframe(tbl, hide_index=True, use_container_width=True)
if vers:
    c1, c2 = st.columns([2, 1])
    pick = c1.selectbox("Aktif sürümü değiştir (geri alma)", vers, index=vers.index(reg["active"]) if reg["active"] in vers else 0)
    if c2.button("Aktif yap") and pick != reg["active"]:
        set_active(pick, ds.models)
        st.rerun()
