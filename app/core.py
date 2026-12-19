"""Shared helpers for the Streamlit app: header, cached loaders, map rendering."""
from __future__ import annotations

import base64
import io
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import folium
import matplotlib
import numpy as np
import pandas as pd
import streamlit as st
from scipy.spatial import cKDTree

from arsa import config as C
from arsa import datasets as D
from arsa.features import FeatureStore, is_demo
from arsa.model import LoadedModel, load_registry
from arsa.predict import predict_grid, predict_listings, reference_parcel

P = C.PROJECT
VALUE_COLORS = {"Ucuz": "#1a9641", "Makul": "#f4c542", "Pahalı": "#d7191c"}


# ---------------------------------------------------------------------------
# Dataset selection. A model "key" is "<dataset>/<version>", so every cache is per dataset.
# ---------------------------------------------------------------------------
def current_ds() -> D.Dataset:
    if "_pending_dataset" in st.session_state:          # set by a page before rerun; applied before the widget exists
        st.session_state["dataset"] = st.session_state.pop("_pending_dataset")
    name = st.session_state.get("dataset")
    names = [d.name for d in D.list_datasets()]
    if name not in names:
        name = D.default_dataset().name
        st.session_state["dataset"] = name
    return D.Dataset(name)


def split_key(key: str):
    ds, ver = key.split("/", 1)
    return D.Dataset(ds), ver


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
def header():
    """Title, members, advisor and disclaimer: shown on EVERY page (brief requirement)."""
    st.markdown(
        f"""
<div style="border-bottom:1px solid #ddd;padding-bottom:.4rem;margin-bottom:.6rem">
  <div style="font-size:1.35rem;font-weight:700;line-height:1.3">{P['title']}</div>
  <div style="font-size:.9rem;color:#555">{P['course']} · Çalışma alanı: {P['study_area']['name']}</div>
  <div style="font-size:.9rem"><b>Grup üyeleri:</b> {C.members_text()} &nbsp;·&nbsp; <b>Danışman:</b> {P['advisor']}</div>
</div>""",
        unsafe_allow_html=True,
    )
    ds = current_ds()
    if ds.is_demo:
        st.warning("DEMO MODU: Seçili veri seti **sentetik**tir (gerçek ilan değil). "
                   "Kenar çubuğundan gerçek bir veri seti seçebilirsiniz.")
    elif is_demo():
        st.info(f"Veri seti: **{ds.label}** (gerçek ilanlar). Uzaktan algılama ve OSM öznitelik katmanları ise "
                "henüz **sentetik demo** katmanlarıdır; GEE/OSM katmanları `data/layers/` içine konunca tahminler güncellenir.")


def footer():
    st.divider()
    st.caption(
        "⚠️ **Yasal not:** Bu sistemin sonuçları yalnızca yol göstericidir; lisanslı bir değerleme uzmanının "
        "resmî ekspertiz raporu yerine geçmez. Tahminler ilan (istenen) fiyatlarından öğrenilmiştir."
    )


def sidebar_common():
    D.migrate_legacy()
    with st.sidebar:
        st.markdown(f"**{P['short_title']}**")
        all_ds = D.list_datasets()
        if all_ds:
            cur = current_ds()
            names = [d.name for d in all_ds]
            labels = {d.name: d.label + (f" · {d.meta.get('n_listings')} ilan" if d.meta.get("n_listings") else "")
                      for d in all_ds}
            st.selectbox("Veri seti", names, format_func=labels.get, key="dataset",
                         help="Her veri setinin kendi modeli ve haritası vardır. Yeni set: 'Veri Yükle' sayfası.")
        st.toggle("Çevrimiçi altlık harita (isteğe bağlı)", value=True, key="basemap",
                  help="Kapalıyken sistem tamamen çevrimdışı katmanlarla çalışır.")
        reg = load_registry(current_ds().models)
        if reg.get("active"):
            st.caption(f"Aktif model: **{reg['active']}**")


# ---------------------------------------------------------------------------
# Bootstrapping: build demo data / dataset / model if missing (first run on a new host)
# ---------------------------------------------------------------------------
def _run(script: str, *args):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args], capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0:
        st.error(f"{script} başarısız:\n```\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}\n```")
        st.stop()


