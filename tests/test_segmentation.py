from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from src.preprocessing import REFLECTANCE_NODATA
from src.segmentation import (
    CLASS_COASTAL_SEA,
    CLASS_INLAND_WATER,
    CLASS_LAND,
    INDEX_NODATA,
    MASK_NODATA,
    classify_water_components,
    clean_water_mask,
    compare_segmentation_methods,
    compute_normalized_difference,
    compute_water_indices,
    detect_water_edges,
    otsu_threshold_from_scratch,
    run_min_object_pixels_sensitivity,
    run_morphology_sensitivity,
    run_otsu_nbins_sensitivity,
    run_segmentation_for_year,
    run_threshold_sensitivity,
    segment_global_threshold,
    segment_local_adaptive_sauvola,
    validate_otsu_against_library,
)


def _write_synthetic_preprocessed_pair(tmp_path: Path, year: int = 2017):
    height, width = 64, 64
    transform = from_origin(440000.0, 9240000.0, 10.0, 10.0)

    reflectance = np.full((5, height, width), REFLECTANCE_NODATA, dtype=np.float32)
    valid = np.ones((height, width), dtype=np.uint8)
    # Put an invalid block in the bottom-right corner to verify nodata handling.
    valid[56:, 56:] = 0

    # West half (cols < 28): coastal sea (high B3, low B8/B11).
    # East half (cols >= 28): land (higher B8/B11), with an isolated inland pond.
    for r in range(height):
        for c in range(width):
            if valid[r, c] == 0:
                continue
            is_sea = c < 28
            is_pond = (20 <= r <= 30) and (40 <= c <= 48)
            if is_sea or is_pond:
                reflectance[0, r, c] = 0.08  # B2
                reflectance[1, r, c] = 0.14  # B3
                reflectance[2, r, c] = 0.07  # B4
                reflectance[3, r, c] = 0.03  # B8
                reflectance[4, r, c] = 0.02  # B11
            else:
                reflectance[0, r, c] = 0.06
                reflectance[1, r, c] = 0.10
                reflectance[2, r, c] = 0.09
                reflectance[3, r, c] = 0.28
                reflectance[4, r, c] = 0.22

    ref_path = tmp_path / f"sentinel2_{year}_reflectance_aoi.tif"
    mask_path = tmp_path / f"sentinel2_{year}_valid_mask.tif"

    ref_profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 5,
        "dtype": "float32",
        "crs": "EPSG:32749",
        "transform": transform,
        "nodata": REFLECTANCE_NODATA,
    }
    with rasterio.open(ref_path, "w", **ref_profile) as dst:
        dst.write(reflectance)
        for idx, name in enumerate(["B2", "B3", "B4", "B8", "B11"], start=1):
            dst.set_band_description(idx, name)

    mask_profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 1,
        "dtype": "uint8",
        "crs": "EPSG:32749",
        "transform": transform,
        "nodata": 0,
    }
    with rasterio.open(mask_path, "w", **mask_profile) as dst:
        dst.write(valid, 1)
        dst.set_band_description(1, "VALID_MASK")

    return ref_path, mask_path


def test_compute_water_indices_and_zero_denom():
    b3 = np.array([[0.12, 0.0], [0.10, 0.20]], dtype=np.float32)
    b4 = np.array([[0.08, 0.0], [0.09, 0.15]], dtype=np.float32)
    b8 = np.array([[0.04, 0.0], [0.30, 0.20]], dtype=np.float32)
    b11 = np.array([[0.02, 0.0], [0.22, 0.10]], dtype=np.float32)
    valid = np.array([[True, True], [True, False]], dtype=bool)

    nd = compute_normalized_difference(b3, b8, valid)
    assert np.isclose(nd[0, 0], (0.12 - 0.04) / (0.12 + 0.04), atol=1e-6)
    assert np.isnan(nd[0, 1])  # zero denominator
    assert np.isnan(nd[1, 1])  # invalid pixel

    indices = compute_water_indices({"B3": b3, "B4": b4, "B8": b8, "B11": b11}, valid)
    assert set(indices.keys()) == {"NDWI", "MNDWI", "NDVI"}
    assert indices["MNDWI"][0, 0] > 0.5
    assert indices["NDVI"][1, 0] > 0.4


