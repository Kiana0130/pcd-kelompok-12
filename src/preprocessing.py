"""Reusable helpers for Stage 3: crop and quality-mask Sentinel-2 rasters."""
from __future__ import annotations

from pathlib import Path
from typing import Sequence

import numpy as np
import rasterio
from rasterio.mask import mask as raster_mask
from shapely.geometry import mapping

from .acquisition import compare_raster_grids, load_aoi_geojson, project_geometry

DEFAULT_REFLECTANCE_BANDS = ("B2", "B3", "B4", "B8", "B11")
DEFAULT_VALID_SCL_CLASSES = (4, 5, 6)
REFLECTANCE_SCALE_FACTOR = 10000.0
REFLECTANCE_NODATA = -9999.0


def preprocess_raster(
    input_path: str | Path,
    aoi_geometry,
    aoi_crs: str,
    output_dir: str | Path,
    year: int,
    reflectance_bands: Sequence[str] = DEFAULT_REFLECTANCE_BANDS,
    valid_scl_classes: Sequence[int] = DEFAULT_VALID_SCL_CLASSES,
    scale_factor: float = REFLECTANCE_SCALE_FACTOR,
) -> dict:
    """Crop a Sentinel-2 raster, convert stored SR DN, and write SCL quality mask.

    The source raster is not modified. Output includes a 5-band reflectance
    GeoTIFF, one-band SCL GeoTIFF, and one-band binary valid mask.
    """
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if scale_factor <= 0:
        raise ValueError("scale_factor harus bernilai positif.")
    if not reflectance_bands or not valid_scl_classes:
        raise ValueError("Daftar band reflektansi dan kelas SCL tidak boleh kosong.")

    with rasterio.open(input_path) as source:
        names = list(source.descriptions)
        required = list(reflectance_bands) + ["SCL"]
        missing = [name for name in required if name not in names]
        if missing:
            raise ValueError(f"Band tidak ditemukan: {missing}. Band tersedia: {names}")

        projected_aoi = project_geometry(aoi_geometry, aoi_crs, source.crs)
        indexes = [names.index(name) + 1 for name in required]
        cropped, output_transform = raster_mask(
            source,
            [mapping(projected_aoi)],
            crop=True,
            indexes=indexes,
            filled=False,
        )
        source_profile = source.profile.copy()
        output_crs = source.crs

    # `cropped` order follows reflectance_bands, then SCL.
    reflectance_ma = cropped[:-1]
    scl_ma = cropped[-1]
    aoi_inside = ~np.ma.getmaskarray(scl_ma)
    all_reflectance_bands_valid = ~np.ma.getmaskarray(reflectance_ma).any(axis=0)

    scl = np.ma.filled(scl_ma, fill_value=0).astype("uint8")
    valid_class = np.isin(scl, np.asarray(valid_scl_classes, dtype="uint8"))
    valid_mask = aoi_inside & all_reflectance_bands_valid & valid_class

    reflectance_dn = np.ma.filled(reflectance_ma, fill_value=0).astype("float32")
    reflectance = reflectance_dn / float(scale_factor)
    reflectance[:, ~valid_mask] = REFLECTANCE_NODATA

    scl_output = scl.copy()
    scl_output[~aoi_inside] = 0
    mask_output = valid_mask.astype("uint8")

    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"sentinel2_{year}"
    reflectance_path = output_dir / f"{stem}_reflectance_aoi.tif"
    scl_path = output_dir / f"{stem}_scl_aoi.tif"
    valid_mask_path = output_dir / f"{stem}_valid_mask.tif"

    base_profile = source_profile.copy()
    base_profile.update(
        height=scl.shape[0],
        width=scl.shape[1],
        transform=output_transform,
        crs=output_crs,
        compress="deflate",
    )
    # Do not carry source tile block sizes into tiny cropped outputs.
    base_profile.pop("blockxsize", None)
    base_profile.pop("blockysize", None)
    base_profile.pop("tiled", None)

    reflectance_profile = base_profile.copy()
    reflectance_profile.update(
        count=len(reflectance_bands),
        dtype="float32",
        nodata=REFLECTANCE_NODATA,
    )
    with rasterio.open(reflectance_path, "w", **reflectance_profile) as destination:
        destination.write(reflectance.astype("float32"))
        for band_index, band_name in enumerate(reflectance_bands, start=1):
            destination.set_band_description(band_index, band_name)
        destination.update_tags(
            source=input_path.name,
            reflectance_scale_factor=str(scale_factor),
            valid_scl_classes=",".join(map(str, valid_scl_classes)),
            native_resolution_note="B11 native resolution 20 m; output grid may be 10 m.",
        )

    scl_profile = base_profile.copy()
    scl_profile.update(count=1, dtype="uint8", nodata=0)
    with rasterio.open(scl_path, "w", **scl_profile) as destination:
        destination.write(scl_output, 1)
        destination.set_band_description(1, "SCL")
        destination.update_tags(
            native_resolution_note="SCL native resolution 20 m; output grid may be 10 m."
        )

    mask_profile = base_profile.copy()
    mask_profile.update(count=1, dtype="uint8", nodata=0)
    with rasterio.open(valid_mask_path, "w", **mask_profile) as destination:
        destination.write(mask_output, 1)
        destination.set_band_description(1, "VALID_MASK")
        destination.update_tags(valid_scl_classes=",".join(map(str, valid_scl_classes)))

    aoi_pixels = int(aoi_inside.sum())
    valid_pixels = int(valid_mask.sum())
    return {
        "year": int(year),
        "width": int(scl.shape[1]),
        "height": int(scl.shape[0]),
        "aoi_pixels": aoi_pixels,
        "valid_pixels": valid_pixels,
        "excluded_pixels_inside_aoi": int(aoi_pixels - valid_pixels),
        "valid_percent_of_aoi": 100.0 * valid_pixels / aoi_pixels if aoi_pixels else float("nan"),
        "reflectance_path": str(reflectance_path),
        "scl_path": str(scl_path),
        "valid_mask_path": str(valid_mask_path),
        "crs": str(output_crs),
        "transform": tuple(output_transform),
    }


def validate_preprocessed_pair(
    reflectance_path_2017: str | Path,
    reflectance_path_2026: str | Path,
) -> dict[str, bool]:
    """Validate that two processed reflectance rasters share the same grid."""
    checks = compare_raster_grids(reflectance_path_2017, reflectance_path_2026)
    if not all(checks.values()):
        failed = [name for name, passed in checks.items() if not passed]
        raise ValueError("Grid hasil preprocessing tidak sama: " + ", ".join(failed))
    return checks