def ensure_ready():
    ds = current_ds()
    if st.session_state.get("_ready") == ds.name:
        return
    no_layers = not (C.LAYERS / "grid_features.parquet").exists() and not (C.DEMO / "layers" / "grid_features.parquet").exists()
    if no_layers or (ds.is_demo and not ds.listings_csv.exists()):
        with st.spinner("İlk çalıştırma: demo katmanları ve demo ilanları üretiliyor..."):
            _run("00_make_demo_data.py")
    if not ds.ready():
        with st.spinner(f"{ds.label}: veri seti birleştiriliyor..."):
            _run("02_merge_dataset.py", "--dataset", ds.name)
    if not load_registry(ds.models).get("active"):
        with st.spinner(f"{ds.label}: model eğitiliyor (RF / XGBoost / LightGBM, mekânsal blok CV)... 1-2 dk sürebilir"):
            _run("04_train_models.py", "--dataset", ds.name)
    st.session_state["_ready"] = ds.name


# ---------------------------------------------------------------------------
# Cached data
# ---------------------------------------------------------------------------
def active_version() -> str:
    """Model key '<dataset>/<version>' of the selected dataset."""
    ds = current_ds()
    return f"{ds.name}/{load_registry(ds.models).get('active')}"


@st.cache_resource
def store() -> FeatureStore:
    return FeatureStore()


@st.cache_resource
def model(key: str) -> LoadedModel:
    ds, ver = split_key(key)
    return LoadedModel(ds.models, ver)


def current_model() -> LoadedModel:
    return model(active_version())


@st.cache_data
def _base_dataset(name: str, mtime: float) -> pd.DataFrame:
    return pd.read_csv(D.Dataset(name).regression_csv)


def base_dataset(ds: D.Dataset | None = None) -> pd.DataFrame:
    ds = ds or current_ds()
    return _base_dataset(ds.name, ds.regression_csv.stat().st_mtime)


def uploaded_dataset(ds: D.Dataset | None = None) -> pd.DataFrame:
    ds = ds or current_ds()
    files = sorted(ds.uploads.glob("*.csv"))
    return pd.concat([pd.read_csv(f).assign(source=f.stem) for f in files], ignore_index=True) if files else pd.DataFrame()


def training_dataset(ds: D.Dataset | None = None) -> pd.DataFrame:
    ds = ds or current_ds()
    up = uploaded_dataset(ds)
    base = base_dataset(ds).assign(source="ana veri seti")
    return pd.concat([base, up], ignore_index=True) if len(up) else base


def upload_signature(ds: D.Dataset | None = None) -> tuple:
    ds = ds or current_ds()
    return tuple(sorted(f.name for f in ds.uploads.glob("*.csv")))


def listings_with_pred(key: str) -> pd.DataFrame:
    ds, _ = split_key(key)
    return _listings_with_pred(key, upload_signature(ds))


@st.cache_data
def _listings_with_pred(key: str, sig: tuple) -> pd.DataFrame:
    ds, _ = split_key(key)
    return predict_listings(model(key), store(), training_dataset(ds))


def grid_pred(key: str, imar: str) -> pd.DataFrame:
    ds, _ = split_key(key)
    return _grid_pred(key, imar, upload_signature(ds))


@st.cache_data
def _grid_pred(key: str, imar: str, sig: tuple) -> pd.DataFrame:
    ds, _ = split_key(key)
    parcel = reference_parcel(training_dataset(ds), imar)
    g = predict_grid(model(key), store(), parcel)
    return g[["lat", "lon", "x", "y", "pred_tl_m2", "index"]]


# ---------------------------------------------------------------------------
# Map helpers
# ---------------------------------------------------------------------------
def base_map(zoom: int = 11) -> folium.Map:
    lat, lon = P["study_area"]["center"]
    tiles = "OpenStreetMap" if st.session_state.get("basemap", True) else None
    m = folium.Map(location=[lat + 0.05, lon - 0.05], zoom_start=zoom, tiles=tiles, control_scale=True)
    if tiles is None:
        m.get_root().header.add_child(folium.Element("<style>.leaflet-container{background:#eef2f5}</style>"))
    return m


def grid_image(g: pd.DataFrame, col: str, vmin: float, vmax: float, cmap: str = "RdYlGn_r", px: int = 700):
    """Resample projected grid to a regular lat/lon image (nearest cell) -> PNG data URI + bounds."""
    s, n = g["lat"].min(), g["lat"].max()
    w, e = g["lon"].min(), g["lon"].max()
    h = int(px * (n - s) / ((e - w) * np.cos(np.radians((s + n) / 2))))
    lons = np.linspace(w, e, px)
    lats = np.linspace(n, s, h)
    LO, LA = np.meshgrid(lons, lats)
    from arsa.features import to_xy
    qx, qy = to_xy(LA.ravel(), LO.ravel())
    tree = cKDTree(g[["x", "y"]].to_numpy())
    d, idx = tree.query(np.c_[qx, qy])
    res = store().res
    vals = g[col].to_numpy()[idx]
    vals = np.where(d <= res * 0.75, vals, np.nan).reshape(h, px)
    norm = matplotlib.colors.Normalize(vmin=vmin, vmax=vmax)
    rgba = matplotlib.colormaps[cmap](norm(vals))
    rgba[..., 3] = np.where(np.isnan(vals), 0, 0.75)
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray((rgba * 255).astype("uint8")).save(buf, format="PNG")
    uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    return uri, [[s, w], [n, e]]


