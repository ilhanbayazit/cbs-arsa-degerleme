"""Shared CLI helper: every pipeline script takes --dataset <name> (default: the default dataset)."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arsa import datasets  # noqa: E402


def parse(description: str, extra=None):
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--dataset", help="veri seti adı (data/datasets/<ad>); varsayılan: en son gerçek veri seti, yoksa demo")
    if extra:
        extra(ap)
    args = ap.parse_args()
    datasets.migrate_legacy()
    args.ds = datasets.get(args.dataset)
    print(f"Veri seti: {args.ds.name} ({args.ds.label})")
    return args
