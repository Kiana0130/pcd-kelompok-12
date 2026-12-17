import json
from pathlib import Path

import numpy as np
from rasterio.transform import from_origin
from skimage.feature import graycomatrix, graycoprops

from src.features import (
    CHANGE_LAND_TO_WATER,
    CHANGE_STABLE_LAND,
    CHANGE_STABLE_WATER,
    compute_area_summary,
    compute_glcm_from_scratch,
    compute_temporal_change,
    extract_class_glcm_features,
    extract_object_features,
    extract_primary_shoreline_pixels,
    fourier_descriptors_from_scratch,
    freeman_chain_code_from_scratch,
    glcm_properties_from_scratch,
    measure_east_west_transects,
    measure_shoreline_signed_distance,
    pixel_area_from_transform,
    pixel_coords_to_map_coords,
    quantize_to_levels,
    reconstruct_coords_from_chain_code,
    reconstruct_from_fourier_descriptors,
    run_fourier_parameter_sensitivity,
    run_glcm_distance_angle_sensitivity,
    run_glcm_levels_sensitivity,
    run_transect_spacing_sensitivity,
    save_shoreline_geojson,
    save_transects_geojson,
    validate_glcm_against_library,
)
from src.segmentation import CLASS_COASTAL_SEA, CLASS_INLAND_WATER, CLASS_LAND, MASK_NODATA


def test_pixel_area_and_temporal_change_common_valid():
    transform = from_origin(440000.0, 9240000.0, 10.0, 10.0)
    w, h, area = pixel_area_from_transform(transform)
    assert (w, h, area) == (10.0, 10.0, 100.0)

    c17 = np.full((10, 10), CLASS_LAND, dtype=np.uint8)
    c17[:, :4] = CLASS_COASTAL_SEA
    c17[2:4, 7:9] = CLASS_INLAND_WATER
    v17 = np.ones((10, 10), dtype=bool)
    v17[9, 9] = False
    c17[9, 9] = MASK_NODATA

    summary17 = compute_area_summary(c17, v17, transform, year=2017)
    assert summary17["valid_pixels"] == 99
    assert np.isclose(summary17["coastal_sea_area_ha"], 0.40)
    assert np.isclose(summary17["inland_water_area_ha"], 0.04)

    c26 = c17.copy()
    c26[:, 4] = CLASS_COASTAL_SEA  # 10 pixels land -> coastal sea (0.10 ha)
    v26 = np.ones((10, 10), dtype=bool)
    v26[0, 8] = False  # invalid in 2026 only; must be excluded from common_valid
    c26[0, 8] = MASK_NODATA

    change = compute_temporal_change(c17, v17, c26, v26, transform)
    assert change["common_valid_pixels"] == 98
    assert change["transition_map"][9, 9] == MASK_NODATA
    assert change["transition_map"][0, 8] == MASK_NODATA
    assert change["transition_map"][5, 4] == CHANGE_LAND_TO_WATER
    assert change["transition_map"][5, 2] == CHANGE_STABLE_WATER
    assert change["transition_map"][5, 6] == CHANGE_STABLE_LAND
    assert np.isclose(change["land_to_water_ha"], 0.10)
    assert np.isclose(change["net_land_change_ha"], -0.10)


def test_extract_object_features_units():
    transform = from_origin(440000.0, 9240000.0, 10.0, 10.0)
    cmap = np.full((30, 30), CLASS_LAND, dtype=np.uint8)
    cmap[:, :10] = CLASS_COASTAL_SEA
    cmap[10:20, 18:24] = CLASS_INLAND_WATER  # 10 x 6 = 60 pixels = 0.60 ha
    valid = np.ones((30, 30), dtype=bool)
    mndwi = np.where(cmap == CLASS_LAND, -0.3, 0.4).astype(np.float32)

    df = extract_object_features(
        cmap,
        valid,
        transform,
        indices_dict={"MNDWI": mndwi},
        min_pixels=25,
        year=2017,
    )
    inland_rows = df[df["class_name"] == "inland_water"]
    assert len(inland_rows) == 1
    assert inland_rows.iloc[0]["pixel_count"] == 60
    assert np.isclose(inland_rows.iloc[0]["area_m2"], 6000.0)
    assert np.isclose(inland_rows.iloc[0]["area_ha"], 0.60)
    assert np.isclose(inland_rows.iloc[0]["mean_mndwi"], 0.4)


def test_glcm_from_scratch_matches_skimage():
    rng = np.random.default_rng(7)
    q = rng.integers(0, 16, size=(32, 32), dtype=np.int32)
    distances = (1, 2)
    angles = (0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0)

    val = validate_glcm_against_library(q, distances=distances, angles=angles, levels=16)
    assert val["max_matrix_abs_diff"] < 1e-12
    for prop in ("contrast", "dissimilarity", "homogeneity", "ASM", "energy", "correlation"):
        assert val[f"max_diff_{prop}"] < 1e-12

    # Verify valid_mask correctly ignores masked pairs.
    valid = np.ones((32, 32), dtype=bool)
    valid[:10, :] = False
    glcm_masked = compute_glcm_from_scratch(q, distances=(1,), angles=(0.0,), levels=16, valid_mask=valid)
    glcm_sub = graycomatrix(q[10:, :], distances=[1], angles=[0.0], levels=16, symmetric=True, normed=True)
    assert np.max(np.abs(glcm_masked - glcm_sub)) < 1e-12

    props_masked = glcm_properties_from_scratch(glcm_masked)
    assert np.isclose(props_masked["energy"][0, 0], graycoprops(glcm_sub, "energy")[0, 0])

    # Per-class GLCM and levels sensitivity.
    cmap = np.full((32, 32), CLASS_LAND, dtype=np.uint8)
    cmap[:, :16] = CLASS_COASTAL_SEA
    idx = (q.astype(np.float32) / 15.0) * 2.0 - 1.0
    sens = run_glcm_levels_sensitivity(idx, cmap, np.ones((32, 32), dtype=bool), levels_list=(8, 16), year=2017)
    assert len(sens) == 4
    cls_df = extract_class_glcm_features(idx, cmap, np.ones((32, 32), dtype=bool), levels=16, year=2017)
    assert set(cls_df["class_name"]) == {"land", "coastal_sea"}


