"""Smoke tests: `python -m pytest -q` (run scripts/00 and 02 first)."""
import sys
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from arsa import config as C
from arsa.features import FeatureStore
from arsa.predict import fair_price_label, price_index
from arsa.schema import read_any, validate_listings
from arsa.spatial_stats import morans_i

TEMPLATE = C.TEMPLATES / "ilan_sablonu.csv"


def test_template_is_valid():
    res = validate_listings(pd.read_csv(TEMPLATE, dtype=str))
    assert res.ok, res.errors
    assert res.df[C.TARGET].iloc[0] == 4250000 / 500


def test_turkish_numbers_and_semicolon():
    csv = "imar_durumu;m2;fiyat_tl;kaks;latitude;longitude\nKonut;1.250;3.750.000;0,30;41,08;28,24\n"
    res = validate_listings(read_any(BytesIO(csv.encode()), "a.csv"))
    assert res.ok, res.errors
    r = res.df.iloc[0]
    assert r["m2"] == 1250 and r["fiyat_tl"] == 3_750_000 and abs(r["kaks"] - 0.3) < 1e-9


def test_rejects_missing_columns_outside_and_phone():
    assert not validate_listings(pd.DataFrame({"m2": ["100"]})).ok
    out = pd.DataFrame({"imar_durumu": ["Konut"], "m2": ["100"], "fiyat_tl": ["1000000"],
                        "latitude": ["39.9"], "longitude": ["32.8"]})
    assert any("dışında" in e for e in validate_listings(out).errors)
    swapped = out.assign(latitude="28.24", longitude="41.08")
    assert any("yer değiştirmiş" in e for e in validate_listings(swapped).errors)
    phone = out.assign(latitude="41.08", longitude="28.24", mahalle="ara 0532 123 45 67")
    assert any("telefon" in e for e in validate_listings(phone).errors)
    seller = out.assign(latitude="41.08", longitude="28.24", satici_adi="X")
    assert not validate_listings(seller).ok


def test_geojson_upload():
    gj = b'{"type":"FeatureCollection","features":[{"type":"Feature","geometry":{"type":"Point","coordinates":[28.24,41.08]},"properties":{"imar_durumu":"Tarla","m2":5000,"fiyat_tl":2500000}}]}'
    res = validate_listings(read_any(BytesIO(gj), "x.geojson"))
    assert res.ok, res.errors


def test_fair_price_and_index():
    _, lab = fair_price_label([80, 100, 120], [100, 100, 100])
    assert list(lab) == ["Ucuz", "Makul", "Pahalı"]
    assert np.median(price_index([1, 2, 3, 4, 5])) == 100


def test_features_any_location_offline():
    store = FeatureStore()
    f = store.location_features(np.array([41.08]), np.array([28.24]))
    for c in C.RS_FEATURES + C.OSM_FEATURES:
        assert c in f.columns and np.isfinite(f[c]).all(), c


def test_moran_detects_clustering():
    rng = np.random.default_rng(0)
    x, y = rng.uniform(0, 10000, 200), rng.uniform(0, 10000, 200)
    assert morans_i(x / 1000 + rng.normal(0, 0.3, 200), x, y, permutations=99).I > 0.3


def test_coordinates_with_three_decimals_are_not_thousands():
    df = pd.DataFrame({"imar_durumu": ["Tarla"], "m2": ["1.600"], "fiyat_tl": ["2650000"],
                       "latitude": ["41.136"], "longitude": ["28.206"]})
    res = validate_listings(df)
    assert res.ok, res.errors
    r = res.df.iloc[0]
    assert r["longitude"] == 28.206 and r["m2"] == 1600


def test_unit_price_column_is_not_a_phone_number():
    df = pd.DataFrame({"imar_durumu": ["Tarla"], "m2": ["300"], "fiyat_tl": ["1600000000"],
                       "latitude": ["41.1"], "longitude": ["28.2"], C.TARGET: ["5333333.333"]})
    assert validate_listings(df).ok


def test_excel_bool_fields_encoded():
    from arsa.schema import encode_listing_features
    df = pd.DataFrame({"imar_durumu": ["Konut"], "m2": ["300"], "fiyat_tl": ["3000000"], "latitude": ["41.1"],
                       "longitude": ["28.2"], "elektrik": ["Evet"], "su": ["Hayır"]})
    out = encode_listing_features(validate_listings(df).df)
    assert out["elektrik"].iat[0] == 1 and out["su"].iat[0] == 0
