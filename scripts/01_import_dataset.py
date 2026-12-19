"""Import a listing file (XLSX / CSV / GeoJSON in template format) as a NEW dataset, then
build features and train its model.

Usage:  python scripts/01_import_dataset.py C:/Users/.../Silivri-300.xlsx --label "Silivri-300"
        [--name silivri-300] [--overwrite] [--no-train]
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import argparse

from arsa.pipeline import PipelineError, build_dataset, import_listings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--label", required=True)
    ap.add_argument("--name")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--no-train", action="store_true")
    a = ap.parse_args()
    try:
        ds = import_listings(Path(a.file), a.label, a.name, overwrite=a.overwrite)
        build_dataset(ds)
    except PipelineError as e:
        raise SystemExit(f"HATA:\n{e}")
    print(f"Veri seti oluşturuldu: data/datasets/{ds.name}")
    if not a.no_train:
        here = Path(__file__).parent
        for script in ("03_spatial_autocorrelation.py", "04_train_models.py", "05_predict_grid.py"):
            subprocess.run([sys.executable, str(here / script), "--dataset", ds.name], check=True)


if __name__ == "__main__":
    main()
