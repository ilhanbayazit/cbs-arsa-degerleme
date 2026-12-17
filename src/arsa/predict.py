"""Grid prediction, price index and fair-price labels."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from .features import FeatureStore
from .model import LoadedModel
from .schema import encode_listing_features


def reference_parcel(dataset: pd.DataFrame | None = None, imar: str | None = None) -> dict:
    """Typical parcel attributes used when predicting on the grid."""
    if dataset is not None and len(dataset):
        imar = imar or dataset["imar_durumu"].mode().iat[0]
        sub = dataset[dataset["imar_durumu"] == imar]
        sub = sub if len(sub) >= 5 else dataset
        return {
            "imar_durumu": imar,
            "m2": float(sub["m2"].median()),
            "kaks": float(sub["kaks"].fillna(0).median()),
            "gabari": float(sub["gabari"].fillna(0).median()),
            "tapu_durumu": "Müstakil Parsel",
        }
    return {"imar_durumu": imar or "Konut", "m2": 500.0, "kaks": 0.3, "gabari": 6.5, "tapu_durumu": "Müstakil Parsel"}


def predict_grid(model: LoadedModel, store: FeatureStore, parcel: dict, extra=None,
                 overrides: dict | None = None) -> pd.DataFrame:
    g = store.grid_frame(extra)
    for k, v in parcel.items():
        g[k] = v
    for k, v in (overrides or {}).items():
        g[k] = v
    g = encode_listing_features(g)
    g["pred_tl_m2"] = model.predict(g)
    g["index"] = price_index(g["pred_tl_m2"])
    return g


def price_index(pred: pd.Series | np.ndarray, median: float | None = None) -> np.ndarray:
    pred = np.asarray(pred, float)
    m = median if median is not None else np.nanmedian(pred)
    return pred / m * 100.0


def fair_price_label(asking_tl_m2, predicted_tl_m2, tol: float | None = None):
    tol = C.PROJECT["fair_price_tolerance"] if tol is None else tol
    ratio = np.asarray(asking_tl_m2, float) / np.asarray(predicted_tl_m2, float)
    label = np.where(ratio < 1 - tol, "Ucuz", np.where(ratio > 1 + tol, "Pahalı", "Makul"))
    return ratio, label


def predict_listings(model: LoadedModel, store: FeatureStore, df: pd.DataFrame, extra=None) -> pd.DataFrame:
    """Add features (if missing), predicted TL/m², value ratio and class to listings."""
    out = df.copy()
    if any(f not in out.columns for f in C.RS_FEATURES + C.OSM_FEATURES) or extra:
        out = store.add_location_features(out, extra=extra, keep_existing=not extra)
    out = encode_listing_features(out)
    out["pred_tl_m2"] = model.predict(out)
    out["pred_price_tl"] = out["pred_tl_m2"] * out["m2"]
    if C.TARGET in out.columns:
        out["value_ratio"], out["value_class"] = fair_price_label(out[C.TARGET], out["pred_tl_m2"])
    return out