def test_shoreline_chain_code_and_fourier_from_scratch():
    transform = from_origin(440000.0, 9240000.0, 10.0, 10.0)
    sea = np.zeros((40, 40), dtype=bool)
    for r in range(40):
        # Gentle diagonal shift so chain code has both straight and diagonal steps.
        sea[r, : 15 + (r // 4)] = True
    valid = np.ones((40, 40), dtype=bool)

    rc = extract_primary_shoreline_pixels(sea, valid)
    assert rc.shape[0] >= 35

    fcc = freeman_chain_code_from_scratch(rc, pixel_size_m=10.0)
    reconstructed = reconstruct_coords_from_chain_code(fcc["start_rc"], fcc["chain_code"])
    assert np.array_equal(rc, reconstructed)
    assert fcc["length_m"] >= 390.0

    xy = pixel_coords_to_map_coords(rc, transform)
    fd = fourier_descriptors_from_scratch(xy, num_samples=128, num_harmonics=16)
    assert fd["fft_rel_diff"] < 1e-10
    assert 0.0 < fd["low_freq_energy_ratio"] <= 1.0

    rec_xy = reconstruct_from_fourier_descriptors(fd["coefficients"], n_harmonics=64)
    assert np.allclose(rec_xy, fd["resampled_xy"], atol=1e-4)


def test_shoreline_distance_and_east_west_transects(tmp_path):
    transform = from_origin(440000.0, 9240000.0, 10.0, 10.0)
    sea_17 = np.zeros((80, 80), dtype=bool)
    sea_17[:, :30] = True  # shoreline at col 29 -> easting 440295 m

    sea_26 = np.zeros((80, 80), dtype=bool)
    sea_26[:, :35] = True  # shoreline shifted 5 px (50 m) eastward -> 440345 m

    valid = np.ones((80, 80), dtype=bool)
    rc_17 = extract_primary_shoreline_pixels(sea_17, valid)
    rc_26 = extract_primary_shoreline_pixels(sea_26, valid)
    xy_17 = pixel_coords_to_map_coords(rc_17, transform)
    xy_26 = pixel_coords_to_map_coords(rc_26, transform)

    dist_df, dist_sum = measure_shoreline_signed_distance(xy_17, xy_26, sea_26, valid, transform)
    assert not dist_df.empty
    assert np.isclose(dist_sum["median_signed_m"], -50.0, atol=1e-6)
    assert np.isclose(dist_sum["max_retreat_m"], 50.0, atol=1e-6)

    tr_df, tr_sum = measure_east_west_transects(
        sea_17, valid, sea_26, valid, transform, spacing_m=100.0
    )
    assert tr_sum["n_transects"] == 8
    assert np.isclose(tr_sum["mean_shift_east_m"], 50.0, atol=1e-6)
    assert set(tr_df["zone"]).issubset({"Utara", "Tengah", "Selatan"})

    shore_geojson = save_shoreline_geojson(xy_17, "EPSG:32749", tmp_path / "shore_2017.geojson", {"year": 2017})
    tr_geojson = save_transects_geojson(tr_df, "EPSG:32749", tmp_path / "transects.geojson")
    assert shore_geojson.exists()
    assert tr_geojson.exists()

    payload = json.loads(tr_geojson.read_text(encoding="utf-8"))
    assert len(payload["features"]) == 8


def test_parameter_sensitivity_helpers():
    rng = np.random.default_rng(1)
    idx = np.where(np.indices((40, 40))[1] < 20, 0.5, -0.3).astype(np.float32) + rng.normal(0, 0.1, (40, 40)).astype(np.float32)
    cmap = np.where(np.indices((40, 40))[1] < 20, CLASS_COASTAL_SEA, CLASS_LAND).astype(np.uint8)
    valid = np.ones((40, 40), dtype=bool)
    gl = run_glcm_distance_angle_sensitivity(idx, cmap, valid, distances=(1, 2), angles=(0.0, np.pi / 2.0), year=2017)
    assert set(gl["class_name"]) == {"land", "coastal_sea"}
    assert {"rata-rata_4_arah", "0_derajat", "90_derajat"} <= set(gl["angle_label"])
    assert ((gl["homogeneity"] > 0) & (gl["homogeneity"] <= 1)).all()

    t = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    xy = np.column_stack([500.0 + 100 * np.cos(t), 600.0 + 100 * np.sin(t)])
    fs = run_fourier_parameter_sensitivity(xy, harmonic_list=(2, 8), sample_list=(64, 128))
    assert len(fs) == 4
    assert fs.loc[(fs["harmonics"] == 8), "rmse_m"].max() < 1.0

    transform = from_origin(440000.0, 9240000.0, 10.0, 10.0)
    sea_17 = np.zeros((80, 80), dtype=bool); sea_17[:, :30] = True
    sea_26 = np.zeros((80, 80), dtype=bool); sea_26[:, :35] = True
    v = np.ones((80, 80), dtype=bool)
    ts = run_transect_spacing_sensitivity(sea_17, v, sea_26, v, transform, spacings_m=(100.0, 200.0))
    assert list(ts["n_transects"]) == [8, 4]
