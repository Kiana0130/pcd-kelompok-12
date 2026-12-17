"""Stage 4: water indices, segmentation, sensitivity checks, and component labeling."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
import rasterio
from scipy.ndimage import binary_erosion, binary_fill_holes, uniform_filter
from skimage.filters import sobel, threshold_otsu
from skimage.measure import label
from skimage.morphology import closing, disk, opening

from .exploration import read_named_band
from .preprocessing import REFLECTANCE_NODATA

INDEX_NODATA = -9999.0
MASK_NODATA = 255

CLASS_LAND = 0
CLASS_COASTAL_SEA = 1
CLASS_INLAND_WATER = 2

DEFAULT_SEGMENTATION_CONFIG: dict[str, Any] = {
    "primary_index": "MNDWI",  # indeks air terbaik (Otsu jauh lebih stabil dari NDWI pada tambak)
    "otsu_nbins": 256,          # histogram 256 bin (~rentang nilai float32 MNDWI [-1,1])
    "sauvola_window_size": 51,  # ~510 m pada grid 10 m: harus lebih lebar dari satu petak tambak
    "sauvola_k": 0.2,           # nilai baku Sauvola (Sauvola & Pietikainen, 2000)
    "sauvola_r": 0.5,           # separuh rentang dinamis [0,1] setelah MNDWI dipetakan ke [0,1]
    "open_radius": 1,           # uji sensitivitas morfologi: radius 1 sudah cukup hapus speckle
    "close_radius": 1,
    "min_water_pixels": 25,     # objek < 0,25 ha (2500 m2) dianggap derau
    "min_land_pixels": 25,
    "sea_edges": ("west", "north"),  # laut Jawa terbuka berada di sisi barat & utara AOI
    "connectivity": 2,
    "random_seed": 42,
}

_REQUIRED_BANDS = ("B2", "B3", "B4", "B8", "B11")


def load_preprocessed_scene(
    reflectance_path: str | Path,
    valid_mask_path: str | Path,
    bands: Sequence[str] = _REQUIRED_BANDS,
) -> dict[str, Any]:
    """Load preprocessed reflectance bands and valid mask while preserving metadata."""
    reflectance_path = Path(reflectance_path)
    valid_mask_path = Path(valid_mask_path)
    if not reflectance_path.exists():
        raise FileNotFoundError(f"Raster reflektansi tidak ditemukan: {reflectance_path}")
    if not valid_mask_path.exists():
        raise FileNotFoundError(f"Raster valid mask tidak ditemukan: {valid_mask_path}")

    with rasterio.open(reflectance_path) as ref_ds:
        profile = ref_ds.profile.copy()
        crs = ref_ds.crs
        transform = ref_ds.transform
        res = ref_ds.res
        shape = (ref_ds.height, ref_ds.width)

    with rasterio.open(valid_mask_path) as mask_ds:
        if (mask_ds.height, mask_ds.width) != shape:
            raise ValueError(
                f"Dimensi valid_mask {(mask_ds.height, mask_ds.width)} "
                f"tidak sama dengan raster reflektansi {shape}."
            )
        if mask_ds.crs != crs or mask_ds.transform != transform:
            raise ValueError("CRS atau transform valid_mask tidak sama dengan raster reflektansi.")
        raw_valid = mask_ds.read(1) > 0

    band_arrays: dict[str, np.ndarray] = {}
    finite_valid = raw_valid.copy()
    for name in bands:
        arr = read_named_band(reflectance_path, name).astype(np.float32)
        finite_valid &= np.isfinite(arr) & ~np.isclose(arr, REFLECTANCE_NODATA)
        band_arrays[name] = arr

    return {
        "bands": band_arrays,
        "valid_mask": finite_valid,
        "profile": profile,
        "crs": crs,
        "transform": transform,
        "res": res,
    }


def save_singleband_geotiff(
    path: str | Path,
    array: np.ndarray,
    reference_profile: Mapping[str, Any],
    dtype: str,
    nodata: float | int,
    band_description: str,
    tags: Mapping[str, str] | None = None,
) -> Path:
    """Write a single-band GeoTIFF with deflate compression and geospatial metadata."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    profile = dict(reference_profile)
    for key in ("blockxsize", "blockysize", "tiled"):
        profile.pop(key, None)
    profile.update(
        driver="GTiff",
        count=1,
        dtype=dtype,
        nodata=nodata,
        compress="deflate",
    )

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(np.asarray(array, dtype=dtype), 1)
        dst.set_band_description(1, band_description)
        if tags:
            dst.update_tags(**{str(k): str(v) for k, v in tags.items()})
    return output_path


