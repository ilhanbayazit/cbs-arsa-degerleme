"""Generate SYNTHETIC demo layers and listings so the pipeline and app run end-to-end
before the real data exists. Nothing here is a real listing; every row is flagged
``is_demo=1`` and the app shows a DEMO banner while these files are in use.

Usage:  python scripts/00_make_demo_data.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from arsa import config as C
from arsa.features import to_latlon, to_xy

rng = np.random.default_rng(7)
W, S, E, N = C.PROJECT["study_area"]["bbox"]
RES = C.PROJECT["demo_grid_resolution_m"]

# Approximate Silivri Marmara coastline (lon, lat).
COAST = np.array([[27.95, 41.080], [28.05, 41.066], [28.15, 41.075], [28.246, 41.068],
                  [28.30, 41.064], [28.37, 41.054], [28.42, 41.060]])


def coast_lat(lon):
    return np.interp(lon, COAST[:, 0], COAST[:, 1])


def densify(lonlat, step_deg=0.0003):
    pts = []
    for a, b in zip(lonlat[:-1], lonlat[1:]):
        n = max(2, int(np.hypot(*(b - a)) / step_deg))
        pts.append(np.linspace(a, b, n))
    return np.vstack(pts)


def main():
    out = C.DEMO / "layers"
    out.mkdir(parents=True, exist_ok=True)

    # ---------------- OSM-like layers (as points) ----------------
    centers = {"Silivri": (41.0736, 28.2464), "Selimpaşa": (41.0560, 28.3700), "Gümüşyaka": (41.0750, 28.0600),
               "Değirmenköy": (41.1550, 28.2050), "Çanta": (41.0800, 28.1000)}
    rows = [("center", 41.0736, 28.2464, "Silivri merkez")]
    d100 = np.array([[27.95, 41.092], [28.10, 41.088], [28.246, 41.085], [28.42, 41.075]])
    tem = np.array([[27.95, 41.190], [28.20, 41.180], [28.42, 41.170]])
    secondary = np.array([[28.2464, 41.085], [28.21, 41.16], [28.20, 41.25]])
    for lon, lat in densify(d100):
        rows.append(("main_road", lat, lon, "D100"))
    for lon, lat in densify(secondary):
        rows.append(("main_road", lat, lon, "Değirmenköy yolu"))
    for lon, lat in densify(tem):
        rows.append(("highway", lat, lon, "Otoyol"))
    for lon, lat in densify(COAST):
        rows.append(("coast", lat, lon, "Kıyı"))
    for name, (lat, lon) in centers.items():
        for layer, n, spread in [("school", 4, 0.012), ("transit", 6, 0.015), ("park", 3, 0.01), ("hospital", 1, 0.005)]:
            for _ in range(n if name == "Silivri" else max(1, n // 2)):
                rows.append((layer, lat + rng.normal(0, spread) + 0.004, lon + rng.normal(0, spread), f"{name} {layer}"))
    osm = pd.DataFrame(rows, columns=["layer", "lat", "lon", "name"])
    osm.to_csv(out / "osm_layers.csv", index=False)

    # ---------------- RS-like grid ----------------
    x0, y0 = to_xy(S, W)
    x1, y1 = to_xy(N, E)
    xs = np.arange(float(x0), float(x1), RES)
    ys = np.arange(float(y0), float(y1), RES)
    gx, gy = np.meshgrid(xs, ys)
    gx, gy = gx.ravel(), gy.ravel()
    lat, lon = to_latlon(gx, gy)
    land = lat > coast_lat(lon) + 0.001
    gx, gy, lat, lon = gx[land], gy[land], lat[land], lon[land]
    cx, cy = to_xy(np.array([c[0] for c in centers.values()]), np.array([c[1] for c in centers.values()]))
    dcen = np.min(np.hypot(gx[:, None] - cx[None], gy[:, None] - cy[None]), axis=1)
    urban = np.exp(-dcen / 2500)
    dsea = (lat - coast_lat(lon)) * 111000
    noise = lambda s: rng.normal(0, s, len(gx))
    grid = pd.DataFrame({
        "x": gx, "y": gy, "lat": lat, "lon": lon,
        "ndvi": np.clip(0.55 - 0.4 * urban + noise(0.05), -0.1, 0.9),
        "ndbi": np.clip(-0.15 + 0.35 * urban + noise(0.04), -0.5, 0.5),
        "mndwi": np.clip(-0.4 + 0.3 * np.exp(-dsea / 300) + noise(0.03), -0.8, 0.6),
        "viirs": np.clip(40 * urban + 1.5 + noise(1.0), 0, None),
        "elevation": np.clip(dsea * 0.012 + 20 * np.sin(gx / 3000) + noise(3), 0, None),
        "slope": np.clip(3 + 2 * np.abs(np.cos(gy / 2500)) + noise(0.8), 0, None),
        "built_frac": np.clip(0.8 * urban + noise(0.04), 0, 1),
        "tree_frac": np.clip(0.25 * (1 - urban) * (gy > np.median(gy)) + noise(0.03), 0, 1),
        "built_change": np.clip(0.15 * np.exp(-dcen / 6000) - 0.1 * urban + 0.05 + noise(0.02), 0, 1),
    })
    grid.to_parquet(out / "grid_features.parquet", index=False)

    # ---------------- Synthetic listings in template format ----------------
    from arsa.features import FeatureStore
    store = FeatureStore(out)
    n = 360
    pick = rng.choice(len(grid), size=n, replace=False, p=(urban + 0.08) / (urban + 0.08).sum())
    g = grid.iloc[pick].reset_index(drop=True)
    jitter_lat = g["lat"] + rng.normal(0, 0.0008, n)
    jitter_lon = g["lon"] + rng.normal(0, 0.0008, n)
    jitter_lat, jitter_lon = jitter_lat.clip(S + 1e-4, N - 1e-4), jitter_lon.clip(W + 1e-4, E - 1e-4)
    imar_p = {"Konut": 0.32, "Tarla": 0.25, "Villa": 0.1, "Ticari": 0.07, "Ticari + Konut": 0.08,
              "Bağ & Bahçe": 0.1, "Sanayi": 0.04, "Muhtelif": 0.04}
    imar = rng.choice(list(imar_p), size=n, p=list(imar_p.values()))
    mult = {"Konut": 1.0, "Tarla": 0.25, "Villa": 0.9, "Ticari": 1.6, "Ticari + Konut": 1.4,
            "Bağ & Bahçe": 0.35, "Sanayi": 0.8, "Muhtelif": 0.5}
    m2 = np.round(np.where(np.isin(imar, ["Tarla", "Bağ & Bahçe"]), rng.lognormal(8.3, 0.8, n), rng.lognormal(6.3, 0.6, n)))
    kaks = np.where(np.isin(imar, ["Tarla", "Bağ & Bahçe"]), np.nan, rng.choice([0.2, 0.3, 0.5, 0.8, 1.0, 1.5], n))
    gabari = np.where(np.isnan(kaks), np.nan, rng.choice([6.5, 9.5, 12.5, 15.5], n))
    f = store.location_features(jitter_lat.to_numpy(), jitter_lon.to_numpy())
    base = 9000 * np.exp(-f["d_coast"] / 4000) + 5000 * np.exp(-f["d_center"] / 3000) + 1500 * np.exp(-f["d_mainroad"] / 1500) + 800
    unit = base * np.vectorize(mult.get)(imar) * (1 + np.nan_to_num(kaks) * 0.35) * (m2 / 500) ** -0.08
    unit *= rng.lognormal(0, 0.18, n)
    price = np.round(unit * m2, -3)
    start = pd.Timestamp(C.PROJECT["listing_collection"]["start_date"])
    dates = start + pd.to_timedelta(rng.integers(0, 55, n), unit="D")
    listings = pd.DataFrame({
        "ilan_no": [f"DEMO-{i:04d}" for i in range(1, n + 1)],
        "ilan_tarihi": (dates - pd.to_timedelta(rng.integers(0, 20, n), unit="D")).strftime("%Y-%m-%d"),
        "toplama_tarihi": dates.strftime("%Y-%m-%d"),
        "url": "",
        "mahalle": "",
        "imar_durumu": imar,
        "m2": m2,
        "fiyat_tl": price,
        "kaks": kaks,
        "gabari": gabari,
        "tapu_durumu": rng.choice(["Müstakil Parsel", "Hisseli Tapu"], n, p=[0.7, 0.3]),
        "kimden": rng.choice(["Sahibinden", "Emlak Ofisinden"], n, p=[0.35, 0.65]),
        "latitude": jitter_lat.round(6),
        "longitude": jitter_lon.round(6),
        "notlar": "SENTETİK DEMO VERİSİ",
    })
    from arsa.datasets import DEMO_NAME, Dataset
    demo = Dataset(DEMO_NAME)
    demo.raw.mkdir(parents=True, exist_ok=True)
    listings.to_csv(demo.listings_csv, index=False)
    demo.write_meta(label="Demo (sentetik)", demo=True, source="scripts/00_make_demo_data.py", n_listings=n)
    print(f"Demo katmanları: {out} | grid {len(grid)} hücre ({RES} m) | OSM {len(osm)} nokta | {n} sentetik ilan")


if __name__ == "__main__":
    main()
