"""[Üye 1] Convert the GEE multiband GeoTIFF into the runtime grid layer.

Input : GeoTIFF exported by gee/02_export_features.js (EPSG:32635, 30 m, bands = RS_FEATURES)
Output: data/layers/grid_features.parquet  (x, y, lat, lon + one column per band)

Usage:  python scripts/10_gee_raster_to_grid.py path/to/silivri_rs_features.tif [--step 1]
        --step N keeps every N-th pixel (e.g. 3 -> 90 m) if the file is too big for hosting.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from arsa import config as C
from arsa.features import to_latlon


def main():
    import rasterio  # dev dependency (requirements-dev.txt)

    tif = Path(sys.argv[1])
    step = int(sys.argv[sys.argv.index("--step") + 1]) if "--step" in sys.argv else 1
    with rasterio.open(tif) as src:
        if src.crs.to_string() != C.CRS_PROJ:
            raise SystemExit(f"CRS {src.crs} beklenen {C.CRS_PROJ} değil. GEE export crs ayarını kontrol edin.")
        names = list(src.descriptions)
        missing = [f for f in C.RS_FEATURES if f not in names]
        if missing:
            raise SystemExit(f"Eksik bantlar: {missing}. Mevcut: {names}")
        arr = src.read()[:, ::step, ::step]
        rows, cols = np.mgrid[0:src.height:step, 0:src.width:step]
        xs, ys = rasterio.transform.xy(src.transform, rows.ravel(), cols.ravel())
    data = {n: arr[i].ravel() for i, n in enumerate(names)}
    df = pd.DataFrame({"x": np.asarray(xs), "y": np.asarray(ys), **data})
    df = df.dropna(subset=C.RS_FEATURES, how="all")
    df["lat"], df["lon"] = to_latlon(df["x"], df["y"])
    C.LAYERS.mkdir(parents=True, exist_ok=True)
    df.astype({c: "float32" for c in C.RS_FEATURES}).to_parquet(C.LAYERS / "grid_features.parquet", index=False)
    print(f"{len(df)} hücre -> data/layers/grid_features.parquet")


if __name__ == "__main__":
    main()
