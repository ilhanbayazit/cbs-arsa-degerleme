"""Listing template, cleaning and validation.

Used by the manual data-entry workflow (data/templates/ilan_sablonu.csv)
and by the app's upload page. Error messages are Turkish because users see them.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as C

# Template columns. Required ones must exist and be filled.
TEMPLATE_COLUMNS = [
    "ilan_no", "ilan_tarihi", "toplama_tarihi", "url", "mahalle",
    "imar_durumu", "m2", "fiyat_tl", "kaks", "gabari", "tapu_durumu", "kimden",
    "latitude", "longitude", "notlar",
]
REQUIRED = ["imar_durumu", "m2", "fiyat_tl", "latitude", "longitude"]
PRIVATE_COLUMNS = ["ilan_no", "url", "notlar"]   # never published on GitHub
FORBIDDEN_HINTS = ["satici", "satıcı", "telefon", "phone", "tel_no", "gsm", "isim", "ad_soyad", "owner"]
PHONE_RE = re.compile(r"(?<!\d)(?:\+?90|0)?\s*5\d{2}\s*\d{3}\s*\d{2}\s*\d{2}(?!\d)")


@dataclass
class ValidationResult:
    df: pd.DataFrame | None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors and self.df is not None and len(self.df) > 0


def _to_float(s: pd.Series) -> pd.Series:
    """Parse Turkish-formatted numbers: '1.250.000' -> 1250000, '0,30' -> 0.30."""
    def conv(v):
        if pd.isna(v):
            return np.nan
        if isinstance(v, (int, float, np.number)):
            return float(v)
        t = str(v).strip().replace("TL", "").replace("₺", "").replace("m²", "").replace(" ", "")
        if t == "" or t.lower() in {"belirtilmemiş", "belirtilmemis", "yok", "-"}:
            return np.nan
        if t.lower() in {"serbest"}:
            return 99.0
        if "," in t:
            t = t.replace(".", "").replace(",", ".")
        elif t.count(".") > 1 or re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
            t = t.replace(".", "")
        try:
            return float(t)
        except ValueError:
            return np.nan
    return s.map(conv)


def _match_class(v, classes: list[str]) -> str:
    if pd.isna(v):
        return "Diğer"
    t = str(v).strip().lower()
    for c in classes:
        if c.lower() == t:
            return c
    return "Diğer"


def read_any(file, name: str) -> pd.DataFrame:
    """Read CSV (comma or semicolon) or GeoJSON point file into a DataFrame."""
    name = name.lower()
    if name.endswith((".geojson", ".json")):
        gj = json.load(file)
        rows = []
        for i, feat in enumerate(gj.get("features", [])):
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Point":
                raise ValueError(f"GeoJSON {i + 1}. öğe Point değil ({geom.get('type')}). Yalnızca nokta kabul edilir.")
            lon, lat = geom["coordinates"][:2]
            rows.append({**(feat.get("properties") or {}), "longitude": lon, "latitude": lat})
        return pd.DataFrame(rows)
    raw = file.read()
    text = raw.decode("utf-8-sig") if isinstance(raw, bytes) else raw
    sep = ";" if text.splitlines()[0].count(";") > text.splitlines()[0].count(",") else ","
    from io import StringIO
    return pd.read_csv(StringIO(text), sep=sep, dtype=str)


def validate_listings(df: pd.DataFrame, require_price: bool = True) -> ValidationResult:
    """Check columns, types, coordinates and privacy rules; return a cleaned frame."""
    res = ValidationResult(df=None)
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    df = df.rename(columns={"lat": "latitude", "lon": "longitude", "lng": "longitude",
                            "fiyat": "fiyat_tl", "alan_m2": "m2", "imar": "imar_durumu"})

    bad = [c for c in df.columns if any(h in c for h in FORBIDDEN_HINTS)]
    if bad:
        res.errors.append(f"Kişisel veri sütunları yasak (satıcı adı/telefon): {', '.join(bad)}. Bu sütunları silip tekrar yükleyin.")
    text_cols = [c for c in df.select_dtypes(include=["object", "string"]).columns
                 if c not in ("ilan_no", "url", "latitude", "longitude", "m2", "fiyat_tl", "kaks", "gabari")]
    for c in text_cols:
        if df[c].astype(str).str.contains(PHONE_RE).any():
            res.errors.append(f"'{c}' sütununda telefon numarasına benzeyen değer var. Telefon numarası kaydedilmemeli.")

    required = REQUIRED if require_price else [c for c in REQUIRED if c != "fiyat_tl"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        res.errors.append(f"Eksik zorunlu sütun(lar): {', '.join(missing)}. Şablon: data/templates/ilan_sablonu.csv")
        return res

    for c in ["m2", "fiyat_tl", "kaks", "gabari", "latitude", "longitude"]:
        if c in df.columns:
            df[c] = _to_float(df[c])
        else:
            df[c] = np.nan

    n0 = len(df)
    for c in required:
        empty = df[c].isna() if c != "imar_durumu" else df[c].isna() | (df[c].astype(str).str.strip() == "")
        if empty.any():
            rows = (np.where(empty)[0] + 2).tolist()[:10]
            res.errors.append(f"'{c}' boş veya sayı değil, satır(lar): {rows}{' ...' if empty.sum() > 10 else ''}")

    w, s, e, n = C.PROJECT["study_area"]["bbox"]
    in_tr = df["latitude"].between(35.5, 42.5) & df["longitude"].between(25.5, 45.0)
    swapped = (~in_tr) & df["longitude"].between(35.5, 42.5) & df["latitude"].between(25.5, 45.0)
    if swapped.any():
        res.errors.append(f"Enlem/boylam yer değiştirmiş görünüyor, satır(lar): {(np.where(swapped)[0] + 2).tolist()[:10]}")
    outside = ~(df["latitude"].between(s, n) & df["longitude"].between(w, e)) & df["latitude"].notna()
    if outside.any():
        res.errors.append(
            f"Koordinat çalışma alanı dışında ({C.PROJECT['study_area']['name']}, bbox {w},{s},{e},{n}), "
            f"satır(lar): {(np.where(outside)[0] + 2).tolist()[:10]}"
        )
    if (df["m2"] <= 0).any():
        res.errors.append("m2 sıfır veya negatif olamaz.")
    if require_price and (df["fiyat_tl"] <= 0).any():
        res.errors.append("fiyat_tl sıfır veya negatif olamaz.")

    if res.errors:
        return res

    df["imar_durumu"] = df["imar_durumu"].map(lambda v: _match_class(v, C.IMAR_CLASSES))
    df["tapu_durumu"] = df.get("tapu_durumu", pd.Series(index=df.index, dtype=object)).map(lambda v: _match_class(v, C.TAPU_CLASSES))
    df["kimden"] = df.get("kimden", pd.Series(index=df.index, dtype=object)).map(lambda v: _match_class(v, C.KIMDEN_CLASSES))
    if require_price:
        df[C.TARGET] = df["fiyat_tl"] / df["m2"]
        q1, q99 = df[C.TARGET].quantile([0.01, 0.99]) if len(df) > 50 else (0, np.inf)
        extreme = (df[C.TARGET] < q1 * 0.2) | (df[C.TARGET] > q99 * 5)
        if extreme.any():
            res.warnings.append(f"{int(extreme.sum())} satırda birim fiyat aşırı uç; kontrol edin.")
    if "ilan_no" in df.columns:
        dup = df["ilan_no"].notna() & df["ilan_no"].duplicated()
        if dup.any():
            res.warnings.append(f"{int(dup.sum())} tekrar eden ilan_no çıkarıldı.")
            df = df[~dup]
    res.df = df.reset_index(drop=True)
    if len(res.df) < n0:
        res.warnings.append(f"{n0 - len(res.df)} satır çıkarıldı.")
    return res


def encode_listing_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add model-ready listing columns (imar_code, tapu_code, log_m2, kaks, gabari)."""
    out = df.copy()
    out["imar_code"] = out["imar_durumu"].map(lambda v: C.IMAR_CLASSES.index(_match_class(v, C.IMAR_CLASSES)))
    tapu = out["tapu_durumu"] if "tapu_durumu" in out else pd.Series("Diğer", index=out.index)
    out["tapu_code"] = tapu.map(lambda v: C.TAPU_CLASSES.index(_match_class(v, C.TAPU_CLASSES)))
    out["log_m2"] = np.log(out["m2"].astype(float))
    out["kaks"] = out["kaks"].astype(float).fillna(0.0)
    out["gabari"] = out["gabari"].astype(float).fillna(0.0)
    return out


def public_view(df: pd.DataFrame) -> pd.DataFrame:
    """Drop URL / ilan_no / notes before anything is written to the public repo."""
    return df.drop(columns=[c for c in PRIVATE_COLUMNS if c in df.columns])
