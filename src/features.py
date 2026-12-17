"""Stage 5: physical area change, object geometry, GLCM texture, Freeman chain code, Fourier descriptors, and shoreline shift."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from rasterio.transform import Affine
from rasterio.warp import transform_geom
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree
from skimage.feature import graycomatrix, graycoprops
from skimage.measure import label, regionprops

from .segmentation import (
    CLASS_COASTAL_SEA,
    CLASS_INLAND_WATER,
    CLASS_LAND,
    MASK_NODATA,
)

CHANGE_STABLE_LAND = 0
CHANGE_STABLE_WATER = 1
CHANGE_LAND_TO_WATER = 2
CHANGE_WATER_TO_LAND = 3

# Freeman 8-direction chain code lookup in (d_row, d_col) image coordinates:
# 0=East, 1=NE, 2=North, 3=NW, 4=West, 5=SW, 6=South, 7=SE.
FREEMAN_STEP_TO_CODE: dict[tuple[int, int], int] = {
    (0, 1): 0,
    (-1, 1): 1,
    (-1, 0): 2,
    (-1, -1): 3,
    (0, -1): 4,
    (1, -1): 5,
    (1, 0): 6,
    (1, 1): 7,
}
FREEMAN_CODE_TO_STEP: dict[int, tuple[int, int]] = {
    code: step for step, code in FREEMAN_STEP_TO_CODE.items()
}

# Clockwise 8-neighbour order used by Moore boundary tracing: N, NE, E, SE, S, SW, W, NW.
_MOORE_OFFSETS: tuple[tuple[int, int], ...] = (
    (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1),
)
_MOORE_STEP_TO_DIR: dict[tuple[int, int], int] = {
    step: idx for idx, step in enumerate(_MOORE_OFFSETS)
}


def pixel_area_from_transform(transform: Affine | Sequence[float]) -> tuple[float, float, float]:
    """Return (pixel_width_m, pixel_height_m, pixel_area_m2) from a projected affine transform."""
    aff = transform if isinstance(transform, Affine) else Affine(*transform[:6])
    width_m = float(abs(aff.a))
    height_m = float(abs(aff.e))
    if width_m <= 0 or height_m <= 0:
        raise ValueError("Ukuran piksel pada transform harus bernilai positif.")
    return width_m, height_m, width_m * height_m


def compute_area_summary(
    class_map: np.ndarray,
    valid_mask: np.ndarray,
    transform: Affine | Sequence[float],
    year: int,
) -> dict[str, Any]:
    """Summarize physical areas (m2, ha) per class on valid pixels."""
    _, _, px_area_m2 = pixel_area_from_transform(transform)
    valid = np.asarray(valid_mask, dtype=bool) & (class_map != MASK_NODATA)
    n_valid = int(np.sum(valid))
    if n_valid == 0:
        raise ValueError(f"Tidak ada piksel valid untuk ringkasan luas tahun {year}.")

    land_px = int(np.sum(valid & (class_map == CLASS_LAND)))
    sea_px = int(np.sum(valid & (class_map == CLASS_COASTAL_SEA)))
    inland_px = int(np.sum(valid & (class_map == CLASS_INLAND_WATER)))
    water_px = sea_px + inland_px
    ha_per_px = px_area_m2 / 10000.0

    return {
        "year": int(year),
        "valid_pixels": n_valid,
        "valid_area_ha": n_valid * ha_per_px,
        "land_pixels": land_px,
        "land_area_m2": land_px * px_area_m2,
        "land_area_ha": land_px * ha_per_px,
        "land_pct": 100.0 * land_px / n_valid,
        "coastal_sea_pixels": sea_px,
        "coastal_sea_area_m2": sea_px * px_area_m2,
        "coastal_sea_area_ha": sea_px * ha_per_px,
        "coastal_sea_pct": 100.0 * sea_px / n_valid,
        "inland_water_pixels": inland_px,
        "inland_water_area_m2": inland_px * px_area_m2,
        "inland_water_area_ha": inland_px * ha_per_px,
        "inland_water_pct": 100.0 * inland_px / n_valid,
        "total_water_pixels": water_px,
        "total_water_area_m2": water_px * px_area_m2,
        "total_water_area_ha": water_px * ha_per_px,
        "total_water_pct": 100.0 * water_px / n_valid,
    }


def compute_temporal_change(
    class_map_2017: np.ndarray,
    valid_2017: np.ndarray,
    class_map_2026: np.ndarray,
    valid_2026: np.ndarray,
    transform: Affine | Sequence[float],
) -> dict[str, Any]:
    """Compute land-water transitions between 2017 and 2026 on common valid pixels only."""
    if class_map_2017.shape != class_map_2026.shape:
        raise ValueError("Dimensi class_map 2017 dan 2026 harus sama.")

    _, _, px_area_m2 = pixel_area_from_transform(transform)
    ha_per_px = px_area_m2 / 10000.0

    common_valid = (
        np.asarray(valid_2017, dtype=bool)
        & np.asarray(valid_2026, dtype=bool)
        & (class_map_2017 != MASK_NODATA)
        & (class_map_2026 != MASK_NODATA)
    )
    n_common = int(np.sum(common_valid))
    if n_common == 0:
        raise ValueError("Tidak ada piksel valid bersama antara 2017 dan 2026.")

    water_17 = (class_map_2017 == CLASS_COASTAL_SEA) | (class_map_2017 == CLASS_INLAND_WATER)
    water_26 = (class_map_2026 == CLASS_COASTAL_SEA) | (class_map_2026 == CLASS_INLAND_WATER)
    sea_17 = class_map_2017 == CLASS_COASTAL_SEA
    sea_26 = class_map_2026 == CLASS_COASTAL_SEA

    stable_land = common_valid & ~water_17 & ~water_26
    stable_water = common_valid & water_17 & water_26
    land_to_water = common_valid & ~water_17 & water_26
    water_to_land = common_valid & water_17 & ~water_26

    land_to_sea = common_valid & ~water_17 & sea_26
    sea_to_land = common_valid & sea_17 & ~water_26

    transition_map = np.full(class_map_2017.shape, MASK_NODATA, dtype=np.uint8)
    transition_map[stable_land] = CHANGE_STABLE_LAND
    transition_map[stable_water] = CHANGE_STABLE_WATER
    transition_map[land_to_water] = CHANGE_LAND_TO_WATER
    transition_map[water_to_land] = CHANGE_WATER_TO_LAND

    counts = {
        "stable_land": int(np.sum(stable_land)),
        "stable_water": int(np.sum(stable_water)),
        "land_to_water": int(np.sum(land_to_water)),
        "water_to_land": int(np.sum(water_to_land)),
        "land_to_coastal_sea": int(np.sum(land_to_sea)),
        "coastal_sea_to_land": int(np.sum(sea_to_land)),
    }

    rows = []
    labels_id = {
        "stable_land": "Daratan tetap",
        "stable_water": "Perairan tetap",
        "land_to_water": "Daratan -> Perairan (indikasi genangan/abrasi)",
        "water_to_land": "Perairan -> Daratan (indikasi akresi/surut/reklamasi)",
        "land_to_coastal_sea": "Daratan -> Laut utama",
        "coastal_sea_to_land": "Laut utama -> Daratan",
    }
    for key, px in counts.items():
        rows.append(
            {
                "transition": key,
                "description": labels_id[key],
                "pixels": px,
                "area_m2": px * px_area_m2,
                "area_ha": px * ha_per_px,
                "pct_common_valid": 100.0 * px / n_common,
            }
        )

    net_land_px = counts["water_to_land"] - counts["land_to_water"]
    net_coastal_px = counts["coastal_sea_to_land"] - counts["land_to_coastal_sea"]
    return {
        "transition_map": transition_map,
        "common_valid_mask": common_valid,
        "common_valid_pixels": n_common,
        "common_valid_area_ha": n_common * ha_per_px,
        "land_to_water_ha": counts["land_to_water"] * ha_per_px,
        "water_to_land_ha": counts["water_to_land"] * ha_per_px,
        "net_land_change_ha": net_land_px * ha_per_px,
        "land_to_coastal_sea_ha": counts["land_to_coastal_sea"] * ha_per_px,
        "coastal_sea_to_land_ha": counts["coastal_sea_to_land"] * ha_per_px,
        "net_coastal_land_change_ha": net_coastal_px * ha_per_px,
        "summary_table": pd.DataFrame(rows),
    }


def extract_object_features(
    class_map: np.ndarray,
    valid_mask: np.ndarray,
    transform: Affine | Sequence[float],
    indices_dict: Mapping[str, np.ndarray] | None = None,
    bands_dict: Mapping[str, np.ndarray] | None = None,
    min_pixels: int = 25,
    year: int | None = None,
) -> pd.DataFrame:
    """Extract geometric and spectral attributes per connected object in physical units."""
    aff = transform if isinstance(transform, Affine) else Affine(*transform[:6])
    width_m, height_m, px_area_m2 = pixel_area_from_transform(aff)
    px_scale = 0.5 * (width_m + height_m)
    valid = np.asarray(valid_mask, dtype=bool) & (class_map != MASK_NODATA)

    class_names = {
        CLASS_LAND: "land",
        CLASS_COASTAL_SEA: "coastal_sea",
        CLASS_INLAND_WATER: "inland_water",
    }

    rows: list[dict[str, Any]] = []
    for cls_id, cls_name in class_names.items():
        cls_mask = valid & (class_map == cls_id)
        if not np.any(cls_mask):
            continue
        labeled = label(cls_mask, connectivity=2)
        for prop in regionprops(labeled):
            if prop.area < int(min_pixels):
                continue

            area_px = int(prop.area)
            area_m2 = area_px * px_area_m2
            area_ha = area_m2 / 10000.0
            perim_m = float(prop.perimeter) * px_scale
            compactness = (
                (4.0 * np.pi * area_m2) / (perim_m ** 2) if perim_m > 1e-9 else np.nan
            )
            major_m = float(prop.axis_major_length) * px_scale
            minor_m = float(prop.axis_minor_length) * px_scale
            aspect_ratio = major_m / minor_m if minor_m > 1e-9 else np.nan
            cent_r, cent_c = prop.centroid
            cent_x, cent_y = aff @ (cent_c + 0.5, cent_r + 0.5)

            row: dict[str, Any] = {
                "class_id": cls_id,
                "class_name": cls_name,
                "object_id": int(prop.label),
                "pixel_count": area_px,
                "area_m2": area_m2,
                "area_ha": area_ha,
                "perimeter_m": perim_m,
                "compactness": float(compactness) if np.isfinite(compactness) else np.nan,
                "eccentricity": float(prop.eccentricity),
                "solidity": float(prop.solidity),
                "major_axis_m": major_m,
                "minor_axis_m": minor_m,
                "aspect_ratio": float(aspect_ratio) if np.isfinite(aspect_ratio) else np.nan,
                "orientation_deg": float(np.degrees(prop.orientation)),
                "centroid_x_m": float(cent_x),
                "centroid_y_m": float(cent_y),
            }
            if year is not None:
                row["year"] = int(year)

            obj_slice = prop.slice
            obj_local_mask = labeled[obj_slice] == prop.label

            if indices_dict:
                for idx_name, idx_arr in indices_dict.items():
                    vals = idx_arr[obj_slice][obj_local_mask]
                    vals = vals[np.isfinite(vals)]
                    key = idx_name.lower()
                    row[f"mean_{key}"] = float(np.mean(vals)) if vals.size else np.nan
                    row[f"std_{key}"] = float(np.std(vals)) if vals.size else np.nan

            if bands_dict:
                for band_name, band_arr in bands_dict.items():
                    vals = band_arr[obj_slice][obj_local_mask]
                    vals = vals[np.isfinite(vals)]
                    row[f"mean_{band_name.lower()}"] = float(np.mean(vals)) if vals.size else np.nan

            rows.append(row)

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(["class_id", "area_m2"], ascending=[True, False]).reset_index(drop=True)
    return df


def quantize_to_levels(
    image: np.ndarray,
    valid_mask: np.ndarray | None = None,
    levels: int = 16,
    vmin: float | None = None,
    vmax: float | None = None,
) -> np.ndarray:
    """Linearly quantize continuous raster values into integer gray levels [0, levels - 1]."""
    if levels < 2:
        raise ValueError("levels kuantisasi GLCM harus >= 2.")

    arr = np.asarray(image, dtype=np.float64)
    mask = np.isfinite(arr)
    if valid_mask is not None:
        mask &= np.asarray(valid_mask, dtype=bool)
    if not np.any(mask):
        raise ValueError("Tidak ada piksel valid untuk kuantisasi GLCM.")

    lo = float(np.min(arr[mask])) if vmin is None else float(vmin)
    hi = float(np.max(arr[mask])) if vmax is None else float(vmax)
    out = np.zeros(arr.shape, dtype=np.int32)
    if hi <= lo:
        return out

    scaled = (arr[mask] - lo) / (hi - lo)
    quantized = np.clip(np.floor(scaled * (levels - 1e-9)), 0, levels - 1).astype(np.int32)
    out[mask] = quantized
    return out


def compute_glcm_from_scratch(
    quantized_image: np.ndarray,
    distances: Sequence[int] = (1,),
    angles: Sequence[float] = (0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0),
    levels: int = 16,
    symmetric: bool = True,
    normed: bool = True,
    valid_mask: np.ndarray | None = None,
) -> np.ndarray:
    """Compute 4D Gray-Level Co-occurrence Matrix from definition using NumPy."""
    q = np.asarray(quantized_image, dtype=np.int32)
    if q.ndim != 2:
        raise ValueError("quantized_image harus array 2D.")
    if levels < 2:
        raise ValueError("levels harus >= 2.")
    if np.any(q < 0) or np.any(q >= levels):
        raise ValueError(f"Nilai quantized_image harus berada pada [0, {levels - 1}].")

    rows, cols = q.shape
    mask = np.ones_like(q, dtype=bool) if valid_mask is None else np.asarray(valid_mask, dtype=bool)
    glcm = np.zeros((levels, levels, len(distances), len(angles)), dtype=np.float64)

    for d_idx, dist in enumerate(distances):
        if dist < 1:
            raise ValueError("Jarak GLCM harus >= 1.")
        for a_idx, angle in enumerate(angles):
            dr = int(round(np.sin(float(angle)) * dist))
            dc = int(round(np.cos(float(angle)) * dist))

            r0_s, r0_e = max(0, -dr), rows - max(0, dr)
            c0_s, c0_e = max(0, -dc), cols - max(0, dc)
            if r0_e <= r0_s or c0_e <= c0_s:
                continue

            r1_s, r1_e = r0_s + dr, r0_e + dr
            c1_s, c1_e = c0_s + dc, c0_e + dc

            src_vals = q[r0_s:r0_e, c0_s:c0_e]
            dst_vals = q[r1_s:r1_e, c1_s:c1_e]

            if valid_mask is not None:
                pair_valid = mask[r0_s:r0_e, c0_s:c0_e] & mask[r1_s:r1_e, c1_s:c1_e]
                src_flat = src_vals[pair_valid].ravel()
                dst_flat = dst_vals[pair_valid].ravel()
            else:
                src_flat = src_vals.ravel()
                dst_flat = dst_vals.ravel()

            if src_flat.size == 0:
                continue

            counts = np.bincount(src_flat * levels + dst_flat, minlength=levels * levels)
            mat = counts.reshape((levels, levels)).astype(np.float64)
            if symmetric:
                mat = mat + mat.T
            if normed:
                total = float(mat.sum())
                if total > 0.0:
                    mat = mat / total
            glcm[:, :, d_idx, a_idx] = mat

    return glcm


def glcm_properties_from_scratch(glcm: np.ndarray) -> dict[str, np.ndarray]:
    """Compute Haralick texture properties directly from normalized 4D GLCM."""
    p = np.asarray(glcm, dtype=np.float64)
    if p.ndim != 4 or p.shape[0] != p.shape[1]:
        raise ValueError("glcm harus berbentuk (levels, levels, n_distances, n_angles).")

    levels = p.shape[0]
    totals = p.sum(axis=(0, 1), keepdims=True)
    p = np.where(totals > 0.0, p / np.where(totals > 0.0, totals, 1.0), 0.0)

    i_idx, j_idx = np.ogrid[0:levels, 0:levels]
    i_idx = i_idx[:, :, None, None]
    j_idx = j_idx[:, :, None, None]
    diff = i_idx - j_idx

    contrast = np.sum(p * (diff ** 2), axis=(0, 1))
    dissimilarity = np.sum(p * np.abs(diff), axis=(0, 1))
    homogeneity = np.sum(p / (1.0 + diff ** 2), axis=(0, 1))
    asm = np.sum(p ** 2, axis=(0, 1))
    energy = np.sqrt(asm)

    mu_i = np.sum(i_idx * p, axis=(0, 1), keepdims=True)
    mu_j = np.sum(j_idx * p, axis=(0, 1), keepdims=True)
    sigma_i = np.sqrt(np.sum(((i_idx - mu_i) ** 2) * p, axis=(0, 1), keepdims=True))
    sigma_j = np.sqrt(np.sum(((j_idx - mu_j) ** 2) * p, axis=(0, 1), keepdims=True))
    denom = sigma_i * sigma_j
    cov = np.sum((i_idx - mu_i) * (j_idx - mu_j) * p, axis=(0, 1), keepdims=True)
    corr = np.where(denom > 1e-12, cov / np.where(denom > 1e-12, denom, 1.0), 1.0)[0, 0]

    return {
        "contrast": contrast,
        "dissimilarity": dissimilarity,
        "homogeneity": homogeneity,
        "ASM": asm,
        "energy": energy,
        "correlation": corr,
    }


def validate_glcm_against_library(
    quantized_image: np.ndarray,
    distances: Sequence[int] = (1,),
    angles: Sequence[float] = (0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0),
    levels: int = 16,
) -> dict[str, Any]:
    """Verify from-scratch GLCM matrix and Haralick properties against scikit-image."""
    glcm_scratch = compute_glcm_from_scratch(
        quantized_image,
        distances=distances,
        angles=angles,
        levels=levels,
        symmetric=True,
        normed=True,
    )
    glcm_lib = graycomatrix(
        np.asarray(quantized_image, dtype=np.int32),
        distances=distances,
        angles=angles,
        levels=levels,
        symmetric=True,
        normed=True,
    )
    props_scratch = glcm_properties_from_scratch(glcm_scratch)

    prop_diffs: dict[str, float] = {}
    for prop_name, val_scratch in props_scratch.items():
        val_lib = graycoprops(glcm_lib, prop_name)
        prop_diffs[f"max_diff_{prop_name}"] = float(np.max(np.abs(val_scratch - val_lib)))

    return {
        "max_matrix_abs_diff": float(np.max(np.abs(glcm_scratch - glcm_lib))),
        **prop_diffs,
    }


def extract_class_glcm_features(
    index_array: np.ndarray,
    class_map: np.ndarray,
    valid_mask: np.ndarray,
    levels: int = 16,
    distances: Sequence[int] = (1,),
    angles: Sequence[float] = (0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0),
    year: int | None = None,
) -> pd.DataFrame:
    """Compute direction-averaged GLCM Haralick texture features per semantic class."""
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(index_array) & (class_map != MASK_NODATA)
    quantized = quantize_to_levels(index_array, valid_mask=valid, levels=levels, vmin=-1.0, vmax=1.0)

    class_names = {
        CLASS_LAND: "land",
        CLASS_COASTAL_SEA: "coastal_sea",
        CLASS_INLAND_WATER: "inland_water",
    }
    rows: list[dict[str, Any]] = []
    for cls_id, cls_name in class_names.items():
        cls_mask = valid & (class_map == cls_id)
        if int(np.sum(cls_mask)) < 4:
            continue
        glcm = compute_glcm_from_scratch(
            quantized,
            distances=distances,
            angles=angles,
            levels=levels,
            symmetric=True,
            normed=True,
            valid_mask=cls_mask,
        )
        props = glcm_properties_from_scratch(glcm)
        row: dict[str, Any] = {
            "class_id": cls_id,
            "class_name": cls_name,
            "levels": int(levels),
            "pixel_count": int(np.sum(cls_mask)),
        }
        if year is not None:
            row["year"] = int(year)
        for name, values in props.items():
            row[name.lower()] = float(np.mean(values))
        rows.append(row)
    return pd.DataFrame(rows)


def run_glcm_levels_sensitivity(
    index_array: np.ndarray,
    class_map: np.ndarray,
    valid_mask: np.ndarray,
    levels_list: Sequence[int] = (8, 16, 32, 64),
    year: int | None = None,
) -> pd.DataFrame:
    """Evaluate how GLCM quantization levels affect per-class texture features."""
    frames = [
        extract_class_glcm_features(
            index_array=index_array,
            class_map=class_map,
            valid_mask=valid_mask,
            levels=int(lvl),
            year=year,
        )
        for lvl in levels_list
    ]
    non_empty = [f for f in frames if not f.empty]
    return pd.concat(non_empty, ignore_index=True) if non_empty else pd.DataFrame()


def run_glcm_distance_angle_sensitivity(
    index_array: np.ndarray,
    class_map: np.ndarray,
    valid_mask: np.ndarray,
    levels: int = 16,
    distances: Sequence[int] = (1, 2, 3),
    angles: Sequence[float] = (0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0),
    year: int | None = None,
) -> pd.DataFrame:
    """Measure GLCM texture sensitivity to pixel distance and direction (angle).

    Per class, features are computed for the direction-averaged GLCM at each distance and
    for each single angle at distance 1. Demonstrates that the ordering of classes by
    homogeneity/contrast is preserved across distances and angles.
    """
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(index_array) & (class_map != MASK_NODATA)
    quantized = quantize_to_levels(index_array, valid_mask=valid, levels=levels, vmin=-1.0, vmax=1.0)
    class_names = {CLASS_LAND: "land", CLASS_COASTAL_SEA: "coastal_sea", CLASS_INLAND_WATER: "inland_water"}

    def _row(cls_id: int, cls_name: str, distance: int, angle_label: str, ang) -> dict[str, Any]:
        glcm = compute_glcm_from_scratch(
            quantized, distances=(int(distance),), angles=ang, levels=levels,
            symmetric=True, normed=True, valid_mask=valid & (class_map == cls_id),
        )
        props = glcm_properties_from_scratch(glcm)
        row: dict[str, Any] = {
            "class_name": cls_name,
            "distance_px": int(distance),
            "angle_label": angle_label,
        }
        if year is not None:
            row["year"] = int(year)
        for name, values in props.items():
            row[name.lower()] = float(np.mean(values))
        return row

    rows: list[dict[str, Any]] = []
    for cls_id, cls_name in class_names.items():
        cls_mask = valid & (class_map == cls_id)
        if int(np.sum(cls_mask)) < 4:
            continue
        for distance in distances:
            rows.append(_row(cls_id, cls_name, int(distance), "rata-rata_4_arah", angles))
        for ang in angles:
            label = f"{int(round(np.degrees(ang)))}_derajat"
            rows.append(_row(cls_id, cls_name, 1, label, (ang,)))
    return pd.DataFrame(rows)


def _moore_trace_boundary(mask: np.ndarray) -> np.ndarray:
    """Trace the outer boundary of an 8-connected foreground region (Moore-neighbor tracing).

    The trace starts at the topmost-leftmost foreground pixel and walks clockwise around
    the outer boundary, returning the ordered foreground boundary pixels ``(row, col)``.
    Interior holes are not traced. The walk ends (Jacob's stopping criterion) when a
    ``(pixel, backtrack direction)`` state repeats.
    """
    rows, cols = np.nonzero(mask)
    if rows.size == 0:
        return np.empty((0, 2), dtype=np.int32)
    order = np.lexsort((cols, rows))
    start = (int(rows[order[0]]), int(cols[order[0]]))
    height, width = mask.shape

    def foreground(r: int, c: int) -> bool:
        return 0 <= r < height and 0 <= c < width and bool(mask[r, c])

    path = [start]
    cur = start
    back_dir = 6  # west neighbor of the topmost-leftmost pixel is outside/background
    seen = {(cur, back_dir)}
    while True:
        nxt = None
        for k in range(1, 9):
            d = (back_dir + k) % 8
            r = cur[0] + _MOORE_OFFSETS[d][0]
            c = cur[1] + _MOORE_OFFSETS[d][1]
            if foreground(r, c):
                nxt = (r, c)
                prev_d = (d - 1) % 8
                break
        if nxt is None:
            break  # isolated single pixel
        back = (cur[0] + _MOORE_OFFSETS[prev_d][0], cur[1] + _MOORE_OFFSETS[prev_d][1])
        step = (back[0] - nxt[0], back[1] - nxt[1])
        back_dir = _MOORE_STEP_TO_DIR[step]
        cur = nxt
        if (cur, back_dir) in seen:
            break
        seen.add((cur, back_dir))
        path.append(cur)
    return np.asarray(path, dtype=np.int32)


def _fill_interior_nodata_class(class_map: np.ndarray, valid_mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Fill invalid pixels inside the AOI hull with the nearest valid class label.

    The AOI footprint is recovered as the convex hull of the valid pixels (the AOI is a
    rectangle, rotated only slightly by the map projection). Invalid pixels inside that hull
    (e.g. SCL-7 unclassified patches) inherit the class of the nearest valid pixel so the
    shoreline contour is not broken by data gaps; pixels outside the hull stay invalid.
    """
    from scipy.ndimage import distance_transform_edt
    from skimage.morphology import convex_hull_image

    valid = np.asarray(valid_mask, dtype=bool)
    hull = convex_hull_image(valid)
    interior = hull & ~valid
    if not np.any(interior):
        return np.asarray(class_map, dtype=np.int16).copy(), hull

    _, (nearest_r, nearest_c) = distance_transform_edt(~valid, return_indices=True)
    filled = np.asarray(class_map, dtype=np.int16).copy()
    filled[interior] = filled[nearest_r[interior], nearest_c[interior]]
    return filled, hull


def extract_primary_shoreline_pixels(
    coastal_sea_mask: np.ndarray,
    valid_mask: np.ndarray,
) -> np.ndarray:
    """Extract the ordered outer shoreline contour of the main coastal-sea body.

    The shoreline is the outer boundary of the largest 8-connected ``coastal_sea``
    component, traced with Moore-neighbor tracing on the pixel grid (8-connected steps).
    Nodata gaps enclosed inside the AOI (e.g. SCL-7 unclassified patches) are filled with
    the nearest valid class before tracing, so the contour does not break at data gaps.
    Boundary pixels along the AOI cut edge (no valid non-sea neighbour) are removed,
    leaving the shoreline segment inside the AOI (open curve with ends at the AOI edge).
    """
    valid = np.asarray(valid_mask, dtype=bool)
    raw_sea = np.asarray(coastal_sea_mask, dtype=bool) & valid
    if not np.any(raw_sea):
        raise ValueError("Mask laut utama kosong; tidak dapat mengekstrak garis pantai.")

    class_like = np.where(raw_sea, 1, 0).astype(np.int16)
    filled, hull = _fill_interior_nodata_class(class_like, valid)
    sea = filled == 1

    labeled = label(sea, connectivity=2)
    counts = np.bincount(labeled.ravel())
    largest_lbl = int(np.argmax(counts[1:]) + 1)
    main_sea = labeled == largest_lbl

    height, width = sea.shape
    padded = np.pad(main_sea, 1, mode="edge")
    loop = _moore_trace_boundary(padded) - 1
    if loop.shape[0] < 3:
        raise ValueError("Tidak ditemukan kontur garis pantai laut utama yang memadai.")

    # Keep only boundary pixels that actually touch valid non-sea (land/inland water):
    # the AOI rectangle cuts through the sea, so boundary pixels along the AOI cut edge
    # (no valid non-sea neighbour) are not shoreline.
    in_bounds = (
        (loop[:, 0] >= 0) & (loop[:, 0] < height)
        & (loop[:, 1] >= 0) & (loop[:, 1] < width)
    )
    non_sea_valid = hull & ~sea
    touches_non_sea = binary_dilation(non_sea_valid, structure=np.ones((3, 3), dtype=bool), border_value=0)
    is_coast = in_bounds.copy()
    is_coast[in_bounds] = touches_non_sea[loop[in_bounds, 0], loop[in_bounds, 1]]
    if not np.any(is_coast):
        raise ValueError("Tidak ditemukan piksel garis pantai antara laut utama dan daratan valid.")

    if np.all(is_coast):
        return loop

    # Rotate the closed loop to start at a non-shoreline pixel, then pick the longest
    # contiguous shoreline run (consecutive pixels stay 8-connected inside a run).
    start_idx = int(np.argmin(is_coast))  # first non-shoreline pixel
    keep_rot = np.roll(is_coast, -start_idx)
    loop_rot = np.roll(loop, -start_idx, axis=0)
    d = np.diff(np.concatenate([[0], keep_rot.astype(int), [0]]))
    starts = np.where(d == 1)[0]
    ends = np.where(d == -1)[0]
    best = max(zip(starts, ends), key=lambda se: se[1] - se[0])
    shore = loop_rot[best[0]:best[1]]
    if shore.shape[0] < 2:
        raise ValueError("Segmen garis pantai di dalam AOI terlalu pendek.")
    return shore.astype(np.int32)


def freeman_chain_code_from_scratch(
    ordered_rc: np.ndarray,
    pixel_size_m: float = 10.0,
) -> dict[str, Any]:
    """Encode an ordered 8-connected pixel path into 8-direction Freeman chain code."""
    rc = np.asarray(ordered_rc, dtype=np.int32)
    if rc.ndim != 2 or rc.shape[1] != 2 or rc.shape[0] < 2:
        raise ValueError("ordered_rc harus berbentuk (N, 2) dengan N >= 2.")

    deltas = np.diff(rc, axis=0)
    codes = np.empty(deltas.shape[0], dtype=np.int32)
    for i, (dr, dc) in enumerate(deltas):
        step = (int(dr), int(dc))
        if step not in FREEMAN_STEP_TO_CODE:
            raise ValueError(f"Langkah piksel ke-{i} bukan tetangga 8-arah yang valid: {step}.")
        codes[i] = FREEMAN_STEP_TO_CODE[step]

    diff_code = (codes[1:] - codes[:-1]) % 8 if codes.size >= 2 else np.array([], dtype=np.int32)
    hist = np.bincount(codes, minlength=8)
    even_steps = int(np.sum((codes % 2) == 0))
    odd_steps = int(np.sum((codes % 2) == 1))
    length_px = even_steps * 1.0 + odd_steps * float(np.sqrt(2.0))
    length_m = length_px * float(pixel_size_m)

    return {
        "start_rc": (int(rc[0, 0]), int(rc[0, 1])),
        "chain_code": codes,
        "differential_code": diff_code,
        "direction_histogram": hist,
        "n_steps": int(codes.size),
        "even_steps": even_steps,
        "odd_steps": odd_steps,
        "length_px": float(length_px),
        "length_m": float(length_m),
        "length_km": float(length_m / 1000.0),
    }


def reconstruct_coords_from_chain_code(
    start_rc: tuple[int, int] | Sequence[int],
    chain_code: Sequence[int] | np.ndarray,
) -> np.ndarray:
    """Reconstruct (row, col) coordinates from start_rc and Freeman 8-direction chain code."""
    r, c = int(start_rc[0]), int(start_rc[1])
    coords = [(r, c)]
    for code in np.asarray(chain_code, dtype=np.int32):
        code_int = int(code)
        if code_int not in FREEMAN_CODE_TO_STEP:
            raise ValueError(f"Kode rantai Freeman tidak valid: {code_int}")
        dr, dc = FREEMAN_CODE_TO_STEP[code_int]
        r += dr
        c += dc
        coords.append((r, c))
    return np.asarray(coords, dtype=np.int32)


def pixel_coords_to_map_coords(
    rc_coords: np.ndarray,
    transform: Affine | Sequence[float],
) -> np.ndarray:
    """Convert pixel center (row, col) coordinates to projected (easting, northing) meters."""
    rc = np.asarray(rc_coords, dtype=np.float64)
    if rc.ndim != 2 or rc.shape[1] != 2:
        raise ValueError("rc_coords harus berbentuk (N, 2).")
    aff = transform if isinstance(transform, Affine) else Affine(*transform[:6])
    rows = rc[:, 0] + 0.5
    cols = rc[:, 1] + 0.5
    xs = aff.a * cols + aff.b * rows + aff.c
    ys = aff.d * cols + aff.e * rows + aff.f
    return np.column_stack([xs, ys])


def _resample_polyline_uniform(xy_coords: np.ndarray, num_samples: int, closed: bool = False) -> np.ndarray:
    """Resample a polyline at uniform arc-length intervals.

    If ``closed`` is True the polyline is treated as a closed loop: the first point is
    appended to close the curve and ``num_samples`` points are sampled per period
    (``endpoint=False``) so the Fourier transform sees a periodic signal.
    """
    pts = np.asarray(xy_coords, dtype=np.float64)
    if pts.shape[0] < 2:
        raise ValueError("Kontur membutuhkan minimal 2 titik untuk resampling.")
    if closed and not np.allclose(pts[0], pts[-1]):
        pts = np.vstack([pts, pts[0]])
    seg_lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum_len = np.concatenate([[0.0], np.cumsum(seg_lens)])
    total_len = float(cum_len[-1])
    if total_len <= 0.0:
        return np.repeat(pts[:1], num_samples, axis=0)
    target_s = np.linspace(0.0, total_len, int(num_samples), endpoint=not closed)
    xs = np.interp(target_s, cum_len, pts[:, 0])
    ys = np.interp(target_s, cum_len, pts[:, 1])
    return np.column_stack([xs, ys])


def fourier_descriptors_from_scratch(
    xy_coords: np.ndarray,
    num_samples: int = 256,
    num_harmonics: int = 32,
    closed: bool = True,
) -> dict[str, Any]:
    """Compute complex contour Fourier descriptors from explicit DFT definition.

    By default the polyline is closed (first point re-appended) so the sampled complex
    signal z(u) is periodic and the DFT has no endpoint discontinuity; pass ``closed=False``
    to analyse an open curve as-is.
    """
    if num_samples < 8:
        raise ValueError("num_samples minimal 8.")
    resampled = _resample_polyline_uniform(xy_coords, num_samples=int(num_samples), closed=closed)
    z = resampled[:, 0] + 1j * resampled[:, 1]

    n = z.size
    k = np.arange(n, dtype=np.float64)[None, :]
    u = np.arange(n, dtype=np.float64)[:, None]
    dft_matrix = np.exp(-2j * np.pi * u * k / n)
    coeffs = dft_matrix @ z

    fft_ref = np.fft.fft(z)
    fft_max_abs_diff = float(np.max(np.abs(coeffs - fft_ref)))
    fft_rel_diff = fft_max_abs_diff / max(float(np.max(np.abs(fft_ref))), 1.0)

    mags = np.abs(coeffs)
    scale_ref = float(mags[1]) if mags[1] > 1e-12 else float(np.max(mags[1:]))
    max_h = min(int(num_harmonics), n // 2)
    harmonics = np.arange(1, max_h + 1, dtype=np.int32)
    norm_pos = mags[1 : max_h + 1] / scale_ref if scale_ref > 0 else np.zeros(max_h)
    norm_neg = mags[-1 : -max_h - 1 : -1] / scale_ref if scale_ref > 0 else np.zeros(max_h)
    normalized_descriptors = 0.5 * (norm_pos + norm_neg)

    ac_energy = float(np.sum(mags[1:] ** 2))
    low_k = min(8, max_h)
    low_energy = float(np.sum(mags[1 : low_k + 1] ** 2) + np.sum(mags[-low_k:] ** 2))
    low_freq_energy_ratio = low_energy / ac_energy if ac_energy > 0 else 1.0

    return {
        "resampled_xy": resampled,
        "coefficients": coeffs,
        "fft_max_abs_diff": fft_max_abs_diff,
        "fft_rel_diff": fft_rel_diff,
        "harmonic_indices": harmonics,
        "normalized_descriptors": normalized_descriptors,
        "low_freq_energy_ratio": float(low_freq_energy_ratio),
        "scale_reference": float(scale_ref),
    }


def reconstruct_from_fourier_descriptors(
    coefficients: np.ndarray,
    n_harmonics: int,
) -> np.ndarray:
    """Reconstruct contour (x, y) using DC term and lowest n_harmonics via explicit IDFT."""
    coeffs = np.asarray(coefficients, dtype=np.complex128)
    n = coeffs.size
    if n_harmonics < 0:
        raise ValueError("n_harmonics tidak boleh negatif.")

    truncated = np.zeros_like(coeffs)
    truncated[0] = coeffs[0]
    k_max = min(int(n_harmonics), n // 2)
    if k_max > 0:
        truncated[1 : k_max + 1] = coeffs[1 : k_max + 1]
        truncated[-k_max:] = coeffs[-k_max:]

    u = np.arange(n, dtype=np.float64)[None, :]
    k = np.arange(n, dtype=np.float64)[:, None]
    idft_matrix = np.exp(2j * np.pi * k * u / n) / n
    z_rec = idft_matrix @ truncated
    return np.column_stack([z_rec.real, z_rec.imag])


def run_fourier_parameter_sensitivity(
    xy_coords: np.ndarray,
    harmonic_list: Sequence[int] = (4, 8, 16, 32, 64),
    sample_list: Sequence[int] = (128, 256, 512),
) -> pd.DataFrame:
    """Measure Fourier descriptor reconstruction error versus sample count and harmonic count.

    Reconstruction error is the RMS distance between the original uniform-resampled
    closed contour and the inverse DFT truncated to the first ``K`` harmonics.
    """
    rows = []
    for n_samples in sample_list:
        max_h = max(harmonic_list)
        fd = fourier_descriptors_from_scratch(
            xy_coords, num_samples=int(n_samples), num_harmonics=int(max_h), closed=True
        )
        original = fd["resampled_xy"]
        for k in harmonic_list:
            rec = reconstruct_from_fourier_descriptors(fd["coefficients"], n_harmonics=int(k))
            err = np.linalg.norm(rec - original, axis=1)
            rows.append({
                "num_samples": int(n_samples),
                "harmonics": int(k),
                "rmse_m": float(np.sqrt(np.mean(err ** 2))),
                "max_error_m": float(np.max(err)),
                "low_freq_energy_ratio": float(fd["low_freq_energy_ratio"]),
                "fft_rel_diff": float(fd["fft_rel_diff"]),
            })
    return pd.DataFrame(rows)


def run_transect_spacing_sensitivity(
    coastal_sea_2017: np.ndarray,
    valid_2017: np.ndarray,
    coastal_sea_2026: np.ndarray,
    valid_2026: np.ndarray,
    transform: Affine | Sequence[float],
    spacings_m: Sequence[float] = (50.0, 100.0, 200.0),
) -> pd.DataFrame:
    """Measure how transect sampling interval affects per-zone median East-West shift."""
    rows = []
    for spacing in spacings_m:
        tr_df, tr_sum = measure_east_west_transects(
            coastal_sea_2017, valid_2017, coastal_sea_2026, valid_2026, transform, spacing_m=float(spacing)
        )
        if tr_df.empty:
            continue
        zs = tr_sum["zone_summary"].set_index("zone")["median"]
        rows.append({
            "spacing_m": float(spacing),
            "n_transects": int(tr_sum["n_transects"]),
            "median_semua_m": float(tr_df["shift_east_m"].median()),
            "median_Utara_m": float(zs.get("Utara", np.nan)) if "Utara" in zs else np.nan,
            "median_Tengah_m": float(zs.get("Tengah", np.nan)) if "Tengah" in zs else np.nan,
            "median_Selatan_m": float(zs.get("Selatan", np.nan)) if "Selatan" in zs else np.nan,
        })
    return pd.DataFrame(rows)


def save_shoreline_geojson(
    xy_coords: np.ndarray,
    crs: Any,
    output_path: str | Path,
    properties: Mapping[str, Any] | None = None,
) -> Path:
    """Save shoreline LineString to RFC 7946 GeoJSON (reprojected to EPSG:4326)."""
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    geom_src = {"type": "LineString", "coordinates": np.asarray(xy_coords, dtype=float).tolist()}
    geom_wgs84 = transform_geom(str(crs), "EPSG:4326", geom_src)

    props = dict(properties or {})
    props.setdefault("source_crs", str(crs))
    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": props,
                "geometry": geom_wgs84,
            }
        ],
    }
    with out_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    return out_path


