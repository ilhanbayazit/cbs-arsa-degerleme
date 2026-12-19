"""Model training with spatial block cross-validation, tuning and versioning.

* Models: Random Forest, XGBoost, LightGBM (each with a small hyper-parameter grid).
* Target: log(unit_tl_m2) during fitting; metrics are reported in TL/m².
* CV: spatial blocks (``spatial_cv_block_m`` square blocks) with GroupKFold, so
  neighbouring parcels never sit in both train and test folds.
* Every training run is saved as a new version in models/vNNN/ with meta.json.
"""
from __future__ import annotations

import itertools
import json
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold

from . import config as C


def _registry(models_dir: Path) -> Path:
    return Path(models_dir) / "registry.json"


def _rf(**p):
    return RandomForestRegressor(n_jobs=-1, random_state=42, **p)


def _xgb(**p):
    from xgboost import XGBRegressor
    return XGBRegressor(random_state=42, n_jobs=-1, tree_method="hist", verbosity=0, **p)


def _lgbm(**p):
    from lightgbm import LGBMRegressor
    return LGBMRegressor(random_state=42, n_jobs=-1, verbose=-1, **p)


MODEL_SPECS = {
    "RandomForest": (_rf, {
        "n_estimators": [300], "max_depth": [None, 12], "min_samples_leaf": [1, 3], "max_features": [0.5],
    }),
    "XGBoost": (_xgb, {
        "n_estimators": [400], "learning_rate": [0.03, 0.08], "max_depth": [4, 6], "subsample": [0.8],
        "colsample_bytree": [0.8],
    }),
    "LightGBM": (_lgbm, {
        "n_estimators": [400], "learning_rate": [0.03, 0.08], "num_leaves": [15, 31], "min_child_samples": [10],
        "subsample": [0.8], "subsample_freq": [1], "colsample_bytree": [0.8],
    }),
}
QUICK_GRID = {  # used for in-app retraining so it stays fast
    "RandomForest": {"n_estimators": [200], "max_depth": [None], "min_samples_leaf": [2], "max_features": [0.5]},
    "XGBoost": {"n_estimators": [300], "learning_rate": [0.05], "max_depth": [5], "subsample": [0.8], "colsample_bytree": [0.8]},
    "LightGBM": {"n_estimators": [300], "learning_rate": [0.05], "num_leaves": [31], "min_child_samples": [10],
                 "subsample": [0.8], "subsample_freq": [1], "colsample_bytree": [0.8]},
}


def spatial_blocks(x, y, block_m: float | None = None) -> np.ndarray:
    b = block_m or C.PROJECT["spatial_cv_block_m"]
    bx = np.floor(np.asarray(x) / b).astype(int)
    by = np.floor(np.asarray(y) / b).astype(int)
    return bx * 100000 + by


def _grid(params: dict):
    keys = list(params)
    for combo in itertools.product(*(params[k] for k in keys)):
        yield dict(zip(keys, combo))


def spatial_cv(make, params, X, y, groups, n_splits=5):
    n_splits = min(n_splits, len(np.unique(groups)))
    pred = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=n_splits).split(X, y, groups):
        m = make(**params).fit(X.iloc[tr], np.log(y[tr]))
        pred[te] = np.exp(m.predict(X.iloc[te]))
    return {
        "r2": float(r2_score(y, pred)),
        "rmse": float(np.sqrt(mean_squared_error(y, pred))),
        "mae": float(np.mean(np.abs(y - pred))),
    }, pred


@dataclass
class TrainResult:
    version: str
    best_model: str
    table: pd.DataFrame      # every model/param combination
    summary: pd.DataFrame    # best params per model
    meta: dict


