"""Local feature computation for any location (no external API at runtime).

Two stored layers make every feature computable offline:

* ``grid_features.parquet``: regular grid (cell centres in projected x/y) with the
  remote-sensing features exported from GEE (Member 1). Values are already
  neighbourhood means, so the nearest cell gives "mean around the point".
* ``osm_layers.csv``: OSM features as points (``layer, lat, lon``); lines such as
  roads and the coastline are densified to points every ~25 m (Member 2).
  Distance to the nearest point of each layer gives the accessibility features.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

from . import config as C

_TO_XY = Transformer.from_crs(C.CRS_GEO, C.CRS_PROJ, always_xy=True)
_TO_LL = Transformer.from_crs(C.CRS_PROJ, C.CRS_GEO, always_xy=True)


def to_xy(lat, lon):
    x, y = _TO_XY.transform(np.asarray(lon, float), np.asarray(lat, float))
    return np.asarray(x), np.asarray(y)


def to_latlon(x, y):
    lon, lat = _TO_LL.transform(np.asarray(x, float), np.asarray(y, float))
    return np.asarray(lat), np.asarray(lon)


def active_layers_dir() -> Path:
    """Real layers if the team has produced them, otherwise the synthetic demo layers."""
    if (C.LAYERS / "grid_features.parquet").exists() and (C.LAYERS / "osm_layers.csv").exists():
        return C.LAYERS
    return C.DEMO / "layers"


def is_demo() -> bool:
    return active_layers_dir() != C.LAYERS


class FeatureStore:
    def __init__(self, layers_dir: Path | None = None):
        self.dir = Path(layers_dir or active_layers_dir())
        grid_file = self.dir / "grid_features.parquet"
        osm_file = self.dir / "osm_layers.csv"
        if not grid_file.exists() or not osm_file.exists():
            raise FileNotFoundError(
                f"Öznitelik katmanları bulunamadı: {self.dir}. "
                "Önce `python scripts/00_make_demo_data.py` (demo) veya GEE/OSM betiklerini çalıştırın."
            )
        self.grid = pd.read_parquet(grid_file)
        self.grid_tree = cKDTree(self.grid[["x", "y"]].to_numpy())
        osm = pd.read_csv(osm_file)
        ox, oy = to_xy(osm["lat"].to_numpy(), osm["lon"].to_numpy())
        osm["x"], osm["y"] = ox, oy
        self.osm = osm
        self.trees = {
            layer: cKDTree(g[["x", "y"]].to_numpy()) for layer, g in osm.groupby("layer")
        }
        self.res = float(np.median(np.diff(np.unique(self.grid["x"].to_numpy())))) if len(self.grid) > 1 else 30.0

    # -- remote sensing --------------------------------------------------------
    def rs_at(self, x, y) -> pd.DataFrame:
        _, idx = self.grid_tree.query(np.c_[x, y])
        cols = [c for c in C.RS_FEATURES if c in self.grid.columns]
        return self.grid.iloc[idx][cols].reset_index(drop=True)

    # -- accessibility -----------------------------------------------------------
    def distances(self, x, y, extra: dict[str, np.ndarray] | None = None) -> pd.DataFrame:
        """Distance (m) to each OSM layer. ``extra`` adds scenario points per layer (array of x,y)."""
        pts = np.c_[x, y]
        out = {}
        for feat, layer in C.OSM_LAYERS.items():
            d = np.full(len(pts), np.nan)
            if layer in self.trees:
                d, _ = self.trees[layer].query(pts)
            if extra and layer in extra and len(extra[layer]):
                d2, _ = cKDTree(np.asarray(extra[layer])).query(pts)
                d = np.fmin(d, d2)
            out[feat] = d
        return pd.DataFrame(out)

    def location_features(self, lat, lon, extra=None) -> pd.DataFrame:
        x, y = to_xy(lat, lon)
        x, y = np.atleast_1d(x), np.atleast_1d(y)
        return pd.concat([self.rs_at(x, y), self.distances(x, y, extra)], axis=1).assign(x=x, y=y)

    def add_location_features(self, df: pd.DataFrame, extra=None, keep_existing: bool = True) -> pd.DataFrame:
        """Attach RS + OSM features to a frame with latitude/longitude.

        If ``keep_existing`` and the frame already has a feature column (e.g. uploaded
        attribute data), its non-null values are kept and only gaps are filled.
        """
        feats = self.location_features(df["latitude"].to_numpy(), df["longitude"].to_numpy(), extra)
        out = df.reset_index(drop=True).copy()
        for c in feats.columns:
            if keep_existing and c in out.columns and c not in ("x", "y"):
                out[c] = pd.to_numeric(out[c], errors="coerce").fillna(feats[c])
            else:
                out[c] = feats[c].to_numpy()
        return out

    # -- full grid -------------------------------------------------------------
    def grid_frame(self, extra=None) -> pd.DataFrame:
        g = self.grid.copy()
        d = self.distances(g["x"].to_numpy(), g["y"].to_numpy(), extra)
        for c in d.columns:
            g[c] = d[c].to_numpy()
        return g


@lru_cache(maxsize=2)
def get_store(layers_dir: str | None = None) -> FeatureStore:
    return FeatureStore(Path(layers_dir) if layers_dir else None)
