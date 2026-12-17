"""Global Moran's I and LISA (Local Moran) with k-nearest-neighbour weights.

Small, dependency-light implementation (numpy + scipy) so it also runs in the app.
Results can be cross-checked with PySAL ``esda`` (see requirements-dev.txt).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree


def knn_weights(x, y, k: int = 8) -> np.ndarray:
    """Row-standardised kNN neighbour index matrix (n, k); each weight = 1/k."""
    pts = np.c_[x, y]
    k = min(k, len(pts) - 1)
    _, idx = cKDTree(pts).query(pts, k=k + 1)
    return idx[:, 1:]


@dataclass
class MoranResult:
    I: float
    expected: float
    z: float
    p_sim: float
    k: int
    permutations: int


def morans_i(values, x, y, k: int = 8, permutations: int = 999, seed: int = 0) -> MoranResult:
    v = np.asarray(values, float)
    nb = knn_weights(x, y, k)
    z = v - v.mean()
    n = len(v)

    def stat(zz):
        lag = zz[nb].mean(axis=1)
        return (n / n) * (zz @ lag) / (zz @ zz)   # S0 = n for row-standardised weights

    I = stat(z)
    rng = np.random.default_rng(seed)
    sims = np.array([stat(rng.permutation(z)) for _ in range(permutations)])
    larger = (sims >= I).sum() if I >= sims.mean() else (sims <= I).sum()
    p = (larger + 1) / (permutations + 1)
    return MoranResult(float(I), -1 / (n - 1), float((I - sims.mean()) / sims.std()), float(p), nb.shape[1], permutations)


def lisa(values, x, y, k: int = 8, permutations: int = 499, alpha: float = 0.05, seed: int = 0):
    """Local Moran's I with conditional permutation p-values.

    Returns (Ii, p_sim, cluster) where cluster is one of HH, LL, HL, LH, "Anlamsız".
    """
    v = np.asarray(values, float)
    n = len(v)
    nb = knn_weights(x, y, k)
    kk = nb.shape[1]
    z = (v - v.mean()) / v.std()
    lag = z[nb].mean(axis=1)
    Ii = z * lag

    rng = np.random.default_rng(seed)
    others = np.arange(n)
    count = np.zeros(n)
    for i in range(n):
        pool = np.delete(others, i)
        draws = rng.choice(pool, size=(permutations, kk), replace=True)
        sim = z[i] * z[draws].mean(axis=1)
        if Ii[i] >= 0:
            count[i] = (sim >= Ii[i]).sum()
        else:
            count[i] = (sim <= Ii[i]).sum()
    p = (count + 1) / (permutations + 1)

    cluster = np.full(n, "Anlamsız", dtype=object)
    sig = p < alpha
    cluster[sig & (z > 0) & (lag > 0)] = "HH"
    cluster[sig & (z < 0) & (lag < 0)] = "LL"
    cluster[sig & (z > 0) & (lag < 0)] = "HL"
    cluster[sig & (z < 0) & (lag > 0)] = "LH"
    return Ii, p, cluster