def train_all(df: pd.DataFrame, models_dir: Path, quick: bool = False, note: str = "", log=print) -> TrainResult:
    df = df.dropna(subset=[C.TARGET]).reset_index(drop=True)
    feats = [f for f in C.FEATURES + C.OPTIONAL_LISTING_FEATURES if f in df.columns and df[f].notna().any()]
    X = df[feats].astype(float)
    y = df[C.TARGET].to_numpy(float)
    groups = spatial_blocks(df["x"], df["y"])
    rows = []
    for name, (make, grid) in MODEL_SPECS.items():
        grid = QUICK_GRID[name] if quick else grid
        for params in _grid(grid):
            t0 = time.time()
            scores, _ = spatial_cv(make, params, X, y, groups)
            rows.append({"model": name, "params": json.dumps(params), **scores, "sec": round(time.time() - t0, 1)})
            log(f"{name} {params} -> R²={scores['r2']:.3f} RMSE={scores['rmse']:.0f} TL/m²")
    table = pd.DataFrame(rows).sort_values("rmse").reset_index(drop=True)
    summary = table.groupby("model", as_index=False).first().sort_values("rmse").reset_index(drop=True)
    best = summary.iloc[0]
    make = MODEL_SPECS[best["model"]][0]
    params = json.loads(best["params"])
    final = make(**params).fit(X, np.log(y))

    models_dir = Path(models_dir)
    version = _next_version(models_dir)
    vdir = models_dir / version
    vdir.mkdir(parents=True, exist_ok=True)
    joblib.dump(final, vdir / "model.joblib")
    table.to_csv(vdir / "cv_results.csv", index=False)
    meta = {
        "version": version,
        "created": datetime.now().isoformat(timespec="seconds"),
        "best_model": best["model"],
        "params": params,
        "features": feats,
        "defaults": {f: float(X[f].median()) if X[f].notna().any() else 0.0 for f in feats},
        "n_train": int(len(df)),
        "cv": {"r2": float(best["r2"]), "rmse": float(best["rmse"]), "mae": float(best["mae"]),
               "scheme": f"GroupKFold, {C.PROJECT['spatial_cv_block_m']} m mekânsal bloklar"},
        "comparison": summary[["model", "r2", "rmse", "mae", "params"]].to_dict("records"),
        "quick": quick,
        "note": note,
        "demo": bool(df.get("is_demo", pd.Series([False])).any()),
    }
    (vdir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    reg = load_registry(models_dir)
    reg["versions"].append({k: meta[k] for k in ("version", "created", "best_model", "n_train", "note")} | {"cv": meta["cv"]})
    reg["active"] = version
    _save_registry(reg, models_dir)
    return TrainResult(version, best["model"], table, summary, meta)


def load_registry(models_dir: Path) -> dict:
    f = _registry(models_dir)
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    return {"active": None, "versions": []}


def _save_registry(reg: dict, models_dir: Path):
    Path(models_dir).mkdir(parents=True, exist_ok=True)
    _registry(models_dir).write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")


def set_active(version: str, models_dir: Path):
    reg = load_registry(models_dir)
    reg["active"] = version
    _save_registry(reg, models_dir)


def _next_version(models_dir: Path) -> str:
    existing = [int(p.name[1:]) for p in Path(models_dir).glob("v[0-9][0-9][0-9]") if p.is_dir()]
    return f"v{(max(existing) + 1 if existing else 1):03d}"


class LoadedModel:
    def __init__(self, models_dir: Path, version: str | None = None):
        reg = load_registry(models_dir)
        version = version or reg.get("active")
        if not version:
            raise FileNotFoundError("Eğitilmiş model yok. `python scripts/04_train_models.py` çalıştırın.")
        vdir = Path(models_dir) / version
        self.dir = vdir
        self.version = version
        self.model = joblib.load(vdir / "model.joblib")
        self.meta = json.loads((vdir / "meta.json").read_text(encoding="utf-8"))
        self.features = self.meta["features"]

    def matrix(self, df: pd.DataFrame) -> pd.DataFrame:
        """Model input; features the frame lacks (e.g. optional Evet/Hayır fields) get the training median."""
        defaults = self.meta.get("defaults", {})
        X = pd.DataFrame(index=df.index)
        for f in self.features:
            col = pd.to_numeric(df[f], errors="coerce") if f in df.columns else pd.Series(np.nan, index=df.index)
            X[f] = col.fillna(defaults.get(f, 0.0)) if f in C.OPTIONAL_LISTING_FEATURES else col
        return X.astype(float)

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return np.exp(self.model.predict(self.matrix(df)))


def shap_importance(model: LoadedModel, X: pd.DataFrame, max_rows: int = 500):
    """Return (mean |SHAP| per feature, shap values, sample) for the loaded model."""
    import shap
    sample = model.matrix(X)
    if len(sample) > max_rows:
        sample = sample.sample(max_rows, random_state=0)
    values = shap.TreeExplainer(model.model).shap_values(sample)
    imp = pd.Series(np.abs(values).mean(axis=0), index=model.features).sort_values(ascending=False)
    return imp, values, sample
