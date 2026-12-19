"""[Üye 2] Global Moran's I and LISA on unit price (log TL/m²).

Output: outputs/moran.json, outputs/lisa.csv, outputs/lisa_map.png
Usage:  python scripts/03_spatial_autocorrelation.py
"""
from _common import parse

import json
from dataclasses import asdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from arsa import config as C
from arsa.spatial_stats import lisa, morans_i

COLORS = {"HH": "#d7191c", "LL": "#2c7bb6", "HL": "#fdae61", "LH": "#abd9e9", "Anlamsız": "#d0d0d0"}


def main():
    args = parse(__doc__)
    df = pd.read_csv(args.ds.regression_csv)
    v = np.log(df[C.TARGET])
    res = morans_i(v, df["x"], df["y"], k=8)
    print(f"Global Moran's I = {res.I:.3f} (E[I]={res.expected:.4f}, z={res.z:.2f}, p={res.p_sim:.3f})")
    Ii, p, cl = lisa(v, df["x"], df["y"], k=8)
    out = args.ds.outputs
    out.mkdir(parents=True, exist_ok=True)
    (out / "moran.json").write_text(json.dumps(asdict(res), indent=2), encoding="utf-8")
    pd.DataFrame({"id": df["id"], "latitude": df["latitude"], "longitude": df["longitude"],
                  "local_I": Ii, "p_sim": p, "cluster": cl}).to_csv(out / "lisa.csv", index=False)
    fig, ax = plt.subplots(figsize=(8, 6))
    for k, c in COLORS.items():
        m = cl == k
        ax.scatter(df["longitude"][m], df["latitude"][m], s=14, c=c, label=f"{k} ({m.sum()})", edgecolors="k", linewidths=0.2)
    ax.set_title(f"LISA kümeleri, log(TL/m²)  |  Moran's I = {res.I:.3f}, p = {res.p_sim:.3f}")
    ax.legend()
    fig.savefig(out / "lisa_map.png", dpi=150, bbox_inches="tight")
    print("Kaydedildi: outputs/moran.json, outputs/lisa.csv, outputs/lisa_map.png")


if __name__ == "__main__":
    main()
