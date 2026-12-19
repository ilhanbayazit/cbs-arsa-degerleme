"""Named datasets: each listing set has its own folder, dataset, models and uploads.

    data/datasets/<name>/
        meta.json                 label, source, created, demo flag
        raw/                      PRIVATE (git-ignored): imported file, ilanlar.csv with URL / ilan_no
        processed/                public: regression_dataset.csv, value_points.*
        models/                   model versions (vNNN/) + registry.json   (git-ignored)
        uploads/                  listings added from the app             (git-ignored)
        outputs/                  Moran/LISA, SHAP, grid prediction       (git-ignored)

The feature layers (GEE grid + OSM) belong to the study area, not to a dataset,
so all datasets share data/layers/ (or the demo layers until real ones exist).
"""
from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import config as C

ROOT = C.DATA / "datasets"
DEMO_NAME = "demo"


@dataclass(frozen=True)
class Dataset:
    name: str

    @property
    def dir(self) -> Path:
        return ROOT / self.name

    @property
    def raw(self) -> Path:
        return self.dir / "raw"

    @property
    def processed(self) -> Path:
        return self.dir / "processed"

    @property
    def models(self) -> Path:
        return self.dir / "models"

    @property
    def uploads(self) -> Path:
        return self.dir / "uploads"

    @property
    def outputs(self) -> Path:
        return self.dir / "outputs"

    @property
    def regression_csv(self) -> Path:
        return self.processed / "regression_dataset.csv"

    @property
    def listings_csv(self) -> Path:
        return self.raw / "ilanlar.csv"

    @property
    def meta(self) -> dict:
        f = self.dir / "meta.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"label": self.name}

    @property
    def label(self) -> str:
        return self.meta.get("label", self.name)

    @property
    def is_demo(self) -> bool:
        return bool(self.meta.get("demo", self.name == DEMO_NAME))

    def write_meta(self, **kw):
        self.dir.mkdir(parents=True, exist_ok=True)
        meta = {**self.meta, **kw}
        meta.setdefault("created", datetime.now().isoformat(timespec="seconds"))
        (self.dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    def ready(self) -> bool:
        return self.regression_csv.exists()


def slugify(text: str) -> str:
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    s = re.sub(r"[^a-z0-9]+", "-", text.translate(tr).lower()).strip("-")
    return s or "veri-seti"


def list_datasets() -> list[Dataset]:
    """All datasets with a meta.json or listings; real ones first, demo last."""
    if not ROOT.exists():
        return []
    ds = [Dataset(p.name) for p in sorted(ROOT.iterdir()) if p.is_dir() and
          ((p / "meta.json").exists() or (p / "raw" / "ilanlar.csv").exists())]
    return sorted(ds, key=lambda d: (d.is_demo, d.meta.get("created", ""), d.name))


def default_dataset() -> Dataset:
    name = C.PROJECT.get("default_dataset")
    if name and Dataset(name).dir.exists():
        return Dataset(name)
    real = [d for d in list_datasets() if not d.is_demo]
    return real[-1] if real else Dataset(DEMO_NAME)


def get(name: str | None) -> Dataset:
    return Dataset(name) if name else default_dataset()


def migrate_legacy():
    """Move the pre-dataset layout (data/demo/ilanlar_demo.csv, data/processed, models/) into datasets/demo."""
    demo = Dataset(DEMO_NAME)
    old_listings = C.DEMO / "ilanlar_demo.csv"
    if old_listings.exists() and not demo.listings_csv.exists():
        demo.raw.mkdir(parents=True, exist_ok=True)
        shutil.copy2(old_listings, demo.listings_csv)
    if (C.PROCESSED / "regression_dataset.csv").exists() and not demo.regression_csv.exists():
        shutil.copytree(C.PROCESSED, demo.processed, dirs_exist_ok=True)
    if (C.MODELS / "registry.json").exists() and not (demo.models / "registry.json").exists():
        shutil.copytree(C.MODELS, demo.models, dirs_exist_ok=True)
    if C.OUTPUTS.exists() and not demo.outputs.exists():
        shutil.copytree(C.OUTPUTS, demo.outputs, dirs_exist_ok=True)
    if demo.listings_csv.exists() and not (demo.dir / "meta.json").exists():
        n = sum(1 for _ in open(demo.listings_csv, encoding="utf-8")) - 1
        demo.write_meta(label="Demo (sentetik)", demo=True, source="scripts/00_make_demo_data.py", n_listings=n)