def compute_normalized_difference(
    band_a: np.ndarray,
    band_b: np.ndarray,
    valid_mask: np.ndarray,
) -> np.ndarray:
    """Safely compute (band_a - band_b) / (band_a + band_b) on valid pixels."""
    a = np.asarray(band_a, dtype=np.float32)
    b = np.asarray(band_b, dtype=np.float32)
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(a) & np.isfinite(b)

    denom = a + b
    safe = valid & (np.abs(denom) >= 1e-6)
    out = np.full(a.shape, np.nan, dtype=np.float32)
    out[safe] = np.clip((a[safe] - b[safe]) / denom[safe], -1.0, 1.0)
    return out


def compute_water_indices(
    bands: Mapping[str, np.ndarray],
    valid_mask: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute NDWI, MNDWI, and NDVI from Sentinel-2 reflectance bands."""
    for required in ("B3", "B4", "B8", "B11"):
        if required not in bands:
            raise ValueError(f"Band {required!r} diperlukan untuk menghitung indeks spektral.")

    return {
        "NDWI": compute_normalized_difference(bands["B3"], bands["B8"], valid_mask),
        "MNDWI": compute_normalized_difference(bands["B3"], bands["B11"], valid_mask),
        "NDVI": compute_normalized_difference(bands["B8"], bands["B4"], valid_mask),
    }


def otsu_threshold_from_scratch(
    values: np.ndarray,
    valid_mask: np.ndarray | None = None,
    nbins: int = 256,
) -> dict[str, Any]:
    """Compute Otsu global threshold from scratch by maximizing between-class variance."""
    if nbins < 2:
        raise ValueError("nbins harus >= 2.")

    arr = np.asarray(values, dtype=np.float64)
    mask = np.isfinite(arr)
    if valid_mask is not None:
        mask &= np.asarray(valid_mask, dtype=bool)

    valid_vals = arr[mask]
    if valid_vals.size == 0:
        raise ValueError("Tidak ada piksel valid untuk menghitung ambang Otsu.")

    vmin = float(np.min(valid_vals))
    vmax = float(np.max(valid_vals))
    if np.isclose(vmin, vmax):
        return {
            "threshold": vmin,
            "max_between_class_variance": 0.0,
            "nbins": int(nbins),
            "valid_pixel_count": int(valid_vals.size),
            "bin_centers": np.array([vmin], dtype=np.float64),
            "histogram": np.array([valid_vals.size], dtype=np.int64),
            "variance_curve": np.array([0.0], dtype=np.float64),
        }

    hist, bin_edges = np.histogram(valid_vals, bins=nbins)
    bin_centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    hist_f = hist.astype(np.float64)
    total = float(hist_f.sum())
    probs = hist_f / total

    omega0 = np.cumsum(probs[:-1])
    omega1 = 1.0 - omega0

    mu_k = np.cumsum(probs[:-1] * bin_centers[:-1])
    mu_total = float(np.sum(probs * bin_centers))

    denom = omega0 * omega1
    variance_between = np.zeros(nbins - 1, dtype=np.float64)
    nonzero = denom > 0.0
    variance_between[nonzero] = ((mu_total * omega0[nonzero] - mu_k[nonzero]) ** 2) / denom[nonzero]

    best_idx = int(np.argmax(variance_between))
    variance_curve = np.zeros(nbins, dtype=np.float64)
    variance_curve[:-1] = variance_between

    return {
        "threshold": float(bin_centers[best_idx]),
        "max_between_class_variance": float(variance_between[best_idx]),
        "nbins": int(nbins),
        "valid_pixel_count": int(valid_vals.size),
        "bin_centers": bin_centers,
        "histogram": hist,
        "variance_curve": variance_curve,
    }


def validate_otsu_against_library(
    values: np.ndarray,
    valid_mask: np.ndarray | None = None,
    nbins: int = 256,
) -> dict[str, float]:
    """Validate from-scratch Otsu threshold and resulting mask against scikit-image."""
    arr = np.asarray(values, dtype=np.float64)
    mask = np.isfinite(arr)
    if valid_mask is not None:
        mask &= np.asarray(valid_mask, dtype=bool)
    valid_vals = arr[mask]
    if valid_vals.size == 0:
        raise ValueError("Tidak ada piksel valid untuk validasi Otsu.")

    scratch_res = otsu_threshold_from_scratch(arr, valid_mask=mask, nbins=nbins)
    t_scratch = float(scratch_res["threshold"])
    t_skimage = float(threshold_otsu(valid_vals, nbins=nbins))

    mask_scratch = valid_vals > t_scratch
    mask_skimage = valid_vals > t_skimage
    agreement = 100.0 * float(np.mean(mask_scratch == mask_skimage))
    union = int(np.sum(mask_scratch | mask_skimage))
    iou = float(np.sum(mask_scratch & mask_skimage) / union) if union > 0 else 1.0

    return {
        "threshold_scratch": t_scratch,
        "threshold_skimage": t_skimage,
        "abs_diff": abs(t_scratch - t_skimage),
        "mask_agreement_pct": agreement,
        "mask_iou": iou,
    }


def segment_global_threshold(
    index_array: np.ndarray,
    valid_mask: np.ndarray,
    threshold: float,
) -> np.ndarray:
    """Segment water pixels where index > threshold within valid_mask."""
    arr = np.asarray(index_array, dtype=np.float32)
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(arr)
    return valid & (arr > float(threshold))


def segment_local_adaptive_sauvola(
    index_array: np.ndarray,
    valid_mask: np.ndarray,
    window_size: int = 51,
    k: float = 0.2,
    r: float = 0.5,
) -> tuple[np.ndarray, np.ndarray]:
    """Segment water locally using Sauvola adaptive thresholding with nodata normalization.

    Index values in [-1, 1] are mapped to inverted [0, 1] space so water (high index)
    corresponds to dark values below the local Sauvola threshold.
    Parameter default mengikuti rumus asli Sauvola & Pietikainen (2000):
    ``window_size=51`` (~510 m pada grid 10 m, lebih lebar dari satu petak tambak agar
    statistik lokal tidak didominasi satu objek), ``k=0.2`` (nilai baku), dan ``r=0.5``
    (separuh rentang dinamis indeks [0,1]). Sensitivitasnya diuji oleh
    ``run_sauvola_parameter_sensitivity``.
    """
    if window_size < 3 or window_size % 2 == 0:
        raise ValueError("window_size Sauvola harus bilangan ganjil >= 3.")
    if r <= 0:
        raise ValueError("Parameter r Sauvola harus bernilai positif.")

    arr = np.asarray(index_array, dtype=np.float64)
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(arr)

    inv = np.where(valid, 1.0 - np.clip((arr + 1.0) / 2.0, 0.0, 1.0), 0.0)
    valid_f = valid.astype(np.float64)

    w_sum = uniform_filter(valid_f, size=window_size, mode="reflect")
    sum_inv = uniform_filter(inv, size=window_size, mode="reflect")
    sum_inv2 = uniform_filter(inv * inv, size=window_size, mode="reflect")

    has_support = valid & (w_sum > 1e-12)
    mean_inv = np.zeros_like(inv)
    mean_inv[has_support] = sum_inv[has_support] / w_sum[has_support]

    var_inv = np.zeros_like(inv)
    var_inv[has_support] = np.maximum(
        sum_inv2[has_support] / w_sum[has_support] - mean_inv[has_support] ** 2,
        0.0,
    )
    std_inv = np.sqrt(var_inv)

    t_inv = mean_inv * (1.0 + float(k) * (std_inv / float(r) - 1.0))
    t_index = np.full(arr.shape, np.nan, dtype=np.float32)
    t_index[has_support] = (1.0 - 2.0 * t_inv[has_support]).astype(np.float32)

    water_mask = has_support & (inv < t_inv)
    return water_mask, t_index


def compare_segmentation_methods(
    mask_a: np.ndarray,
    mask_b: np.ndarray,
    valid_mask: np.ndarray,
    pixel_area_m2: float = 100.0,
    name_a: str = "otsu",
    name_b: str = "sauvola",
) -> dict[str, Any]:
    """Compare two binary water masks quantitatively on identical valid pixels."""
    valid = np.asarray(valid_mask, dtype=bool)
    n_valid = int(np.sum(valid))
    if n_valid == 0:
        raise ValueError("Tidak ada piksel valid untuk membandingkan metode segmentasi.")

    a = np.asarray(mask_a, dtype=bool) & valid
    b = np.asarray(mask_b, dtype=bool) & valid

    both_water = int(np.sum(a & b))
    both_land = int(np.sum((~a & valid) & (~b & valid)))
    only_a_water = int(np.sum(a & ~b))
    only_b_water = int(np.sum(~a & b))

    a_water = both_water + only_a_water
    b_water = both_water + only_b_water
    union = both_water + only_a_water + only_b_water

    agreement_pct = 100.0 * (both_water + both_land) / n_valid
    iou = both_water / union if union > 0 else 1.0
    denom_f1 = 2 * both_water + only_a_water + only_b_water
    dice_f1 = (2 * both_water) / denom_f1 if denom_f1 > 0 else 1.0

    p_o = (both_water + both_land) / n_valid
    p_e = (a_water / n_valid) * (b_water / n_valid) + (
        (n_valid - a_water) / n_valid
    ) * ((n_valid - b_water) / n_valid)
    cohen_kappa = (p_o - p_e) / (1.0 - p_e) if abs(1.0 - p_e) > 1e-12 else 1.0

    ha_per_px = float(pixel_area_m2) / 10000.0
    return {
        "method_a": name_a,
        "method_b": name_b,
        "valid_pixels": n_valid,
        f"{name_a}_water_pixels": a_water,
        f"{name_b}_water_pixels": b_water,
        f"{name_a}_water_ha": a_water * ha_per_px,
        f"{name_b}_water_ha": b_water * ha_per_px,
        "both_water": both_water,
        "both_land": both_land,
        f"only_{name_a}_water": only_a_water,
        f"only_{name_b}_water": only_b_water,
        "agreement_pct": float(agreement_pct),
        "iou": float(iou),
        "dice_f1": float(dice_f1),
        "cohen_kappa": float(cohen_kappa),
    }


def _remove_small_connected(mask: np.ndarray, min_pixels: int, connectivity: int = 2) -> np.ndarray:
    """Remove connected True regions smaller than min_pixels without deprecated APIs."""
    if min_pixels <= 1 or not np.any(mask):
        return mask.copy()
    labeled = label(mask, connectivity=connectivity)
    counts = np.bincount(labeled.ravel())
    keep = counts >= int(min_pixels)
    keep[0] = False
    return keep[labeled]


def clean_water_mask(
    water_mask: np.ndarray,
    valid_mask: np.ndarray,
    open_radius: int = 1,
    close_radius: int = 1,
    min_water_pixels: int = 25,
    min_land_pixels: int = 25,
) -> dict[str, Any]:
    """Apply morphological opening/closing and small-component removal inside valid_mask."""
    if open_radius < 0 or close_radius < 0:
        raise ValueError("Radius morfologi tidak boleh negatif.")

    valid = np.asarray(valid_mask, dtype=bool)
    initial = np.asarray(water_mask, dtype=bool) & valid
    cleaned = initial.copy()

    if open_radius > 0:
        cleaned = opening(cleaned, footprint=disk(int(open_radius))) & valid
    if close_radius > 0:
        cleaned = closing(cleaned, footprint=disk(int(close_radius))) & valid

    cleaned = _remove_small_connected(cleaned, min_water_pixels, connectivity=2) & valid

    if min_land_pixels > 1:
        land_inside = valid & ~cleaned
        land_cleaned = _remove_small_connected(land_inside, min_land_pixels, connectivity=2)
        filled_holes = land_inside & ~land_cleaned
        cleaned = (cleaned | filled_holes) & valid

    _, comp_before = label(initial, connectivity=2, return_num=True)
    _, comp_after = label(cleaned, connectivity=2, return_num=True)
    return {
        "cleaned_mask": cleaned,
        "pixels_before": int(np.sum(initial)),
        "pixels_after": int(np.sum(cleaned)),
        "pixels_changed": int(np.sum(initial != cleaned)),
        "components_before": int(comp_before),
        "components_after": int(comp_after),
    }


def run_threshold_sensitivity(
    index_array: np.ndarray,
    valid_mask: np.ndarray,
    base_threshold: float,
    offsets: Sequence[float] = (-0.10, -0.05, 0.0, 0.05, 0.10),
    pixel_area_m2: float = 100.0,
) -> pd.DataFrame:
    """Measure how water area and IoU vary when shifting threshold around base_threshold."""
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(index_array)
    n_valid = int(np.sum(valid))
    if n_valid == 0:
        raise ValueError("Tidak ada piksel valid untuk uji sensitivitas ambang.")

    base_mask = segment_global_threshold(index_array, valid, base_threshold)
    base_pixels = int(np.sum(base_mask))
    ha_per_px = float(pixel_area_m2) / 10000.0

    rows = []
    for offset in offsets:
        thr = float(base_threshold) + float(offset)
        cur_mask = segment_global_threshold(index_array, valid, thr)
        cur_pixels = int(np.sum(cur_mask))
        union = int(np.sum(base_mask | cur_mask))
        iou_vs_base = float(np.sum(base_mask & cur_mask) / union) if union > 0 else 1.0
        rows.append(
            {
                "offset": float(offset),
                "threshold": thr,
                "water_pixels": cur_pixels,
                "water_ha": cur_pixels * ha_per_px,
                "water_pct_valid": 100.0 * cur_pixels / n_valid,
                "delta_ha_vs_base": (cur_pixels - base_pixels) * ha_per_px,
                "iou_vs_base": iou_vs_base,
            }
        )
    return pd.DataFrame(rows)


def run_morphology_sensitivity(
    water_mask: np.ndarray,
    valid_mask: np.ndarray,
    radii: Sequence[int] = (0, 1, 2, 3),
    min_object_pixels: int = 25,
    pixel_area_m2: float = 100.0,
) -> pd.DataFrame:
    """Measure effect of morphological disk radius on water area and component count."""
    ha_per_px = float(pixel_area_m2) / 10000.0
    rows = []
    for radius in radii:
        res = clean_water_mask(
            water_mask=water_mask,
            valid_mask=valid_mask,
            open_radius=int(radius),
            close_radius=int(radius),
            min_water_pixels=min_object_pixels,
            min_land_pixels=min_object_pixels,
        )
        rows.append(
            {
                "radius": int(radius),
                "water_pixels": res["pixels_after"],
                "water_ha": res["pixels_after"] * ha_per_px,
                "pixels_changed": res["pixels_changed"],
                "components_after": res["components_after"],
            }
        )
    return pd.DataFrame(rows)


def run_otsu_nbins_sensitivity(
    index_array: np.ndarray,
    valid_mask: np.ndarray,
    nbins_list: Sequence[int] = (64, 128, 256, 512),
    reference_nbins: int = 256,
    pixel_area_m2: float = 100.0,
) -> pd.DataFrame:
    """Measure how Otsu threshold and water area vary with histogram bin count.

    The histogram uses ``nbins`` equal-width bins; with bimodal MNDWI the threshold is
    expected to be stable across bin counts (differences only from bin rounding).
    """
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(index_array)
    if not np.any(valid):
        raise ValueError("Tidak ada piksel valid untuk uji sensitivitas nbins Otsu.")
    ha_per_px = float(pixel_area_m2) / 10000.0
    ref = otsu_threshold_from_scratch(index_array, valid_mask=valid, nbins=int(reference_nbins))
    ref_mask = segment_global_threshold(index_array, valid, ref["threshold"])
    rows = []
    for nbins in nbins_list:
        res = otsu_threshold_from_scratch(index_array, valid_mask=valid, nbins=int(nbins))
        mask = segment_global_threshold(index_array, valid, res["threshold"])
        inter = int(np.sum(mask & ref_mask))
        union = int(np.sum(mask | ref_mask))
        rows.append({
            "nbins": int(nbins),
            "threshold": float(res["threshold"]),
            "delta_threshold_vs_ref": float(res["threshold"] - ref["threshold"]),
            "water_pixels": int(np.sum(mask)),
            "water_ha": int(np.sum(mask)) * ha_per_px,
            "agreement_vs_ref_pct": 100.0 * float(np.mean(mask[valid] == ref_mask[valid])),
            "iou_vs_ref": inter / union if union > 0 else 1.0,
        })
    return pd.DataFrame(rows)


def run_min_object_pixels_sensitivity(
    water_mask: np.ndarray,
    valid_mask: np.ndarray,
    min_pixels_list: Sequence[int] = (0, 5, 10, 25, 50),
    open_radius: int = 1,
    close_radius: int = 1,
    pixel_area_m2: float = 100.0,
) -> pd.DataFrame:
    """Measure effect of the minimum object/land size threshold on water area and components."""
    ha_per_px = float(pixel_area_m2) / 10000.0
    rows = []
    for min_px in min_pixels_list:
        res = clean_water_mask(
            water_mask=water_mask,
            valid_mask=valid_mask,
            open_radius=int(open_radius),
            close_radius=int(close_radius),
            min_water_pixels=int(min_px),
            min_land_pixels=int(min_px),
        )
        rows.append({
            "min_object_pixels": int(min_px),
            "min_object_ha": int(min_px) * ha_per_px,
            "water_pixels": res["pixels_after"],
            "water_ha": res["pixels_after"] * ha_per_px,
            "pixels_changed": res["pixels_changed"],
            "components_after": res["components_after"],
        })
    return pd.DataFrame(rows)


def run_sauvola_parameter_sensitivity(
    index_array: np.ndarray,
    valid_mask: np.ndarray,
    reference_mask: np.ndarray,
    window_sizes: Sequence[int] = (31, 51, 71, 101),
    k_values: Sequence[float] = (0.1, 0.2, 0.3),
    r: float = 0.5,
    pixel_area_m2: float = 100.0,
) -> pd.DataFrame:
    """Measure Sauvola sensitivity to ``window_size`` and ``k`` against the Otsu reference mask."""
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(index_array)
    ref = np.asarray(reference_mask, dtype=bool)
    ha_per_px = float(pixel_area_m2) / 10000.0
    rows = []
    for window_size in window_sizes:
        for k in k_values:
            mask, _ = segment_local_adaptive_sauvola(
                index_array, valid_mask=valid, window_size=int(window_size), k=float(k), r=float(r)
            )
            inter = int(np.sum(mask & ref))
            union = int(np.sum(mask | ref))
            rows.append(
                {
                    "window_size": int(window_size),
                    "k": float(k),
                    "r": float(r),
                    "water_pixels": int(np.sum(mask)),
                    "water_ha": int(np.sum(mask)) * ha_per_px,
                    "agreement_pct": 100.0 * float(np.mean(mask[valid] == ref[valid])),
                    "iou_vs_otsu": inter / union if union > 0 else 1.0,
                }
            )
    return pd.DataFrame(rows)


def _collect_edge_labels(
    labeled: np.ndarray,
    aoi_interior: np.ndarray,
    edge: str,
    rim_width: int = 2,
) -> set[int]:
    """Collect non-zero component labels touching the outer rim of aoi_interior on one side."""
    key = edge.lower()
    if key not in ("west", "east", "north", "south"):
        raise ValueError(f"Sisi AOI tidak dikenal: {edge!r}. Pilih dari west/east/north/south.")

    rows, cols = aoi_interior.shape
    found: set[int] = set()
    if key in ("west", "east"):
        for r in range(rows):
            valid_cols = np.flatnonzero(aoi_interior[r])
            if valid_cols.size == 0:
                continue
            target_cols = valid_cols[:rim_width] if key == "west" else valid_cols[-rim_width:]
            vals = labeled[r, target_cols]
            found.update(int(v) for v in vals if v > 0)
    else:
        for c in range(cols):
            valid_rows = np.flatnonzero(aoi_interior[:, c])
            if valid_rows.size == 0:
                continue
            target_rows = valid_rows[:rim_width] if key == "north" else valid_rows[-rim_width:]
            vals = labeled[target_rows, c]
            found.update(int(v) for v in vals if v > 0)
    return found


def classify_water_components(
    water_mask: np.ndarray,
    valid_mask: np.ndarray,
    sea_edges: Sequence[str] = ("west", "north"),
    connectivity: int = 2,
) -> dict[str, Any]:
    """Separate connected water components into coastal sea vs inland water bodies."""
    valid = np.asarray(valid_mask, dtype=bool)
    water = np.asarray(water_mask, dtype=bool) & valid
    labeled, n_components = label(water, connectivity=connectivity, return_num=True)
    aoi_interior = binary_fill_holes(valid)

    sea_labels: set[int] = set()
    for edge in sea_edges:
        sea_labels.update(_collect_edge_labels(labeled, aoi_interior, edge))

    counts = np.bincount(labeled.ravel())
    fallback_used = False
    if sea_labels:
        primary_sea_label = max(sea_labels, key=lambda lbl: int(counts[lbl]))
    elif n_components > 0:
        fallback_used = True
        primary_sea_label = int(np.argmax(counts[1:]) + 1)
    else:
        primary_sea_label = 0

    coastal_sea_mask = (labeled == primary_sea_label) if primary_sea_label > 0 else np.zeros_like(water)
    inland_water_mask = water & ~coastal_sea_mask
    land_mask = valid & ~water

    class_map = np.full(water.shape, MASK_NODATA, dtype=np.uint8)
    class_map[land_mask] = CLASS_LAND
    class_map[coastal_sea_mask] = CLASS_COASTAL_SEA
    class_map[inland_water_mask] = CLASS_INLAND_WATER

    _, n_inland = label(inland_water_mask, connectivity=connectivity, return_num=True)
    return {
        "class_map": class_map,
        "coastal_sea_mask": coastal_sea_mask,
        "inland_water_mask": inland_water_mask,
        "land_mask": land_mask,
        "n_water_components": int(n_components),
        "n_inland_components": int(n_inland),
        "coastal_sea_pixels": int(np.sum(coastal_sea_mask)),
        "inland_water_pixels": int(np.sum(inland_water_mask)),
        "land_pixels": int(np.sum(land_mask)),
        "fallback_used": fallback_used,
    }


def detect_water_edges(
    index_array: np.ndarray,
    water_mask: np.ndarray,
    valid_mask: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute Sobel gradient magnitude on water index and morphological water boundary."""
    arr = np.asarray(index_array, dtype=np.float32)
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(arr)
    water = np.asarray(water_mask, dtype=bool) & valid

    fill_val = float(np.median(arr[valid])) if np.any(valid) else 0.0
    filled = np.where(valid, arr, fill_val)
    grad = sobel(filled).astype(np.float32)
    interior_valid = binary_erosion(valid, structure=np.ones((3, 3), dtype=bool), border_value=0)
    grad_masked = np.where(interior_valid, grad, np.nan).astype(np.float32)

    eroded_water = binary_erosion(water, structure=np.ones((3, 3), dtype=bool), border_value=0)
    binary_edge = (water ^ eroded_water) & valid
    return {
        "sobel_magnitude": grad_masked,
        "binary_edge": binary_edge,
    }


def run_segmentation_for_year(
    reflectance_path: str | Path,
    valid_mask_path: str | Path,
    output_dir: str | Path,
    year: int,
    config: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute full Stage 4 workflow for one year and export GeoTIFF outputs."""
    cfg = dict(DEFAULT_SEGMENTATION_CONFIG)
    if config:
        cfg.update(config)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    scene = load_preprocessed_scene(reflectance_path, valid_mask_path)
    valid_mask = scene["valid_mask"]
    profile = scene["profile"]
    pixel_area_m2 = abs(float(scene["res"][0]) * float(scene["res"][1]))

    indices = compute_water_indices(scene["bands"], valid_mask)
    primary_name = str(cfg["primary_index"]).upper()
    if primary_name not in indices:
        raise ValueError(f"Indeks utama {primary_name!r} tidak tersedia.")
    primary_index = indices[primary_name]

    otsu_res = otsu_threshold_from_scratch(
        primary_index, valid_mask=valid_mask, nbins=int(cfg["otsu_nbins"])
    )
    otsu_val = validate_otsu_against_library(
        primary_index, valid_mask=valid_mask, nbins=int(cfg["otsu_nbins"])
    )
    mask_otsu = segment_global_threshold(primary_index, valid_mask, otsu_res["threshold"])
    mask_zero = segment_global_threshold(primary_index, valid_mask, 0.0)
    mask_sauvola, sauvola_tmap = segment_local_adaptive_sauvola(
        primary_index,
        valid_mask=valid_mask,
        window_size=int(cfg["sauvola_window_size"]),
        k=float(cfg["sauvola_k"]),
        r=float(cfg["sauvola_r"]),
    )

    ndwi_otsu = otsu_threshold_from_scratch(
        indices["NDWI"], valid_mask=valid_mask, nbins=int(cfg["otsu_nbins"])
    )
    mask_ndwi_otsu = segment_global_threshold(indices["NDWI"], valid_mask, ndwi_otsu["threshold"])

    comp_otsu_sauvola = compare_segmentation_methods(
        mask_otsu, mask_sauvola, valid_mask, pixel_area_m2=pixel_area_m2,
        name_a="otsu", name_b="sauvola",
    )
    comp_otsu_zero = compare_segmentation_methods(
        mask_otsu, mask_zero, valid_mask, pixel_area_m2=pixel_area_m2,
        name_a="otsu", name_b="zero",
    )
    comp_mndwi_ndwi = compare_segmentation_methods(
        mask_otsu, mask_ndwi_otsu, valid_mask, pixel_area_m2=pixel_area_m2,
        name_a="mndwi_otsu", name_b="ndwi_otsu",
    )

    clean_res = clean_water_mask(
        mask_otsu,
        valid_mask=valid_mask,
        open_radius=int(cfg["open_radius"]),
        close_radius=int(cfg["close_radius"]),
        min_water_pixels=int(cfg["min_water_pixels"]),
        min_land_pixels=int(cfg["min_land_pixels"]),
    )
    cleaned_mask = clean_res["cleaned_mask"]

    components = classify_water_components(
        cleaned_mask,
        valid_mask=valid_mask,
        sea_edges=cfg["sea_edges"],
        connectivity=int(cfg["connectivity"]),
    )
    edges = detect_water_edges(primary_index, cleaned_mask, valid_mask)

    paths: dict[str, Path] = {}
    for idx_name, idx_arr in indices.items():
        export_idx = np.where(valid_mask & np.isfinite(idx_arr), idx_arr, INDEX_NODATA).astype(np.float32)
        paths[f"{idx_name.lower()}_path"] = save_singleband_geotiff(
            output_dir / f"sentinel2_{year}_{idx_name.lower()}.tif",
            export_idx,
            profile,
            dtype="float32",
            nodata=INDEX_NODATA,
            band_description=idx_name,
            tags={"year": str(year), "index": idx_name},
        )

    def _export_mask(arr_bool: np.ndarray, filename: str, desc: str, extra_tags: dict[str, str] | None = None) -> Path:
        out_u8 = np.full(arr_bool.shape, MASK_NODATA, dtype=np.uint8)
        out_u8[valid_mask] = arr_bool[valid_mask].astype(np.uint8)
        return save_singleband_geotiff(
            output_dir / filename,
            out_u8,
            profile,
            dtype="uint8",
            nodata=MASK_NODATA,
            band_description=desc,
            tags=extra_tags,
        )

    paths["water_mask_otsu_path"] = _export_mask(
        mask_otsu,
        f"sentinel2_{year}_water_mask_otsu.tif",
        "WATER_MASK_OTSU",
        {"year": str(year), "threshold": f"{otsu_res['threshold']:.6f}"},
    )
    paths["water_mask_sauvola_path"] = _export_mask(
        mask_sauvola,
        f"sentinel2_{year}_water_mask_sauvola.tif",
        "WATER_MASK_SAUVOLA",
        {"year": str(year), "window_size": str(cfg["sauvola_window_size"])},
    )
    paths["water_mask_clean_path"] = _export_mask(
        cleaned_mask,
        f"sentinel2_{year}_water_mask_clean.tif",
        "WATER_MASK_CLEAN",
        {"year": str(year), "open_radius": str(cfg["open_radius"]), "close_radius": str(cfg["close_radius"])},
    )
    paths["water_classes_path"] = save_singleband_geotiff(
        output_dir / f"sentinel2_{year}_water_classes.tif",
        components["class_map"],
        profile,
        dtype="uint8",
        nodata=MASK_NODATA,
        band_description="WATER_CLASSES",
        tags={
            "year": str(year),
            "class_legend": "0=land,1=coastal_sea,2=inland_water,255=invalid",
        },
    )

    return {
        "year": int(year),
        "primary_index": primary_name,
        "valid_pixels": int(np.sum(valid_mask)),
        "otsu": otsu_res,
        "otsu_validation": otsu_val,
        "ndwi_otsu_threshold": float(ndwi_otsu["threshold"]),
        "comparisons": {
            "otsu_vs_sauvola": comp_otsu_sauvola,
            "otsu_vs_zero": comp_otsu_zero,
            "mndwi_vs_ndwi": comp_mndwi_ndwi,
        },
        "cleaning": clean_res,
        "components": components,
        "edges": edges,
        "sauvola_threshold_map": sauvola_tmap,
        "indices": indices,
        "masks": {
            "otsu": mask_otsu,
            "sauvola": mask_sauvola,
            "zero": mask_zero,
            "ndwi_otsu": mask_ndwi_otsu,
            "cleaned": cleaned_mask,
        },
        "paths": {k: str(v) for k, v in paths.items()},
    }
