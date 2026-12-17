"""[Üye 3] Train and compare RF / XGBoost / LightGBM with spatial block CV, explain with SHAP.

Output: models/vNNN/ (model.joblib, meta.json, cv_results.csv), models/registry.json,
        outputs/model_comparison.csv, outputs/shap_summary.png, outputs/shap_importance.csv
Usage:  python scripts/04_train_models.py [--quick]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from arsa import config as C
from arsa.model import LoadedModel, shap_importance, train_all


def main():
    df = pd.read_csv(C.PROCESSED / "regression_dataset.csv")
    res = train_all(df, quick="--quick" in sys.argv, note="scripts/04_train_models.py")
    C.OUTPUTS.mkdir(exist_ok=True)
    res.table.to_csv(C.OUTPUTS / "model_tuning_all.csv", index=False)
    res.summary.to_csv(C.OUTPUTS / "model_comparison.csv", index=False)
    print("\nModel karşılaştırması (mekânsal blok CV):")
    print(res.summary[["model", "r2", "rmse", "mae"]].to_string(index=False))
    print(f"\nEn iyi: {res.best_model} -> {res.version}")

    model = LoadedModel(res.version)
    imp, values, sample = shap_importance(model, df)
    imp.rename("mean_abs_shap").to_csv(C.OUTPUTS / "shap_importance.csv")
    try:
        import shap
        shap.summary_plot(values, sample, show=False)
        plt.savefig(C.OUTPUTS / "shap_summary.png", dpi=150, bbox_inches="tight")
        print("SHAP: outputs/shap_summary.png")
    except Exception as e:  # plotting is optional
        print("SHAP grafiği çizilemedi:", e)


if __name__ == "__main__":
    main()
