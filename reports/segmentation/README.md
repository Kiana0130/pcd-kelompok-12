# Artefak Segmentasi (Tahap 4)

Artefak pada folder ini dihasilkan oleh `notebooks/04_segmentation.ipynb` menggunakan modul `src/segmentation.py` dan dihitung hanya pada piksel valid (SCL 4, 5, dan 6) di dalam AOI Timbulsloko.

- `summary.md` — ringkasan temuan numerik, perbandingan metode, uji sensitivitas, dan keterbatasan Tahap 4.

## Figures (`figures/`)
- `01_water_indices_and_histograms.png` — peta spasial `MNDWI` dan perbandingan histogram `MNDWI` vs `NDWI` untuk 2017 dan 2026.
- `02_otsu_variance_curve.png` — histogram `MNDWI` ternormalisasi dan kurva varians antarkelas Otsu *from scratch*.
- `03_segmentation_method_comparison.png` — perbandingan visual mask air Otsu Global (`MNDWI`) vs Sauvola Adaptif Lokal serta peta selisih kategori.
- `04_parameter_sensitivity.png` — kurva uji sensitivitas pergeseran ambang Otsu dan radius kernel morfologi.
- `05_components_and_edges.png` — peta kelas komponen (`0=Daratan`, `1=Laut Utama`, `2=Tambak/Pedalaman`) dan magnitudo gradien tepi Sobel.

Semua gambar raster memuat atribusi Copernicus untuk data 2017 dan 2026.

## Tables (`tables/`)
- `index_statistics.csv` — statistik deskriptif (`min`, `p2`, `median`, `mean`, `p98`, `max`) untuk `NDWI`, `MNDWI`, dan `NDVI` pada piksel valid.
- `otsu_validation.csv` — pencocokan ambang dan mask Otsu *from scratch* terhadap `skimage.filters.threshold_otsu`.
- `segmentation_method_comparison.csv` — perbandingan kuantitatif (`agreement_pct`, `iou`, `dice_f1`, `cohen_kappa`) antara Otsu (`MNDWI`), Sauvola lokal, ambang tetap `0`, dan Otsu (`NDWI`).
- `threshold_sensitivity.csv` — sensitivitas luas air dan IoU terhadap pergeseran ambang Otsu ($\pm 0{,}05$ s.d. $\pm 0{,}10$).
- `morphology_sensitivity.csv` — sensitivitas luas air dan jumlah komponen terhadap radius disk morfologi (`0..3` piksel).
- `sauvola_parameter_sensitivity.csv` — sensitivitas Sauvola terhadap `window_size` (`31..101`) dan `k` (`0,1..0,3`) dibandingkan Otsu.
- `otsu_nbins_sensitivity.csv` — sensitivitas ambang dan luas air Otsu terhadap jumlah bin histogram (`64, 128, 256, 512`).
- `min_object_pixels_sensitivity.csv` — sensitivitas luas air dan jumlah komponen terhadap ambang ukuran objek minimum (`0..50` piksel).
- `component_summary.csv` — rekap komponen air, luas per kelas (`ha`), dan status deteksi sisi laut (`fallback_used`).

Untuk daftar dan format berkas raster GeoTIFF hasil segmentasi, lihat `data/processed/segmentation/README.md`.
