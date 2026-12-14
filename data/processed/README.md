# Data Processed

Folder ini menyimpan seluruh output turunan dari `data/raw/` secara berurutan sesuai pipeline PCD (Tahap 3–5):

```text
data/processed/
├── README.md
├── 2017/                  # Hasil Tahap 3 (preprocessing): reflektansi, SCL, valid_mask
├── 2026/                  # Hasil Tahap 3 (preprocessing): reflektansi, SCL, valid_mask
├── segmentation/          # Hasil Tahap 4 (segmentasi): indeks spektral, mask air, kelas komponen
│   ├── README.md
│   ├── 2017/
│   └── 2026/
└── features/              # Hasil Tahap 5 (ekstraksi fitur): raster transisi & vektor garis pantai
    └── README.md
```

## 1. Output Tahap 3 — Prapemrosesan (`2017/` dan `2026/`)

Raster di folder `2017/` dan `2026/` merupakan hasil Notebook 03 (`notebooks/03_preprocessing.ipynb`).

Untuk setiap tahun terdapat:
- `sentinel2_<tahun>_reflectance_aoi.tif`: lima band reflektansi float32 (B2, B3, B4, B8, B11); nodata `-9999`.
- `sentinel2_<tahun>_scl_aoi.tif`: Scene Classification Layer yang dipertahankan untuk audit.
- `sentinel2_<tahun>_valid_mask.tif`: mask biner; 1 = SCL 4/5/6 dipertahankan, 0 = dikeluarkan.

### Parameter pemrosesan
- AOI: `data/aoi/aoi_demak_timbulsloko.geojson`, diasumsikan EPSG:4326.
- CRS output: EPSG:32749.
- Grid output: 10 m.
- Faktor skala reflektansi: DN / 10000.
- Kelas SCL dipertahankan: 4 (vegetation), 5 (not vegetated), 6 (water).
- Kelas lain dikeluarkan dari valid mask.

### Ringkasan hasil aktual
| Tahun | Piksel AOI | Piksel valid | Persentase valid |
|---|---:|---:|---:|
| 2017 | 1.099.163 | 1.015.396 | 92,38% |
| 2026 | 1.099.163 | 1.038.807 | 94,51% |

## 2. Output Tahap 4 — Segmentasi (`segmentation/`)

Dihasilkan oleh `notebooks/04_segmentation.ipynb` ke subfolder `segmentation/2017/` dan `segmentation/2026/` (indeks `NDWI`, `MNDWI`, `NDVI`, mask biner Otsu/Sauvola/bersih, serta peta kelas `water_classes.tif`). Rincian lengkap dan parameter berada pada `data/processed/segmentation/README.md`.

## 3. Output Tahap 5 — Ekstraksi Fitur (`features/`)

Dihasilkan oleh `notebooks/05_feature_extraction.ipynb` ke subfolder `features/` (`land_water_change_2017_2026.tif`, `shoreline_2017.geojson`, `shoreline_2026.geojson`, dan `shoreline_transects_2017_2026.geojson`). Rincian lengkap format dan atribut berada pada `data/processed/features/README.md`.

## Aturan Reproduksi dan Git
- Jalankan notebook secara berurutan: `03_preprocessing.ipynb` -> `04_segmentation.ipynb` -> `05_feature_extraction.ipynb`.
- File raster `*.tif` diabaikan oleh `.gitignore` agar repositori tetap ringan; file `README.md` dan vektor `*.geojson` dilacak di Git.

## Keterbatasan
B11 dan SCL memiliki resolusi native 20 m, walaupun grid ekspor/output 10 m. Valid mask adalah quality mask awal, bukan ground truth darat–air. Kondisi pasang-surut belum dikoreksi.
