from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

from src.acquisition import compare_raster_grids, inspect_raster
from src.exploration import (
    calculate_band_statistics,
    calculate_scl_distribution,
    build_aoi_mask,
)
from src.preprocessing import preprocess_raster, validate_preprocessed_pair


def _write_synthetic_sentinel(path: Path):
    transform = from_origin(500000, 9200000, 10, 10)
    profile = {
        "driver": "GTiff",
        "height": 4,
        "width": 4,
        "count": 6,
        "dtype": "uint16",
        "crs": "EPSG:32749",
        "transform": transform,
    }
    data = np.zeros((6, 4, 4), dtype=np.uint16)
    data[0] = 1000  # B2
    data[1] = 1500  # B3
    data[2] = 1200  # B4
    data[3] = 2500  # B8
    data[4] = 800   # B11
    data[5] = np.array([
        [4, 4, 5, 5],
        [4, 6, 6, 5],
        [7, 7, 6, 6],
        [4, 5, 6, 7],
    ], dtype=np.uint16)
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(data)
        for idx, name in enumerate(["B2", "B3", "B4", "B8", "B11", "SCL"], start=1):
            dst.set_band_description(idx, name)


def test_raster_metadata_and_grid_helpers(tmp_path):
    first = tmp_path / "first.tif"
    second = tmp_path / "second.tif"
    _write_synthetic_sentinel(first)
    _write_synthetic_sentinel(second)

    metadata = inspect_raster(first)
    assert metadata["width"] == 4
    assert metadata["height"] == 4
    assert metadata["band_count"] == 6
    assert metadata["crs"] == "EPSG:32749"

    checks = compare_raster_grids(first, second)
    assert all(checks.values())


def test_aoi_mask_and_exploration_helpers(tmp_path):
    raster = tmp_path / "sample.tif"
    _write_synthetic_sentinel(raster)

    # AOI exactly spans the 4 x 4 pixel raster.
    aoi = box(500000, 9199960, 500040, 9200000)
    mask = build_aoi_mask(raster, aoi, aoi_crs="EPSG:32749")
    assert mask.shape == (4, 4)
    assert int(mask.sum()) == 16

    stats = calculate_band_statistics(raster, ["B3"], period="test", spatial_mask=mask)
    assert stats.loc[0, "valid_pixels"] == 16
    assert stats.loc[0, "mean"] == 1500

    scl = calculate_scl_distribution(raster, period="test", spatial_mask=mask)
    assert int(scl["pixel_count"].sum()) == 16


def test_preprocess_raster_outputs_and_pair_grid(tmp_path):
    first = tmp_path / "first.tif"
    second = tmp_path / "second.tif"
    _write_synthetic_sentinel(first)
    _write_synthetic_sentinel(second)

    aoi = box(500000, 9199960, 500040, 9200000)
    output_2017 = tmp_path / "out" / "2017"
    output_2026 = tmp_path / "out" / "2026"

    result_2017 = preprocess_raster(first, aoi, "EPSG:32749", output_2017, 2017)
    result_2026 = preprocess_raster(second, aoi, "EPSG:32749", output_2026, 2026)

    assert result_2017["aoi_pixels"] == 16
    assert result_2017["valid_pixels"] == 13
    assert result_2017["valid_percent_of_aoi"] == 81.25
    assert Path(result_2017["reflectance_path"]).exists()
    checks = validate_preprocessed_pair(
        result_2017["reflectance_path"],
        result_2026["reflectance_path"],
    )
    assert all(checks.values())
