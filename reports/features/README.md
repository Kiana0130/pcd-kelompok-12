# Artefak Ekstraksi Fitur (Tahap 5)

Artefak pada folder ini dihasilkan oleh `notebooks/05_feature_extraction.ipynb` menggunakan modul `src/features.py` dengan acuan koordinat `EPSG:32749` (`1 piksel 10 × 10 m = 100 m² = 0,01 ha`).

- `summary.md` — ringkasan temuan numerik luas fisik, transisi darat–air, fitur objek, tekstur GLCM, kontur garis pantai, pergeseran jarak, dan keterbatasan Tahap 5.

## Figures (`figures/`)
- `01_land_water_change_map.png` — peta transisi darat–air pada piksel valid bersama (`common_valid`) antara 2017 dan 2026.
- `02_object_geometry_spectral.png` — distribusi kekompakan (*compactness*) dan luas (`log10 ha`) objek daratan dan perairan pedalaman.
- `03_glcm_texture_analysis.png` — sensitivitas fitur tekstur GLCM (`homogeneity` dan `contrast`) terhadap jumlah tingkat keabuan (`8, 16, 32, 64`).
- `04_chain_code_and_fourier.png` — distribusi arah kode rantai Freeman 8-arah (2017 vs 2026) dan rekonstruksi harmonik deskriptor Fourier (`K=8`, `K=24`) pada garis pantai 2026.
- `05_shoreline_shift_profile.png` — histogram jarak terdekat bertanda garis pantai dan profil pergeseran Timur–Barat per transek 100 m.

Gambar peta transisi memuat atribusi Copernicus untuk data 2017 dan 2026.

## Tables (`tables/`)
- `area_summary_by_year.csv` — luas fisik (`piksel`, `m²`, `ha`, `%`) per kelas untuk 2017 dan 2026.
- `temporal_change_summary.csv` — matriks transisi perubahan darat–air antarwaktu pada `common_valid`.
- `object_features_2017.csv` — fitur geometris dan spektral tiap objek terhubung (`>= 25 piksel`) tahun 2017.
- `object_features_2026.csv` — fitur geometris dan spektral tiap objek terhubung (`>= 25 piksel`) tahun 2026.
- `object_features_summary.csv` — ringkasan jumlah, total luas, median kekompakan, serta rerata `MNDWI` dan `NDVI` per kelas dan tahun.
- `glcm_validation.csv` — validasi matriks GLCM *from scratch* dan 6 properti Haralick terhadap `skimage.feature.graycomatrix` dan `graycoprops`.
- `glcm_class_features.csv` — profil tekstur GLCM rata-rata lintas arah (`levels = 16`) per kelas (`land`, `coastal_sea`, `inland_water`).
- `glcm_levels_sensitivity.csv` — hasil uji sensitivitas tingkat kuantisasi GLCM (`levels = 8, 16, 32, 64`).
- `glcm_distance_angle_sensitivity.csv` — sensitivitas fitur GLCM terhadap jarak piksel (`1..3`) dan arah tunggal (`0°/45°/90°/135°`) per kelas.
- `fourier_parameter_sensitivity.csv` — galat rekonstruksi deskriptor Fourier (RMSE, m) untuk `num_samples` 128/256/512 dan `K` 4–64 harmonik.
- `transect_spacing_sensitivity.csv` — sensitivitas median pergeseran per zona terhadap jarak transek `50/100/200 m`.
- `shoreline_contour_descriptors.csv` — panjang kontur kode rantai Freeman, deviasi DFT vs `np.fft.fft`, dan rasio energi frekuensi rendah deskriptor Fourier.
- `shoreline_distance_summary.csv` — ringkasan statistik jarak terdekat bertanda garis pantai 2017 terhadap 2026 (`m`).
- `shoreline_signed_distances_points.csv` — tabel jarak terdekat bertanda per titik garis pantai 2017 dalam koordinat `EPSG:32749`.
- `shoreline_transects.csv` — pergeseran batas laut Timur–Barat (`m`) per transek 100 m beserta label zona dan arah.
- `shoreline_zone_summary.csv` — rekap pergeseran transek pada zona `Utara`, `Tengah`, dan `Selatan`.

Untuk daftar dan format raster transisi serta berkas vektor GeoJSON garis pantai dan transek, lihat `data/processed/features/README.md`.
