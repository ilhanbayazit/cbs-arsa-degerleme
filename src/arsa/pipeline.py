"""Dataset-level pipeline steps shared by the scripts and the app."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pandas as pd

from . import config as C
from .datasets import Dataset, slugify
from .features import FeatureStore
from .schema import encode_listing_features, public_view, read_any, validate_listings


class PipelineError(Exception):
    pass


def import_listings(file_path: Path | None, label: str, name: str | None = None, *, fileobj=None,
                    filename: str | None = None, demo: bool = False, overwrite: bool = False) -> Dataset:
    """Validate a CSV / XLSX / GeoJSON listing file and store it as a new dataset (private raw copy)."""
    filename = filename or Path(file_path).name
    ds = Dataset(name or slugify(label))
    if ds.dir.exists() and not overwrite:
        raise PipelineError(f"'{ds.name}' adlı veri seti zaten var. Başka bir ad seçin.")
    if fileobj is None:
        with open(file_path, "rb") as f:
            raw = read_any(f, filename)
    else:
        raw = read_any(fileobj, filename)
    res = validate_listings(raw)
    if not res.ok:
        raise PipelineError("\n".join(res.errors))
    ds.raw.mkdir(parents=True, exist_ok=True)
    if file_path is not None:
        shutil.copy2(file_path, ds.raw / filename)
    elif fileobj is not None and hasattr(fileobj, "getvalue"):
        (ds.raw / filename).write_bytes(fileobj.getvalue())
    res.df.to_csv(ds.listings_csv, index=False)
    ds.write_meta(label=label, demo=demo, source=filename, n_listings=int(len(res.df)), warnings=res.warnings)
    return ds


def write_geojson(df: pd.DataFrame, path: Path):
    feats = []
    for r in df.to_dict("records"):
        props = {k: (None if pd.isna(v) else v) for k, v in r.items() if k not in ("latitude", "longitude")}
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
                      "properties": props})
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, default=str),
                    encoding="utf-8")


def build_dataset(ds: Dataset, store: FeatureStore | None = None, log=print) -> pd.DataFrame:
    """Listings + all features -> processed/regression_dataset.csv (public) and raw/..._private.csv."""
    store = store or FeatureStore()
    if not ds.listings_csv.exists():
        raise PipelineError(f"{ds.listings_csv} bulunamadı.")
    res = validate_listings(pd.read_csv(ds.listings_csv, dtype=str))
    for w in res.warnings:
        log(f"UYARI: {w}")
    if not res.ok:
        raise PipelineError("\n".join(res.errors))
    full = store.add_location_features(res.df, keep_existing=False)
    full = encode_listing_features(full)
    full.insert(0, "id", range(1, len(full) + 1))
    full["is_demo"] = int(ds.is_demo)
    ds.processed.mkdir(parents=True, exist_ok=True)
    full.to_csv(ds.raw / "regression_dataset_private.csv", index=False)

    base = ["id", "latitude", "longitude", "x", "y", C.TARGET, "fiyat_tl", "m2", "imar_durumu", "tapu_durumu",
            "ilan_tarihi", "is_demo"]
    cols = base + C.FEATURES + C.OPTIONAL_LISTING_FEATURES
    cols = list(dict.fromkeys(c for c in cols if c in full.columns))
    pub = public_view(full)[cols]
    pub.to_csv(ds.regression_csv, index=False)
    pub.to_csv(ds.processed / "value_points.csv", index=False)
    write_geojson(pub, ds.processed / "value_points.geojson")
    try:
        import geopandas as gpd
        gdf = gpd.GeoDataFrame(pub, geometry=gpd.points_from_xy(pub.longitude, pub.latitude), crs=C.CRS_GEO)
        gdf.to_file(ds.processed / "value_points.gpkg", driver="GPKG")
        gdf.rename(columns=lambda c: c[:10]).to_file(ds.processed / "value_points.shp")
    except ImportError:
        log("geopandas yok: .gpkg/.shp atlandı (pip install -r requirements-dev.txt)")
    log(f"{ds.label}: {len(pub)} satır -> {ds.regression_csv}")
    return pub