def test_otsu_from_scratch_matches_skimage():
    rng = np.random.default_rng(42)
    water_vals = rng.normal(loc=0.45, scale=0.07, size=(60, 40))
    land_vals = rng.normal(loc=-0.35, scale=0.08, size=(60, 60))
    img = np.clip(np.hstack([water_vals, land_vals]), -1.0, 1.0).astype(np.float32)
    valid = np.ones_like(img, dtype=bool)
    valid[:5, :5] = False
    img[~valid] = np.nan

    res = otsu_threshold_from_scratch(img, valid_mask=valid, nbins=256)
    assert -0.1 < res["threshold"] < 0.2
    assert res["valid_pixel_count"] == int(valid.sum())
    assert len(res["bin_centers"]) == len(res["variance_curve"]) == 256

    val = validate_otsu_against_library(img, valid_mask=valid, nbins=256)
    assert val["abs_diff"] < 1e-4
    assert val["mask_agreement_pct"] > 99.9
    assert val["mask_iou"] > 0.999

    const_img = np.full((8, 8), 0.25, dtype=np.float32)
    const_res = otsu_threshold_from_scratch(const_img)
    assert np.isclose(const_res["threshold"], 0.25)

    with pytest.raises(ValueError):
        otsu_threshold_from_scratch(const_img, valid_mask=np.zeros((8, 8), dtype=bool))


def test_sauvola_and_method_comparison():
    # Narrow water channels surrounded by land mimic ponds/rivers where Sauvola excels.
    index_arr = np.full((60, 60), -0.35, dtype=np.float32)
    index_arr[:, 10:16] = 0.45
    index_arr[25:31, :] = 0.45
    valid = np.ones((60, 60), dtype=bool)
    valid[55:, 55:] = False

    mask_otsu = segment_global_threshold(index_arr, valid, threshold=0.0)
    mask_sauvola, tmap = segment_local_adaptive_sauvola(
        index_arr, valid, window_size=21, k=0.2, r=0.5
    )

    assert mask_sauvola.shape == index_arr.shape
    assert np.all(np.isnan(tmap[~valid]))
    assert not np.any(mask_sauvola[~valid])
    assert np.any(mask_sauvola & mask_otsu)

    comp = compare_segmentation_methods(mask_otsu, mask_sauvola, valid, pixel_area_m2=100.0)
    assert comp["agreement_pct"] > 90.0
    assert 0.5 <= comp["iou"] <= 1.0
    assert 0.5 <= comp["cohen_kappa"] <= 1.0

    # Exact metrics check on controlled masks.
    a = np.array([[True, True], [False, False]], dtype=bool)
    b = np.array([[True, False], [False, False]], dtype=bool)
    v = np.ones((2, 2), dtype=bool)
    exact = compare_segmentation_methods(a, b, v, pixel_area_m2=100.0, name_a="a", name_b="b")
    assert exact["both_water"] == 1
    assert exact["both_land"] == 2
    assert exact["only_a_water"] == 1
    assert exact["only_b_water"] == 0
    assert np.isclose(exact["agreement_pct"], 75.0)
    assert np.isclose(exact["iou"], 0.5)

    with pytest.raises(ValueError):
        segment_local_adaptive_sauvola(index_arr, valid, window_size=14)


