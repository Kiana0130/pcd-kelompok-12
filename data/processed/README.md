# Data Processed

Raster di folder `2017/` dan `2026/` merupakan hasil Notebook 03.

Untuk setiap tahun terdapat:
- `sentinel2_<tahun>_reflectance_aoi.tif`: lima band reflektansi float32 (B2, B3, B4, B8, B11); nodata `-9999`.
- `sentinel2_<tahun>_scl_aoi.tif`: Scene Classification Layer yang dipertahankan untuk audit.
- `sentinel2_<tahun>_valid_mask.tif`: mask biner; 1 = SCL 4/5/6 dipertahankan, 0 = dikeluarkan.

## Parameter pemrosesan
- AOI: `data/aoi/aoi_demak_timbulsloko.geojson`, diasumsikan EPSG:4326.
- CRS output: EPSG:32749.
- Grid output: 10 m.
- Faktor skala reflektansi: DN / 10000.
- Kelas SCL dipertahankan: 4 (vegetation), 5 (not vegetated), 6 (water).
- Kelas lain dikeluarkan dari valid mask.

## Ringkasan hasil aktual
| Tahun | Piksel AOI | Piksel valid | Persentase valid |
|---|---:|---:|---:|
| 2017 | 1.099.163 | 1.015.396 | 92,38% |
| 2026 | 1.099.163 | 1.038.807 | 94,51% |

## Keterbatasan
B11 dan SCL memiliki resolusi native 20 m, walaupun grid ekspor/output 10 m. Valid mask adalah quality mask awal, bukan ground truth darat–air. Kondisi pasang-surut belum dikoreksi. Output dapat direproduksi dengan menjalankan `notebooks/03_preprocessing.ipynb`.
