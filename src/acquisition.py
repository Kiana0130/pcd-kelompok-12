"""Reusable helpers for Stage 1: imagery acquisition and metadata inventory.

These functions inspect downloaded raster products and AOI geometry. They do not
download data from Earth Engine: scene acquisition (collection ``COPERNICUS/S2_SR_HARMONIZED``,
export grid 10 m, EPSG:32749) is performed outside the repository and its results are
documented in ``reports/scene_inventory.csv`` and ``data/README.md``.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import rasterio
from rasterio.warp import transform_geom
from shapely.geometry import shape, mapping
from shapely.ops import unary_union


def load_aoi_geojson(path: str | Path):
    """Load and validate GeoJSON geometry; GeoJSON coordinates default to EPSG:4326."""
    path = Path(path)
    with path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    geo_type = payload.get("type")
    if geo_type == "FeatureCollection":
        geometries = [
            shape(feature["geometry"])
            for feature in payload.get("features", [])
            if feature.get("geometry")
        ]
    elif geo_type == "Feature":
        geometries = [shape(payload["geometry"])]
    elif "coordinates" in payload:
        geometries = [shape(payload)]
    else:
        raise ValueError(f"Format GeoJSON tidak dikenali: {geo_type!r}")

    if not geometries:
        raise ValueError("GeoJSON tidak memiliki geometri.")

    geometry = unary_union(geometries)
    if geometry.is_empty or not geometry.is_valid:
        raise ValueError("Geometri AOI kosong atau tidak valid.")
    return geometry


def project_geometry(geometry, source_crs: str, target_crs):
    """Project a Shapely geometry using Rasterio/GDAL coordinate transformation."""
    projected = shape(transform_geom(source_crs, target_crs, mapping(geometry)))
    if projected.is_empty or not projected.is_valid:
        raise ValueError("Geometri AOI tidak valid setelah transformasi CRS.")
    return projected


def inspect_raster(path: str | Path) -> dict[str, Any]:
    """Return key geospatial metadata and tags for a raster."""
    path = Path(path)
    with rasterio.open(path) as dataset:
        return {
            "file": path.name,
            "width": dataset.width,
            "height": dataset.height,
            "band_count": dataset.count,
            "crs": str(dataset.crs) if dataset.crs else None,
            "transform": tuple(dataset.transform),
            "resolution_x": dataset.res[0],
            "resolution_y": dataset.res[1],
            "bounds": tuple(dataset.bounds),
            "dtypes": ", ".join(dataset.dtypes),
            "nodata": dataset.nodata,
            "band_descriptions": dataset.descriptions,
            "scales": dataset.scales,
            "offsets": dataset.offsets,
            "tags": dataset.tags(),
        }


def compare_raster_grids(path_a: str | Path, path_b: str | Path) -> dict[str, bool]:
    """Compare dimensions, CRS, affine transform, resolution, bounds and bands."""
    with rasterio.open(path_a) as first, rasterio.open(path_b) as second:
        return {
            "Dimensi sama": (first.width, first.height) == (second.width, second.height),
            "CRS sama": first.crs == second.crs,
            "Transform sama": first.transform == second.transform,
            "Resolusi sama": first.res == second.res,
            "Bounds sama": first.bounds == second.bounds,
            "Jumlah band sama": first.count == second.count,
            "Deskripsi band sama": first.descriptions == second.descriptions,
        }


def band_index(path: str | Path, band_name: str) -> int:
    """Return 1-based raster band index based on the GeoTIFF band description."""
    with rasterio.open(path) as dataset:
        names = list(dataset.descriptions)
    try:
        return names.index(band_name) + 1
    except ValueError as exc:
        raise ValueError(f"Band {band_name!r} tidak ditemukan. Band tersedia: {names}") from exc
