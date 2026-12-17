"""[Üye 3] Predict TL/m² on the full study-area grid and compute the price index (median = 100).

Output: outputs/grid_prediction.parquet, outputs/grid_prediction.csv
Usage:  python scripts/05_predict_grid.py [--imar Konut]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from arsa import config as C
from arsa.features import FeatureStore
from arsa.model import LoadedModel
from arsa.predict import predict_grid, reference_parcel


def main():
    imar = sys.argv[sys.argv.index("--imar") + 1] if "--imar" in sys.argv else None
    df = pd.read_csv(C.PROCESSED / "regression_dataset.csv")
    model, store = LoadedModel(), FeatureStore()
    parcel = reference_parcel(df, imar)
    g = predict_grid(model, store, parcel)
    C.OUTPUTS.mkdir(exist_ok=True)
    cols = ["lat", "lon", "x", "y", "pred_tl_m2", "index"]
    g[cols].to_parquet(C.OUTPUTS / "grid_prediction.parquet", index=False)
    g[cols].to_csv(C.OUTPUTS / "grid_prediction.csv", index=False)
    print(f"Referans parsel: {parcel}")
    print(f"{len(g)} hücre | medyan {g['pred_tl_m2'].median():,.0f} TL/m² | model {model.version}")


if __name__ == "__main__":
    main()
