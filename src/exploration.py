"""Reusable helpers for Stage 2: Sentinel-2 dataset exploration."""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask

from .acquisition import band_index, project_geometry

SCL_LABELS = {
    0: "No data",
    1: "Saturated or defective",
    2: "Dark area pixels",
    3: "Cloud shadows",
    4: "Vegetation",
    5: "Not vegetated",
    6: "Water",
    7: "Low probability cloud / Unclassified",
    8: "Cloud medium probability",
    9: "Cloud high probability",
    10: "Thin cirrus",
    11: "Snow or ice",
}


def read_named_band(path: str | Path, band_name: str, masked: bool = False):
    """Read one band by its stored description, not by assumed band order."""
    index = band_index(path, band_name)
    with rasterio.open(path) as dataset:
        return dataset.read(index, masked=masked)


def calculate_band_statistics(
    path: str | Path,
    band_names: tuple[str, ...] | list[str] = ("B2", "B3", "B4", "B8", "B11"),
    percentiles: tuple[float, float] = (2, 98),
    period: str | None = None,
    spatial_mask: np.ndarray | None = None,
) -> pd.DataFrame:
    """Calculate descriptive statistics from stored raster values.

    The function does not apply a reflectance scale factor. Callers must state
    whether values are stored DN or calibrated reflectance in their report.
    """
    low, high = percentiles
    if not (0 <= low < high <= 100):
        raise ValueError("Percentiles harus memenuhi 0 <= low < high <= 100.")

    rows = []
    with rasterio.open(path) as dataset:
        for name in band_names:
            idx = band_index(path, name)
            band_array = dataset.read(idx, masked=True)
            if spatial_mask is not None:
                if spatial_mask.shape != band_array.shape:
                    raise ValueError("spatial_mask harus sama dengan dimensi raster.")
                band_array = np.ma.array(
                    band_array.data,
                    mask=np.ma.getmaskarray(band_array) | ~np.asarray(spatial_mask, dtype=bool),
                )
            values = band_array.compressed().astype("float64")
            if values.size == 0:
                raise ValueError(f"Band {name} tidak memiliki piksel valid.")
            row = {
                "period": period or Path(path).stem,
                "band": name,
                "valid_pixels": int(values.size),
                "min": float(np.min(values)),
                f"p{low:g}": float(np.percentile(values, low)),
                "median": float(np.median(values)),
                "mean": float(np.mean(values)),
                f"p{high:g}": float(np.percentile(values, high)),
                "max": float(np.max(values)),
            }
            rows.append(row)
    return pd.DataFrame(rows)


def calculate_scl_distribution(
    path: str | Path,
    period: str | None = None,
    exclude_values: tuple[int, ...] = (0,),
    spatial_mask: np.ndarray | None = None,
) -> pd.DataFrame:
    """Return SCL category counts and percentages for selected raster pixels."""
    scl = read_named_band(path, "SCL")
    if spatial_mask is not None:
        if spatial_mask.shape != scl.shape:
            raise ValueError("spatial_mask harus sama dengan dimensi raster.")
        selected = scl[np.asarray(spatial_mask, dtype=bool)]
    else:
        selected = scl
    values, counts = np.unique(selected, return_counts=True)
    total = int(sum(count for value, count in zip(values, counts) if int(value) not in exclude_values))
    rows = []
    for value, count in zip(values, counts):
        value_int = int(value)
        if value_int in exclude_values:
            continue
        rows.append({
            "period": period or Path(path).stem,
            "scl_code": value_int,
            "class_name": SCL_LABELS.get(value_int, "Unknown"),
            "pixel_count": int(count),
            "percentage": (100.0 * count / total) if total else 0.0,
        })
    return pd.DataFrame(rows)



def build_aoi_mask(
    path: str | Path,
    aoi_geometry,
    aoi_crs: str = "EPSG:4326",
    all_touched: bool = False,
) -> np.ndarray:
    """Create a boolean mask for AOI pixel centers on a raster grid."""
    with rasterio.open(path) as dataset:
        projected = project_geometry(aoi_geometry, aoi_crs, dataset.crs)
        return geometry_mask(
            [projected.__geo_interface__],
            out_shape=(dataset.height, dataset.width),
            transform=dataset.transform,
            invert=True,
            all_touched=all_touched,
        )


def percentile_stretch(
    band: np.ndarray,
    low: float = 2,
    high: float = 98,
    valid_mask: np.ndarray | None = None,
) -> np.ndarray:
    """Stretch a single band for display only; source array remains unchanged."""
    array = np.asarray(band, dtype="float32")
    valid = np.isfinite(array)
    if valid_mask is not None:
        valid &= np.asarray(valid_mask, dtype=bool)
    if not np.any(valid):
        return np.zeros_like(array, dtype="float32")
    vmin, vmax = np.percentile(array[valid], [low, high])
    if vmax <= vmin:
        return np.zeros_like(array, dtype="float32")
    result = np.clip((array - vmin) / (vmax - vmin), 0, 1)
    result[~valid] = 0
    return result.astype("float32")


def make_composite(
    path: str | Path,
    band_order: tuple[str, str, str] | list[str],
    low: float = 2,
    high: float = 98,
    spatial_mask: np.ndarray | None = None,
) -> np.ndarray:
    """Create a 3-channel display composite using percentile stretch per band."""
    if len(band_order) != 3:
        raise ValueError("Komposit harus berisi tepat tiga band.")
    layers = [read_named_band(path, name).astype("float32") for name in band_order]
    stretched = [
        percentile_stretch(layer, low=low, high=high, valid_mask=spatial_mask)
        for layer in layers
    ]
    composite = np.stack(stretched, axis=-1)
    if spatial_mask is not None:
        composite[~np.asarray(spatial_mask, dtype=bool)] = 0
    return composite