def test_cleaning_component_classification_and_edges():
    valid = np.ones((40, 40), dtype=bool)
    raw = np.zeros((40, 40), dtype=bool)
    # Main sea touching west edge.
    raw[:, :15] = True
    # Large inland pond (>= 25 px).
    raw[10:18, 25:33] = True
    # Tiny 2-pixel noise in land.
    raw[30, 30:32] = True

    clean = clean_water_mask(raw, valid, open_radius=1, close_radius=1, min_water_pixels=25, min_land_pixels=25)
    cleaned = clean["cleaned_mask"]
    assert not cleaned[30, 30]
    assert cleaned[13, 28]

    comp = classify_water_components(cleaned, valid, sea_edges=("west", "north"))
    assert comp["fallback_used"] is False
    assert np.all(comp["class_map"][:, :14] == CLASS_COASTAL_SEA)
    assert np.all(comp["class_map"][11:17, 26:32] == CLASS_INLAND_WATER)
    assert comp["class_map"][35, 35] == CLASS_LAND

    # Fallback when no water touches requested edge.
    east_only = np.zeros((20, 20), dtype=bool)
    east_only[5:15, 10:18] = True
    comp_fb = classify_water_components(east_only, np.ones((20, 20), dtype=bool), sea_edges=("west",))
    assert comp_fb["fallback_used"] is True
    assert comp_fb["coastal_sea_pixels"] == 80

    idx = np.where(cleaned, 0.5, -0.4).astype(np.float32)
    edges = detect_water_edges(idx, cleaned, valid)
    assert edges["sobel_magnitude"].shape == idx.shape
    assert np.any(edges["binary_edge"])


def test_sensitivity_helpers():
    index_arr = np.linspace(-0.6, 0.6, 100, dtype=np.float32).reshape(10, 10)
    valid = np.ones((10, 10), dtype=bool)
    sens_thr = run_threshold_sensitivity(index_arr, valid, base_threshold=0.0, offsets=(-0.2, 0.0, 0.2))
    assert sens_thr.shape[0] == 3
    assert sens_thr.loc[0, "water_pixels"] >= sens_thr.loc[1, "water_pixels"] >= sens_thr.loc[2, "water_pixels"]

    mask = index_arr > 0.0
    sens_morph = run_morphology_sensitivity(mask, valid, radii=(0, 1), min_object_pixels=4)
    assert list(sens_morph["radius"]) == [0, 1]


def test_run_segmentation_for_year_integration(tmp_path):
    ref_path, mask_path = _write_synthetic_preprocessed_pair(tmp_path, year=2017)
    out_dir = tmp_path / "seg_2017"
    res = run_segmentation_for_year(ref_path, mask_path, out_dir, year=2017)

    assert res["year"] == 2017
    assert res["otsu_validation"]["abs_diff"] < 1e-4
    assert res["components"]["coastal_sea_pixels"] > 0
    assert res["components"]["inland_water_pixels"] > 0

    for key in (
        "ndwi_path",
        "mndwi_path",
        "ndvi_path",
        "water_mask_otsu_path",
        "water_mask_sauvola_path",
        "water_mask_clean_path",
        "water_classes_path",
    ):
        p = Path(res["paths"][key])
        assert p.exists()

    with rasterio.open(res["paths"]["mndwi_path"]) as ds:
        assert str(ds.crs) == "EPSG:32749"
        assert ds.nodata == INDEX_NODATA
        arr = ds.read(1)
        assert np.isclose(arr[60, 60], INDEX_NODATA)

    with rasterio.open(res["paths"]["water_classes_path"]) as ds:
        assert ds.nodata == MASK_NODATA
        cls = ds.read(1)
        assert cls[60, 60] == MASK_NODATA
        assert cls[10, 5] == CLASS_COASTAL_SEA
        assert cls[25, 44] == CLASS_INLAND_WATER
        assert cls[5, 50] == CLASS_LAND


def test_otsu_nbins_and_min_object_sensitivity():
    rng = np.random.default_rng(0)
    index = np.concatenate([rng.normal(-0.4, 0.1, (20, 20)), rng.normal(0.5, 0.1, (20, 20))]).reshape(40, 20).astype(np.float32)
    valid = np.ones(index.shape, dtype=bool)
    nb = run_otsu_nbins_sensitivity(index, valid, nbins_list=(64, 128, 256))
    assert list(nb.nbins) == [64, 128, 256]
    assert nb.iou_vs_ref.min() > 0.85
    mask = segment_global_threshold(index, valid, 0.05)
    mo = run_min_object_pixels_sensitivity(mask, valid, min_pixels_list=(0, 5, 25))
    assert mo.water_pixels.iloc[0] >= mo.water_pixels.iloc[-1]
