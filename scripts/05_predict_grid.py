"""[Üye 3] Predict TL/m² on the full study-area grid and compute the price index (median = 100).

Output: outputs/grid_prediction.parquet, outputs/grid_prediction.csv
Usage:  python scripts/05_predict_grid.py [--imar Konut]
"""
from _common import parse

import pandas as pd

from arsa import config as C
from arsa.features import FeatureStore
from arsa.model import LoadedModel
from arsa.predict import predict_grid, reference_parcel


def main():
    args = parse(__doc__, lambda ap: ap.add_argument("--imar"))
    imar = args.imar
    df = pd.read_csv(args.ds.regression_csv)
    model, store = LoadedModel(args.ds.models), FeatureStore()
    parcel = reference_parcel(df, imar)
    g = predict_grid(model, store, parcel)
    out = args.ds.outputs
    out.mkdir(parents=True, exist_ok=True)
    cols = ["lat", "lon", "x", "y", "pred_tl_m2", "index"]
    g[cols].to_parquet(out / "grid_prediction.parquet", index=False)
    g[cols].to_csv(out / "grid_prediction.csv", index=False)
    print(f"Referans parsel: {parcel}")
    print(f"{len(g)} hücre | medyan {g['pred_tl_m2'].median():,.0f} TL/m² | model {model.version}")


if __name__ == "__main__":
    main()
