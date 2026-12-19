"""Project-wide settings, paths and feature definitions.

Every module (GEE, OSM, model, app) reads from here so the four parts stay
consistent. Edit config/project.json for names, dates and study area.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "config" / "project.json"

DATA = ROOT / "data"
RAW = DATA / "raw"                # private: listings with URL / ilan_no (git-ignored)
PROCESSED = DATA / "processed"    # public: regression dataset without URL / ilan_no
LAYERS = DATA / "layers"          # feature layers used at runtime (grid + OSM points)
UPLOADS = DATA / "uploads"        # listings uploaded through the app
DEMO = DATA / "demo"              # synthetic demo data (not real listings)
TEMPLATES = DATA / "templates"
MODELS = ROOT / "models"
OUTPUTS = ROOT / "outputs"


def load_project() -> dict:
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


PROJECT = load_project()
CRS_GEO = "EPSG:4326"
CRS_PROJ = PROJECT["study_area"]["crs_projected"]

# ---------------------------------------------------------------------------
# Categorical listing attributes (fixed codes so models stay comparable).
# ---------------------------------------------------------------------------
IMAR_CLASSES = [
    "Tarla", "Bağ & Bahçe", "Zeytinlik", "Konut", "Villa", "Ticari",
    "Ticari + Konut", "Turizm", "Sanayi", "Depo & Antrepo", "Muhtelif", "Diğer",
]
TAPU_CLASSES = [
    "Müstakil Parsel", "Hisseli Tapu", "Tahsis", "Zilliyet", "Kat İrtifakı", "Diğer",
]
KIMDEN_CLASSES = ["Sahibinden", "Emlak Ofisinden", "İnşaat Firmasından", "Bankadan", "Diğer"]

# ---------------------------------------------------------------------------
# Feature groups. Names are the column names in regression_dataset.csv.
# ---------------------------------------------------------------------------
LISTING_FEATURES = ["imar_code", "kaks", "gabari", "log_m2", "tapu_code"]

# Remote-sensing features (Member 1, GEE). Stored as a grid in data/layers/grid_features.parquet.
# Values are neighbourhood means (buffer) so a point lookup equals "mean around the point".
RS_FEATURES = [
    "ndvi", "ndbi", "mndwi", "viirs", "elevation", "slope",
    "built_frac", "tree_frac", "built_change",
]

# Accessibility features (Member 2, OSM). Distance in metres to the nearest feature of each layer
# in data/layers/osm_layers.csv (column "layer").
OSM_LAYERS = {
    "d_center": "center",
    "d_mainroad": "main_road",
    "d_highway": "highway",
    "d_transit": "transit",
    "d_school": "school",
    "d_hospital": "hospital",
    "d_park": "park",
    "d_coast": "coast",
}
OSM_FEATURES = list(OSM_LAYERS)

FEATURES = LISTING_FEATURES + RS_FEATURES + OSM_FEATURES

# Optional listing fields (Evet/Hayır -> 1/0, plus road frontage). Used by the model only when the
# dataset has them; a location query without them gets the training median.
BOOL_LISTING_FIELDS = [
    "krediye_uygun", "takas", "elektrik", "su", "dogalgaz", "kanalizasyon", "yolu_acilmis",
    "ana_yola_yakin", "denize_yakin", "kose_parsel", "ifrazli", "parselli", "projeli",
    "deniz_manzarasi", "doga_manzarasi",
]
OPTIONAL_LISTING_FEATURES = ["yol_cephesi_m"] + BOOL_LISTING_FIELDS
TARGET = "unit_tl_m2"

FEATURE_DOCS = {
    "imar_code": ("kod", "İlan: imar durumu (IMAR_CLASSES sırası)"),
    "kaks": ("oran", "İlan: KAKS / emsal (yoksa 0)"),
    "gabari": ("m", "İlan: gabari (yoksa 0, 'Serbest' = 99)"),
    "log_m2": ("ln(m²)", "İlan: parsel alanı (log)"),
    "tapu_code": ("kod", "İlan: tapu durumu (TAPU_CLASSES sırası)"),
    "ndvi": ("-", "GEE Sentinel-2 SR medyan, NDVI, 30 m, 150 m tampon ortalaması"),
    "ndbi": ("-", "GEE Sentinel-2 SR medyan, NDBI, 30 m, 150 m tampon ortalaması"),
    "mndwi": ("-", "GEE Sentinel-2 SR medyan, MNDWI, 30 m, 150 m tampon ortalaması"),
    "viirs": ("nW/cm²/sr", "GEE VIIRS DNB aylık, gece ışığı, ~460 m"),
    "elevation": ("m", "GEE Copernicus DEM GLO-30, 30 m"),
    "slope": ("derece", "GEE Copernicus DEM GLO-30'dan eğim, 30 m"),
    "built_frac": ("oran", "GEE Dynamic World / ESA WorldCover yapılaşmış alan payı, 500 m tampon"),
    "tree_frac": ("oran", "GEE Dynamic World ağaç örtüsü payı, 500 m tampon"),
    "built_change": ("oran", "GEE GHSL yapılaşma değişimi (2015→2020/2025), 500 m tampon"),
    "d_center": ("m", "OSM: Silivri ilçe merkezine uzaklık"),
    "d_mainroad": ("m", "OSM: primary/secondary/trunk yola uzaklık"),
    "d_highway": ("m", "OSM: motorway (TEM / Kuzey Marmara) yoluna uzaklık"),
    "d_transit": ("m", "OSM: otobüs durağı / tren / metro istasyonuna uzaklık"),
    "d_school": ("m", "OSM: okula uzaklık"),
    "d_hospital": ("m", "OSM: hastane / sağlık ocağına uzaklık"),
    "d_park": ("m", "OSM: park / yeşil alana uzaklık"),
    "d_coast": ("m", "OSM: kıyı çizgisine uzaklık"),
    "yol_cephesi_m": ("m", "İlan: yol cephesi (isteğe bağlı)"),
    **{f: ("0/1", f"İlan: {f.replace('_', ' ')} (Evet = 1, isteğe bağlı)") for f in BOOL_LISTING_FIELDS},
}


def members_text() -> str:
    return ", ".join(m["name"] for m in PROJECT["members"])