def measure_shoreline_signed_distance(
    xy_2017: np.ndarray,
    xy_2026: np.ndarray,
    coastal_sea_2026: np.ndarray,
    valid_2026: np.ndarray,
    transform: Affine | Sequence[float],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Measure signed Euclidean distance (m) from 2017 shoreline points to 2026 shoreline.

    Negative values indicate 2017 shoreline points now fall inside 2026 coastal sea (retreat);
    positive values indicate points now lie on the land/non-sea side (advance).
    """
    pts_17 = np.asarray(xy_2017, dtype=np.float64)
    pts_26 = np.asarray(xy_2026, dtype=np.float64)
    if pts_17.size == 0 or pts_26.size == 0:
        raise ValueError("Garis pantai 2017 dan 2026 tidak boleh kosong.")

    aff = transform if isinstance(transform, Affine) else Affine(*transform[:6])
    inv_aff = ~aff
    cols_f, rows_f = inv_aff @ (pts_17[:, 0], pts_17[:, 1])
    rows_i = np.floor(rows_f).astype(np.int32)
    cols_i = np.floor(cols_f).astype(np.int32)

    height, width = coastal_sea_2026.shape
    in_bounds = (rows_i >= 0) & (rows_i < height) & (cols_i >= 0) & (cols_i < width)
    is_valid_26 = np.zeros(pts_17.shape[0], dtype=bool)
    is_valid_26[in_bounds] = valid_2026[rows_i[in_bounds], cols_i[in_bounds]]

    if not np.any(is_valid_26):
        raise ValueError("Tidak ada titik garis pantai 2017 yang jatuh pada piksel valid 2026.")

    valid_pts_17 = pts_17[is_valid_26]
    valid_r = rows_i[is_valid_26]
    valid_c = cols_i[is_valid_26]

    tree = cKDTree(pts_26)
    dists_m, _ = tree.query(valid_pts_17)

    in_sea_26 = coastal_sea_2026[valid_r, valid_c]
    signed_m = np.where(in_sea_26, -dists_m, dists_m)

    df = pd.DataFrame(
        {
            "easting_m": valid_pts_17[:, 0],
            "northing_m": valid_pts_17[:, 1],
            "nearest_distance_m": dists_m,
            "signed_distance_m": signed_m,
            "status": np.where(in_sea_26, "retreat_or_inundated", "advance_or_stable"),
        }
    )

    retreat_vals = -signed_m[signed_m < 0]
    advance_vals = signed_m[signed_m > 0]
    summary = {
        "n_points": int(df.shape[0]),
        "mean_signed_m": float(np.mean(signed_m)),
        "median_signed_m": float(np.median(signed_m)),
        "std_signed_m": float(np.std(signed_m)),
        "p10_m": float(np.percentile(signed_m, 10)),
        "p90_m": float(np.percentile(signed_m, 90)),
        "mean_abs_distance_m": float(np.mean(dists_m)),
        "max_retreat_m": float(np.max(retreat_vals)) if retreat_vals.size else 0.0,
        "max_advance_m": float(np.max(advance_vals)) if advance_vals.size else 0.0,
        "retreat_pct": 100.0 * float(np.mean(signed_m < 0)),
        "advance_pct": 100.0 * float(np.mean(signed_m > 0)),
    }
    return df, summary


def measure_east_west_transects(
    coastal_sea_2017: np.ndarray,
    valid_2017: np.ndarray,
    coastal_sea_2026: np.ndarray,
    valid_2026: np.ndarray,
    transform: Affine | Sequence[float],
    spacing_m: float = 100.0,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Measure East-West coastal sea boundary shift along Northing transects.

    Because the Timbulsloko sea lies to the West and land to the East, a positive
    shift_east_m (X_2026 - X_2017 > 0) indicates landward shoreline retreat.
    """
    if spacing_m <= 0:
        raise ValueError("spacing_m harus bernilai positif.")

    aff = transform if isinstance(transform, Affine) else Affine(*transform[:6])
    width_m, height_m, _ = pixel_area_from_transform(aff)
    row_step = max(1, int(round(float(spacing_m) / height_m)))
    height, width = coastal_sea_2017.shape

    def _row_sea_land_edge_x(sea_row: np.ndarray, valid_row: np.ndarray, row_idx: int) -> float | None:
        # Look for rightmost contiguous sea boundary adjacent to valid non-sea.
        sea_cols = np.where(sea_row & valid_row)[0]
        if sea_cols.size == 0:
            return None
        non_sea_valid_cols = np.where(valid_row & ~sea_row)[0]
        if non_sea_valid_cols.size == 0:
            return None
        # Find sea pixels immediately left of valid non-sea pixels, or max sea col before land.
        first_land = int(non_sea_valid_cols[0])
        sea_before_land = sea_cols[sea_cols < first_land]
        if sea_before_land.size == 0:
            # If land starts at col 0, check sea pixels bordering non-sea.
            boundary_candidates = [
                int(c) for c in sea_cols if (c + 1 < width and valid_row[c + 1] and not sea_row[c + 1])
            ]
            if not boundary_candidates:
                return None
            edge_col = float(max(boundary_candidates))
        else:
            edge_col = float(sea_before_land[-1])
        x_m, _ = aff @ (edge_col + 0.5, float(row_idx) + 0.5)
        return float(x_m)

    records: list[dict[str, Any]] = []
    for row_idx in range(0, height, row_step):
        x17 = _row_sea_land_edge_x(coastal_sea_2017[row_idx], valid_2017[row_idx], row_idx)
        x26 = _row_sea_land_edge_x(coastal_sea_2026[row_idx], valid_2026[row_idx], row_idx)
        if x17 is None or x26 is None:
            continue
        _, y_m = aff @ (0.5, float(row_idx) + 0.5)
        shift_east = x26 - x17
        records.append(
            {
                "row": int(row_idx),
                "northing_m": float(y_m),
                "easting_2017_m": float(x17),
                "easting_2026_m": float(x26),
                "shift_east_m": float(shift_east),
                "direction": "mundur_ke_timur" if shift_east > 0 else ("maju_ke_barat" if shift_east < 0 else "tetap"),
            }
        )

    df = pd.DataFrame(records)
    if df.empty:
        return df, {"n_transects": 0, "zone_summary": pd.DataFrame()}

    y_min = float(df["northing_m"].min())
    y_max = float(df["northing_m"].max())
    span = y_max - y_min
    if span > 0:
        t1 = y_min + span / 3.0
        t2 = y_min + 2.0 * span / 3.0
        df["zone"] = np.where(
            df["northing_m"] >= t2,
            "Utara",
            np.where(df["northing_m"] >= t1, "Tengah", "Selatan"),
        )
    else:
        df["zone"] = "Utara"

    zone_summary = (
        df.groupby("zone", observed=False)["shift_east_m"]
        .agg(["count", "mean", "median", "std", "min", "max"])
        .reset_index()
    )
    summary = {
        "n_transects": int(df.shape[0]),
        "mean_shift_east_m": float(df["shift_east_m"].mean()),
        "median_shift_east_m": float(df["shift_east_m"].median()),
        "max_retreat_east_m": float(df["shift_east_m"].max()),
        "max_advance_west_m": float(-df["shift_east_m"].min()),
        "retreat_transects_pct": 100.0 * float((df["shift_east_m"] > 0).mean()),
        "zone_summary": zone_summary,
    }
    return df, summary


def save_transects_geojson(
    transects_df: pd.DataFrame,
    crs: Any,
    output_path: str | Path,
) -> Path:
    """Save East-West shoreline shift transects as RFC 7946 GeoJSON LineStrings."""
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    features = []
    for _, row in transects_df.iterrows():
        x1 = float(row["easting_2017_m"])
        x2 = float(row["easting_2026_m"])
        y = float(row["northing_m"])
        geom_wgs84 = transform_geom(
            str(crs),
            "EPSG:4326",
            {"type": "LineString", "coordinates": [[x1, y], [x2, y]]},
        )
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "row": int(row["row"]),
                    "northing_m": y,
                    "easting_2017_m": x1,
                    "easting_2026_m": x2,
                    "shift_east_m": float(row["shift_east_m"]),
                    "zone": str(row.get("zone", "")),
                    "direction": str(row.get("direction", "")),
                    "source_crs": str(crs),
                },
                "geometry": geom_wgs84,
            }
        )

    payload = {"type": "FeatureCollection", "features": features}
    with out_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    return out_path
