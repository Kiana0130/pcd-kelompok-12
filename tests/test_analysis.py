import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import LineString, box

from src import analysis as an
from src import representation as rep


def test_binary_metrics_known_values():
    m = an.binary_metrics([1, 1, 1, 0, 0], [1, 1, 0, 1, 0])
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (2, 1, 1, 1)
    assert m["akurasi"] == pytest.approx(0.6)
    assert m["iou"] == pytest.approx(0.5)


def test_sampling_is_reproducible_and_unlabelled():
    aoi = box(440000, 9230000, 450000, 9240000)
    scl = np.full((100, 100), 5, dtype=np.uint8)
    scl[:, :50] = 6  # SCL water boundary at column 50
    tf = from_origin(440000, 9240000, 100, 100)  # 100 m pixel
    a = an.sample_reference_points(aoi, [(scl, tf)])
    b = an.sample_reference_points(aoi, [(scl, tf)])
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == 150 and (a.label_2017 == "").all()
    near = a[a.stratum == "transisi"]
    assert len(near) == 50
    assert (near.easting_m - 444950).abs().max() <= 100.1


def test_evaluation_reads_masks_and_skips_nodata(tmp_path):
    for year in (2017, 2026):
        folder = tmp_path / "data/processed/segmentation" / str(year)
        folder.mkdir(parents=True)
        for method in ("clean", "sauvola"):
            with rasterio.open(folder / f"sentinel2_{year}_water_mask_{method}.tif", "w",
                               driver="GTiff", height=1, width=3, count=1, dtype="uint8",
                               crs="EPSG:32749", transform=from_origin(0, 10, 10, 10), nodata=255) as dst:
                dst.write(np.array([[1, 0, 255]], dtype="uint8"), 1)
    points = pd.DataFrame({"easting_m": [5, 15, 25], "northing_m": [5, 5, 5],
                           "stratum": "acak_spasial", "label_2017": ["air", "darat", "air"],
                           "label_2026": ["", "ragu", None]})
    out = an.evaluate_reference(points, tmp_path)
    assert set(out.tahun) == {2017}
    assert (out.akurasi == 1).all() and (out.dilewati_nodata == 1).all()


def test_map_with_raster_background(tmp_path):
    path = tmp_path / "r.tif"
    with rasterio.open(path, "w", driver="GTiff", height=10, width=10, count=5, dtype="float32",
                       crs="EPSG:32749", transform=from_origin(440000, 9240000, 1000, 1000),
                       nodata=-9999) as dst:
        dst.write(np.full((5, 10, 10), 0.1, dtype="float32"))
    aoi = box(440000, 9230000, 450000, 9240000)
    lines = {y: LineString([(445000, 9231000), (445000, 9239000)]) for y in (2017, 2026)}
    rep.plot_shoreline_map(lines, aoi, tmp_path / "map.png", background=path)
    assert (tmp_path / "map.png").stat().st_size > 0
    _, distance = rep.centroid_signature(lines[2017], 3)
    assert np.allclose(distance, [4000, 0, 4000])
