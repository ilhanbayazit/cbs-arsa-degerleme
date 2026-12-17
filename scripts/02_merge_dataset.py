"""[Üye 2] Merge listings with all features into the spatial regression dataset.

Input : data/raw/ilanlar.csv  (private, template format; falls back to demo data)
Output: data/processed/regression_dataset.csv   (public: no ilan_no / URL)
        data/processed/value_points.csv / .geojson (+ .gpkg / .shp if geopandas installed)
        data/raw/regression_dataset_private.csv  (with ilan_no + URL, for the private report annex)

Usage:  python scripts/02_merge_dataset.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import json

import pandas as pd

from arsa import config as C
from arsa.features import FeatureStore, is_demo
from arsa.schema import encode_listing_features, public_view, validate_listings


def load_listings() -> pd.DataFrame:
    real = C.RAW / "ilanlar.csv"
    src = real if real.exists() else C.DEMO / "ilanlar_demo.csv"
    print(f"İlan kaynağı: {src}")
    df = pd.read_csv(src, dtype=str)
    res = validate_listings(df)
    for w in res.warnings:
        print("UYARI:", w)
    if not res.ok:
        raise SystemExit("HATA:\n- " + "\n- ".join(res.errors))
    out = res.df
    out["is_demo"] = int(src != real)
    return out


def build(df: pd.DataFrame, store: FeatureStore) -> pd.DataFrame:
    df = store.add_location_features(df, keep_existing=True)
    df = encode_listing_features(df)
    df.insert(0, "id", range(1, len(df) + 1))
    return df


def write_geojson(df: pd.DataFrame, path: Path):
    feats = []
    for r in df.to_dict("records"):
        props = {k: (None if pd.isna(v) else v) for k, v in r.items() if k not in ("latitude", "longitude")}
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
                      "properties": props})
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, default=str), encoding="utf-8")


def main():
    store = FeatureStore()
    print(f"Katmanlar: {store.dir} {'(DEMO)' if is_demo() else ''}")
    full = build(load_listings(), store)
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    C.RAW.mkdir(parents=True, exist_ok=True)
    full.to_csv(C.RAW / "regression_dataset_private.csv", index=False)

    cols = ["id", "latitude", "longitude", "x", "y", C.TARGET, "fiyat_tl", "m2", "imar_durumu", "tapu_durumu",
            "kimden", "ilan_tarihi", "is_demo"] + [f for f in C.FEATURES if f not in ("log_m2",)] + ["log_m2"]
    cols = list(dict.fromkeys(c for c in cols if c in full.columns))
    pub = public_view(full)[cols]
    pub.to_csv(C.PROCESSED / "regression_dataset.csv", index=False)
    pub.to_csv(C.PROCESSED / "value_points.csv", index=False)
    write_geojson(pub, C.PROCESSED / "value_points.geojson")
    try:
        import geopandas as gpd
        gdf = gpd.GeoDataFrame(pub, geometry=gpd.points_from_xy(pub.longitude, pub.latitude), crs=C.CRS_GEO)
        gdf.to_file(C.PROCESSED / "value_points.gpkg", driver="GPKG")
        gdf.rename(columns=lambda c: c[:10]).to_file(C.PROCESSED / "value_points.shp")
    except ImportError:
        print("geopandas yok: .gpkg/.shp atlandı (pip install -r requirements-dev.txt)")
    print(f"{len(pub)} satır, {len([f for f in C.FEATURES if f in pub])} öznitelik -> {C.PROCESSED / 'regression_dataset.csv'}")


if __name__ == "__main__":
    main()