def add_grid_layer(m, g, col, vmin, vmax, name, cmap="RdYlGn_r"):
    uri, bounds = grid_image(g, col, vmin, vmax, cmap)
    folium.raster_layers.ImageOverlay(uri, bounds=bounds, name=name, interactive=False).add_to(m)


def legend_html(title: str, vmin: float, vmax: float, cmap: str = "RdYlGn_r", fmt="{:,.0f}", n: int = 6) -> str:
    cm = matplotlib.colormaps[cmap]
    stops = np.linspace(0, 1, n)
    grad = ",".join(matplotlib.colors.to_hex(cm(s)) for s in stops)
    labels = "".join(f"<span>{fmt.format(vmin + s * (vmax - vmin))}</span>" for s in stops)
    return (f"<div style='font-size:.85rem'><b>{title}</b>"
            f"<div style='height:14px;background:linear-gradient(to right,{grad});border:1px solid #999'></div>"
            f"<div style='display:flex;justify-content:space-between'>{labels}</div></div>")


def add_listing_markers(m, df: pd.DataFrame, color_by: str = "value_class", tooltip_extra=None, radius=5):
    fg = folium.FeatureGroup(name="İlanlar")
    for r in df.itertuples():
        color = VALUE_COLORS.get(getattr(r, "value_class", None), "#3366cc") if color_by == "value_class" else "#3366cc"
        tip = (f"#{r.id} · {r.imar_durumu} · {r.m2:,.0f} m²<br>İstenen: {r.unit_tl_m2:,.0f} TL/m²"
               f"<br>Tahmin: {r.pred_tl_m2:,.0f} TL/m² ({getattr(r, 'value_class', '')})")
        if tooltip_extra:
            tip += tooltip_extra(r)
        folium.CircleMarker([r.latitude, r.longitude], radius=radius, color="#222", weight=0.6, fill=True,
                            fill_color=color, fill_opacity=0.9, tooltip=tip).add_to(fg)
    fg.add_to(m)


def nearest_listing(df: pd.DataFrame, lat: float, lon: float, max_deg: float = 0.002):
    d = np.hypot(df["latitude"] - lat, df["longitude"] - lon)
    i = int(np.argmin(d))
    return df.iloc[i] if d.iloc[i] < max_deg else None


def parcel_inputs(prefix: str, defaults: dict | None = None, show_price: bool = False):
    """Common widgets for parcel attributes. Returns dict."""
    d = defaults or {}
    c1, c2, c3 = st.columns(3)
    imar = c1.selectbox("İmar durumu", C.IMAR_CLASSES, index=C.IMAR_CLASSES.index(d.get("imar_durumu", "Konut"))
                        if d.get("imar_durumu", "Konut") in C.IMAR_CLASSES else 3, key=f"{prefix}_imar")
    m2 = c2.number_input("Alan (m²)", 10.0, 1_000_000.0, float(d.get("m2", 500.0)), step=50.0, key=f"{prefix}_m2")
    kaks = c3.number_input("KAKS / Emsal", 0.0, 5.0, float(d.get("kaks", 0.3) or 0.0), step=0.05, key=f"{prefix}_kaks")
    c4, c5, c6 = st.columns(3)
    gabari = c4.number_input("Gabari (m, 0 = yok)", 0.0, 99.0, float(d.get("gabari", 6.5) or 0.0), step=0.5, key=f"{prefix}_gab")
    tapu = c5.selectbox("Tapu durumu", C.TAPU_CLASSES, key=f"{prefix}_tapu")
    out = {"imar_durumu": imar, "m2": m2, "kaks": kaks, "gabari": gabari, "tapu_durumu": tapu}
    if show_price:
        out["fiyat_tl"] = c6.number_input("İstenen fiyat (TL)", 0.0, 1e11, float(d.get("fiyat_tl", 0.0)), step=50_000.0,
                                          key=f"{prefix}_fiyat")
    return out


def predict_point(lat: float, lon: float, parcel: dict, extra=None) -> pd.DataFrame:
    df = pd.DataFrame([{**parcel, "latitude": lat, "longitude": lon}])
    return predict_listings(current_model(), store(), df, extra=extra)


def page_setup():
    header()
    sidebar_common()
    ensure_ready()
