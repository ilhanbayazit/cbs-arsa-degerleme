"""[Üye 3] Train and compare RF / XGBoost / LightGBM with spatial block CV, explain with SHAP.

Output: models/vNNN/ (model.joblib, meta.json, cv_results.csv), models/registry.json,
        outputs/model_comparison.csv, outputs/shap_summary.png, outputs/shap_importance.csv
Usage:  python scripts/04_train_models.py [--quick]
"""
from _common import parse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from arsa import config as C
from arsa.model import LoadedModel, shap_importance, train_all


def main():
    args = parse(__doc__, lambda ap: ap.add_argument("--quick", action="store_true"))
    df = pd.read_csv(args.ds.regression_csv)
    res = train_all(df, args.ds.models, quick=args.quick, note="scripts/04_train_models.py")
    out = args.ds.outputs
    out.mkdir(parents=True, exist_ok=True)
    res.table.to_csv(out / "model_tuning_all.csv", index=False)
    res.summary.to_csv(out / "model_comparison.csv", index=False)
    print("\nModel karşılaştırması (mekânsal blok CV):")
    print(res.summary[["model", "r2", "rmse", "mae"]].to_string(index=False))
    print(f"\nEn iyi: {res.best_model} -> {res.version}")

    model = LoadedModel(args.ds.models, res.version)
    imp, values, sample = shap_importance(model, df)
    imp.rename("mean_abs_shap").to_csv(out / "shap_importance.csv")
    try:
        import shap
        shap.summary_plot(values, sample, show=False)
        plt.savefig(out / "shap_summary.png", dpi=150, bbox_inches="tight")
        print("SHAP: outputs/shap_summary.png")
    except Exception as e:  # plotting is optional
        print("SHAP grafiği çizilemedi:", e)


if __name__ == "__main__":
    main()
