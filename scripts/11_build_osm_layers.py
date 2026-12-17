"""[Üye 2] Download OSM features ONCE (build time) and store them as points for runtime.

The app never calls OSM/Overpass; it only reads data/layers/osm_layers.csv.
Lines (roads, coastline) are densified to points every ~25 m, polygons (parks,
hospitals, schools) become their boundary points + centroid.

Output: data/layers/osm_layers.csv  (layer, lat, lon, name)
Usage:  python scripts/11_build_osm_layers.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from arsa import config as C

PLACE = "Silivri, İstanbul, Türkiye"
CENTER = C.PROJECT["study_area"]["center"]          # Silivri ilçe merkezi (lat, lon)

TAGS = {
    "main_road": {"highway": ["trunk", "primary", "secondary"]},
    "highway": {"highway": ["motorway"]},
    "transit": {"highway": "bus_stop", "railway": ["station", "halt"], "public_transport": "station"},
    "school": {"amenity": ["school", "university", "college"]},
    "hospital": {"amenity": ["hospital", "clinic", "doctors"]},
    "park": {"leisure": ["park", "garden"], "landuse": ["recreation_ground"]},
    "coast": {"natural": "coastline"},
}


def to_points(gdf, step_m=25):
    gdf = gdf.to_crs(C.CRS_PROJ)
    pts = []
    for geom, name in zip(gdf.geometry, gdf.get("name", pd.Series([None] * len(gdf)))):
        if geom is None or geom.is_empty:
            continue
        lines = [geom] if geom.geom_type in ("LineString", "LinearRing") else []
        if geom.geom_type == "MultiLineString":
            lines = list(geom.geoms)
        if geom.geom_type in ("Polygon", "MultiPolygon"):
            polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
            lines = [p.exterior for p in polys]
            pts.append((geom.centroid, name))
        if geom.geom_type == "Point":
            pts.append((geom, name))
        for ln in lines:
            n = max(2, int(ln.length / step_m))
            pts += [(ln.interpolate(i / (n - 1), normalized=True), name) for i in range(n)]
    import geopandas as gpd
    out = gpd.GeoDataFrame({"name": [p[1] for p in pts]}, geometry=[p[0] for p in pts], crs=C.CRS_PROJ).to_crs(C.CRS_GEO)
    return pd.DataFrame({"lat": out.geometry.y, "lon": out.geometry.x, "name": out["name"]})


def main():
    import osmnx as ox  # dev dependency

    area = ox.geocode_to_gdf(PLACE)
    poly = area.geometry.iloc[0].buffer(0.02)   # small buffer so edge parcels see features outside the border
    frames = [pd.DataFrame({"layer": ["center"], "lat": [CENTER[0]], "lon": [CENTER[1]], "name": ["Silivri merkez"]})]
    for layer, tags in TAGS.items():
        try:
            g = ox.features_from_polygon(poly, tags)
        except Exception as e:
            print(f"{layer}: veri yok ({e})")
            continue
        p = to_points(g)
        p.insert(0, "layer", layer)
        frames.append(p)
        print(f"{layer}: {len(g)} obje -> {len(p)} nokta")
    C.LAYERS.mkdir(parents=True, exist_ok=True)
    pd.concat(frames).to_csv(C.LAYERS / "osm_layers.csv", index=False)
    print(f"Kaydedildi: data/layers/osm_layers.csv (OSM indirme tarihi: {pd.Timestamp.today():%Y-%m-%d})")


if __name__ == "__main__":
    main()
