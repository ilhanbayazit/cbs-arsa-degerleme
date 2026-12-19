"""[Üye 2] Merge a dataset's listings with all features into the spatial regression dataset.

Input : data/datasets/<ad>/raw/ilanlar.csv  (private, template format)
Output: data/datasets/<ad>/processed/regression_dataset.csv   (public: no ilan_no / URL / ada-parsel)
        data/datasets/<ad>/processed/value_points.csv / .geojson (+ .gpkg / .shp with geopandas)
        data/datasets/<ad>/raw/regression_dataset_private.csv (with ilan_no + URL, private report annex)

Usage:  python scripts/02_merge_dataset.py [--dataset silivri-300]
"""
from _common import parse

from arsa.features import FeatureStore, is_demo
from arsa.pipeline import PipelineError, build_dataset


def main():
    args = parse(__doc__)
    store = FeatureStore()
    print(f"Katmanlar: {store.dir} {'(DEMO katmanları)' if is_demo() else ''}")
    try:
        build_dataset(args.ds, store)
    except PipelineError as e:
        raise SystemExit(f"HATA:\n{e}")


if __name__ == "__main__":
    main()
