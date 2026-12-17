"""Tahap 7: analisis perubahan, ketidakpastian, dan evaluasi terhadap titik referensi."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from rasterio.warp import transform
from scipy.ndimage import binary_dilation, distance_transform_edt
from shapely.geometry import Point

from .representation import MAP_CRS

LABELS = {"air": 1, "darat": 0}
YEARS = (2017, 2026)


def transect_summary(transects: pd.DataFrame) -> pd.DataFrame:
    """Ringkas pergeseran transek (positif = ke Timur/darat = mundur).

    Zona Selatan dipisah karena tanggul/struktur baru mengubah sisi mana yang dianggap laut.
    """
    groups = {
        "Utara": transects.zone == "Utara",
        "Tengah": transects.zone == "Tengah",
        "Selatan": transects.zone == "Selatan",
        "Utara+Tengah": transects.zone.isin(["Utara", "Tengah"]),
        "Semua": np.ones(len(transects), dtype=bool),
    }
    rows = []
    for name, mask in groups.items():
        v = transects.loc[mask, "shift_east_m"]
        rows.append({"zona": name, "n": len(v), "median_m": v.median(), "rerata_m": v.mean(),
                     "p25_m": v.quantile(0.25), "p75_m": v.quantile(0.75),
                     "persen_mundur": 100.0 * (v > 0).mean()})
    return pd.DataFrame(rows)


def net_change_threshold_uncertainty(sensitivity: pd.DataFrame, base_net_ha: float,
                                     offset: float = 0.05) -> pd.DataFrame:
    """Perkiraan dampak geseran ambang Otsu terhadap perubahan bersih daratan.

    Pendekatan: delta luas darat = -delta luas air (sebelum morfologi), diterapkan pada
    perubahan bersih dasar. Ini perkiraan orde besar, bukan selang kepercayaan.
    """
    delta = {(int(r.year), round(float(r.offset), 3)): float(r.delta_ha_vs_base)
             for r in sensitivity.itertuples()}
    rows = []
    for o17 in (-offset, 0.0, offset):
        for o26 in (-offset, 0.0, offset):
            net = base_net_ha - (delta[(2026, round(o26, 3))] - delta[(2017, round(o17, 3))])
            rows.append({"offset_2017": o17, "offset_2026": o26, "perubahan_bersih_darat_ha": net})
    return pd.DataFrame(rows)


def scl_water_boundary_mask(scl: np.ndarray, buffer_m: float = 0.0, pixel_size_m: float = 10.0) -> np.ndarray:
    """Pixels valid di sekitar batas kelas SCL Water (6) berdasarkan produk L2A.

    Stratum transisi titik referensi harus **independen dari mask segmentasi** yang akan
    dievaluasi, sehingga zona transisi diambil dari kelas SCL Water (kode 6) milik produk
    Sentinel-2 L2A (bukan dari mask Otsu/Sauvola). Bila ``buffer_m`` > 0, zona mencakup
    piksel valid yang berjarak <= ``buffer_m`` dari batas air SCL.
    """
    scl = np.asarray(scl)
    valid = np.isin(scl, (4, 5, 6))
    water = valid & (scl == 6)
    land_valid = valid & ~water
    # Piksel air SCL yang bersebelahan dengan daratan SCL valid (bukan tepi AOI/nodata).
    boundary = water & binary_dilation(land_valid, structure=np.ones((3, 3), dtype=bool), border_value=0)
    if buffer_m <= 0:
        return boundary
    dist = distance_transform_edt(~boundary) * float(pixel_size_m)
    return valid & (dist <= float(buffer_m))


def sample_reference_points(aoi, scl_layers=None, n_spatial: int = 100, n_transition: int = 50,
                            buffer_m: float = 100.0, seed: int = 42) -> pd.DataFrame:
    """Rancang titik referensi TANPA label: acak spasial (grid) + zona transisi pantai.

    ``scl_layers`` adalah daftar pasangan ``(scl_array, transform)`` raster SCL AOI untuk
    tiap tahun (kelas 4/5/6 valid). Zona transisi diambil dari batas kelas SCL Water (6)
    sehingga stratum ini tidak mengikuti hasil segmentasi yang akan dievaluasi.
    """
    rng = np.random.default_rng(seed)
    side = int(round(np.sqrt(n_spatial)))
    if side * side != n_spatial:
        raise ValueError("n_spatial harus kuadrat sempurna.")
    if scl_layers is None or len(scl_layers) == 0:
        raise ValueError("scl_layers (raster SCL AOI tiap tahun) wajib diisi untuk stratum transisi.")
    minx, miny, maxx, maxy = aoi.bounds
    dx, dy = (maxx - minx) / side, (maxy - miny) / side

    def draw(x0, x1, y0, y1, region):
        for _ in range(100_000):
            p = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
            if region.contains(p):
                return p
        raise ValueError("Tidak bisa mengambil titik di dalam wilayah.")

    points = [("acak_spasial", draw(minx + i * dx, minx + (i + 1) * dx,
                                    miny + j * dy, miny + (j + 1) * dy, aoi))
              for i in range(side) for j in range(side)]

    shapes = {np.asarray(scl).shape for scl, _ in scl_layers}
    if len(shapes) != 1:
        raise ValueError("Semua layer SCL harus memiliki dimensi yang sama.")
    zone = None
    for scl, aff in scl_layers:
        z = scl_water_boundary_mask(scl, buffer_m=buffer_m, pixel_size_m=float(abs(aff.a)))
        zone = z if zone is None else (zone | z)
    if zone is None or not np.any(zone):
        raise ValueError("Tidak ada piksel zona transisi pada layer SCL yang diberikan.")

    pixels = np.argwhere(zone)
    picks = rng.choice(pixels.shape[0], size=min(n_transition, pixels.shape[0]), replace=False)
    tr = scl_layers[0][1]
    for r, c in pixels[picks]:
        x = tr.a * (c + 0.5) + tr.b * (r + 0.5) + tr.c
        y = tr.d * (c + 0.5) + tr.e * (r + 0.5) + tr.f
        points.append(("transisi", Point(float(x), float(y))))

    xs, ys = [p.x for _, p in points], [p.y for _, p in points]
    lon, lat = transform(MAP_CRS, "EPSG:4326", xs, ys)
    df = pd.DataFrame({"id": np.arange(1, len(points) + 1), "stratum": [s for s, _ in points],
                       "easting_m": np.round(xs, 1), "northing_m": np.round(ys, 1),
                       "lon": np.round(lon, 6), "lat": np.round(lat, 6)})
    for col in ("label_2017", "label_2026", "anotator", "sumber_label", "catatan"):
        df[col] = ""
    return df


def binary_metrics(reference, predicted) -> dict[str, float]:
    """Confusion matrix dan metrik biner (kelas positif = air = 1), ditulis dari definisi."""
    ref, pred = np.asarray(reference), np.asarray(predicted)
    if ref.shape != pred.shape or ref.size == 0:
        raise ValueError("reference dan predicted harus sama panjang dan tidak kosong.")
    tp = int(np.sum((ref == 1) & (pred == 1)))
    fp = int(np.sum((ref == 0) & (pred == 1)))
    fn = int(np.sum((ref == 1) & (pred == 0)))
    tn = int(np.sum((ref == 0) & (pred == 0)))

    def ratio(a, b):
        return a / b if b else float("nan")

    return {"n": int(ref.size), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "akurasi": ratio(tp + tn, ref.size), "presisi": ratio(tp, tp + fp),
            "recall": ratio(tp, tp + fn), "f1": ratio(2 * tp, 2 * tp + fp + fn),
            "iou": ratio(tp, tp + fp + fn)}


def evaluate_reference(points: pd.DataFrame, root: str | Path) -> pd.DataFrame:
    """Bandingkan label manual dengan mask Otsu bersih dan Sauvola.

    Mengembalikan tabel kosong bila belum ada label. Titik berlabel kosong/"ragu" atau jatuh
    pada nodata dilewati dan jumlahnya dilaporkan.
    """
    import rasterio

    rows = []
    for year in YEARS:
        text = points[f"label_{year}"].fillna("").astype(str).str.strip().str.lower()
        unknown = sorted(set(text) - set(LABELS) - {"", "ragu"})
        if unknown:
            raise ValueError(f"Label {year} tidak dikenal: {unknown} (pakai darat/air/ragu).")
        used = points[text.isin(LABELS)]
        if used.empty:
            continue
        truth = text[text.isin(LABELS)].map(LABELS).to_numpy()
        for method in ("clean", "sauvola"):
            path = (Path(root) / "data/processed/segmentation" / str(year)
                    / f"sentinel2_{year}_water_mask_{method}.tif")
            if not path.is_file():
                raise FileNotFoundError(f"{path} belum ada; jalankan notebook 04 dahulu.")
            with rasterio.open(path) as src:
                xy = list(zip(used.easting_m, used.northing_m))
                pred = np.array([v[0] for v in src.sample(xy)])
            ok = np.isin(pred, [0, 1])
            for stratum in ("semua", *sorted(used.stratum.unique())):
                m = ok if stratum == "semua" else ok & (used.stratum == stratum).to_numpy()
                if m.any():
                    rows.append({"tahun": year, "metode": method, "stratum": stratum,
                                 "dilewati_nodata": int((~ok).sum()),
                                 **binary_metrics(truth[m], pred[m])})
    return pd.DataFrame(rows)
