# Artefak EDA

Artefak pada folder ini dihasilkan oleh `notebooks/02_dataset_exploration.ipynb` dan dihitung pada piksel yang berada di dalam poligon AOI.

## Figures
- `01_true_color_comparison.png` — True Color B4-B3-B2 untuk kedua tanggal.
- `02_false_color_comparison.png` — False Color B8-B4-B3.
- `03_band_histograms_by_year.png` — histogram band B2, B3, B4, B8, B11 untuk masing-masing tahun.
- `04_histogram_comparison.png` — perbandingan distribusi antarwaktu.
- `05_scl_distribution.png` — distribusi persentase kelas SCL dalam AOI.
- `06_scl_maps.png` — visualisasi spasial SCL di dalam AOI.

Semua gambar memuat atribusi Copernicus untuk data 2017 dan 2026.

## Tables
- `band_statistics_aoi_dn.csv` — statistik DN band spektral pada piksel AOI.
- `scl_distribution_aoi.csv` — jumlah dan persentase kelas SCL di AOI.
- `scl_quality_summary_aoi.csv` — ringkasan cloud SCL kelas 8–10, cloud shadow kelas 3, kelas water, dan unclassified.

Nilai histogram/statistik adalah DN/value tersimpan GeoTIFF. Jangan menyebutnya reflektansi sebelum faktor skala diterapkan. Cloud percentage AOI dihitung dari SCL kelas 8–10, sedangkan cloud cover scene berasal dari metadata scene; keduanya berbeda.
