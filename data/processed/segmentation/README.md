# Data Processed — Segmentasi (Tahap 4)

Folder `2017/` dan `2026/` pada direktori ini merupakan output raster **Tahap 4 (Pemrosesan dan Segmentasi)** yang dihasilkan oleh `notebooks/04_segmentation.ipynb` menggunakan modul `src/segmentation.py`.

## Daftar file per tahun (`2017/` dan `2026/`)

Setiap folder tahun berisi tepat tujuh file GeoTIFF bergeoreferensi (`EPSG:32749`, dimensi `1107 × 998` piksel, grid `10 × 10 m`, kompresi `deflate`):

1. `sentinel2_<tahun>_ndwi.tif` — Normalized Difference Water Index `(B3 - B8) / (B3 + B8)` (`float32`, nodata `-9999.0`).
2. `sentinel2_<tahun>_mndwi.tif` — Modified NDWI `(B3 - B11) / (B3 + B11)` (`float32`, nodata `-9999.0`).
3. `sentinel2_<tahun>_ndvi.tif` — Normalized Difference Vegetation Index `(B8 - B4) / (B8 + B4)` (`float32`, nodata `-9999.0`).
4. `sentinel2_<tahun>_water_mask_otsu.tif` — mask biner air hasil metode Otsu global *from scratch* pada MNDWI (`uint8`: `0` = daratan, `1` = air, nodata `255`).
5. `sentinel2_<tahun>_water_mask_sauvola.tif` — mask biner air hasil ambang adaptif lokal Sauvola pada MNDWI (`uint8`: `0` = daratan, `1` = air, nodata `255`).
6. `sentinel2_<tahun>_water_mask_clean.tif` — mask air Otsu setelah pembersihan morfologi (`uint8`: `0` = daratan, `1` = air, nodata `255`).
7. `sentinel2_<tahun>_water_classes.tif` — hasil pelabelan komponen terhubung (`uint8`: `0` = daratan, `1` = laut utama terhubung sisi Barat/Utara AOI, `2` = perairan pedalaman/tambak/saluran, nodata `255`).

## Parameter utama (`DEFAULT_SEGMENTATION_CONFIG`)
- **Indeks utama:** `MNDWI`
- **Jumlah bin Otsu:** `256` (ambang aktual: `0,272009` untuk 2017 dan `0,280710` untuk 2026)
- **Sauvola adaptif lokal:** `window_size = 51`, `k = 0.2`, `r = 0.5`
- **Pembersihan morfologi:** `open_radius = 1`, `close_radius = 1` (disk), `min_water_pixels = 25`, `min_land_pixels = 25`
- **Deteksi sisi laut (`sea_edges`):** `("west", "north")`, `connectivity = 2`

## Reproduksi dan keterbatasan
- Dapat dibangun ulang dari `data/processed/2017/` dan `data/processed/2026/` dengan menjalankan `notebooks/04_segmentation.ipynb`.
- Catatan resolusi: band `B11` pada `MNDWI` memiliki resolusi native 20 m meskipun diekspor pada grid 10 m. Posisi batas air mencerminkan kondisi sesaat pada waktu akuisisi citra (pasang-surut belum diverifikasi).
