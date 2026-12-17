"""Tahap 6: representasi (peta garis pantai) dan deskripsi (tabel atribut, signature)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from rasterio.warp import transform_geom
from shapely.geometry import shape

MAP_CRS = "EPSG:32749"
DATES = {2017: "27 Agustus 2017", 2026: "25 Agustus 2026"}
COLORS = {2017: "#e66100", 2026: "#1a1aff"}
ATTRIBUTION = "Contains modified Copernicus Sentinel data 2017 and 2026"


def load_geometry(path: str | Path, dst_crs: str = MAP_CRS):
    """Muat fitur pertama GeoJSON (EPSG:4326) sebagai geometri Shapely pada ``dst_crs``."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    geom = shape(transform_geom("EPSG:4326", dst_crs, data["features"][0]["geometry"]))
    if geom.is_empty or not geom.is_valid:
        raise ValueError(f"Geometri tidak valid: {path}")
    return geom


def centroid_signature(line, n_samples: int = 256) -> tuple[np.ndarray, np.ndarray]:
    """Signature kontur: jarak (m) tiap titik berjarak sama terhadap centroid titik sampel."""
    if n_samples < 2 or line.length <= 0:
        raise ValueError("Butuh garis dengan panjang > 0 dan n_samples >= 2.")
    fraction = np.linspace(0.0, 1.0, n_samples)
    points = np.array([line.interpolate(f, normalized=True).coords[0] for f in fraction])
    return fraction, np.linalg.norm(points - points.mean(axis=0), axis=1)


def shoreline_attributes(lines: dict, aoi) -> pd.DataFrame:
    """Tabel atribut garis pantai dalam satuan fisik."""
    rows = []
    for year, line in sorted(lines.items()):
        start, end = np.array(line.coords[0]), np.array(line.coords[-1])
        chord = float(np.linalg.norm(end - start))
        minx, miny, maxx, maxy = line.bounds
        rows.append({
            "tahun": year,
            "tanggal_citra": DATES.get(year, str(year)),
            "panjang_km": line.length / 1000.0,
            "jarak_ujung_ke_ujung_km": chord / 1000.0,
            "sinuositas": line.length / chord if chord > 0 else np.nan,
            "rentang_timur_barat_km": (maxx - minx) / 1000.0,
            "rentang_utara_selatan_km": (maxy - miny) / 1000.0,
            "panjang_dalam_aoi_km": line.intersection(aoi.buffer(10)).length / 1000.0,
            "geometri_valid": bool(line.is_valid),
        })
    return pd.DataFrame(rows)


def true_color(path: str | Path):
    """Baca reflektansi Tahap 3 (urutan B2,B3,B4,B8,B11) menjadi RGB dan extent peta."""
    import rasterio

    with rasterio.open(path) as src:
        if str(src.crs) != MAP_CRS or src.count < 3:
            raise ValueError(f"Raster harus {MAP_CRS} dengan >= 3 band: {path}")
        rgb = src.read([3, 2, 1], masked=True).astype("float64")
        b = src.bounds
    rgb = np.clip(rgb.filled(np.nan) / 0.3, 0, 1)  # peregangan tetap agar kedua tahun sebanding
    rgb = np.nan_to_num(np.moveaxis(rgb, 0, -1), nan=1.0)
    return rgb, (b.left, b.right, b.bottom, b.top)


def plot_shoreline_map(lines: dict, aoi, output: str | Path, background: str | Path | None = None,
                       scale_km: float = 2.0):
    """Peta overlay garis pantai dengan legenda, skala, arah utara, CRS, dan atribusi."""
    fig, ax = plt.subplots(figsize=(9, 9.6))
    if background is not None:
        rgb, extent = true_color(background)
        ax.imshow(rgb, extent=extent)
    ax.plot(*aoi.exterior.xy, color="black", lw=1, ls="--", label="Batas AOI")
    for year, line in sorted(lines.items()):
        ax.plot(*line.xy, color=COLORS.get(year, "black"), lw=1.1, label=f"Garis pantai {DATES.get(year, year)}")
    minx, miny, maxx, maxy = aoi.bounds
    x0, y0 = minx + 500, miny + 500
    ax.plot([x0, x0 + scale_km * 1000], [y0, y0], color="black", lw=4)
    ax.text(x0 + scale_km * 500, y0 + 180, f"{scale_km:g} km", ha="center")
    ax.annotate("U", xy=(maxx - 600, maxy - 300), xytext=(maxx - 600, maxy - 1400),
                ha="center", fontsize=14, arrowprops={"arrowstyle": "-|>", "color": "black"})
    ax.set_aspect("equal")
    ax.set_xlabel(f"Easting (m), {MAP_CRS}")
    ax.set_ylabel(f"Northing (m), {MAP_CRS}")
    ax.ticklabel_format(style="plain", useOffset=False)
    ax.set_title("Garis pantai Timbulsloko, Demak: 2017 dan 2026")
    ax.legend(loc="upper left", fontsize=9)
    fig.text(0.5, 0.01, ATTRIBUTION, ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.025, 1, 1))
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=170)
    return fig
