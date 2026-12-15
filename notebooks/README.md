# Notebook PCD

Jalankan notebook secara berurutan. Pilih kernel Python dari virtual environment proyek (`.venv/bin/python`).

1. `01_data_inventory.ipynb` — metadata raster, AOI, CRS, transform, band, dan grid antarwaktu.
2. `02_dataset_exploration.ipynb` — statistik AOI, histogram, komposit True/False Color, dan distribusi SCL. Grafik/tabel disimpan ke `reports/eda/`.
3. `03_preprocessing.ipynb` — cropping AOI, konversi reflektansi, SCL quality mask, validasi grid, dan output untuk segmentasi.
4. `04_segmentation.ipynb` — perhitungan indeks air (NDWI, MNDWI, NDVI), perbandingan segmentasi Otsu *from scratch* vs Sauvola adaptif lokal, uji sensitivitas, pembersihan morfologi, pelabelan komponen, dan deteksi tepi. Output disimpan ke `data/processed/segmentation/` dan `reports/segmentation/`.
5. `05_feature_extraction.ipynb` — luas fisik (`m2`, `ha`), perubahan darat–air (`common_valid`), fitur bentuk & spektral per objek, tekstur GLCM *from scratch*, kontur garis pantai dengan kode rantai Freeman & deskriptor Fourier *from scratch*, serta pengukuran jarak perubahan garis pantai. Output disimpan ke `data/processed/features/` dan `reports/features/`.

6. `06_representation.ipynb` — peta overlay, tabel atribut, signature kontur (`reports/representation/`).
7. `07_analysis.ipynb` — analisis per zona, ketidakpastian, titik referensi, dan evaluasi (`reports/analysis/`).

Notebook mengimpor fungsi reusable dari `src/`. Jangan menyalin ulang fungsi inti ke banyak notebook tanpa alasan.
