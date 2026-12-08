# Notebook PCD

Jalankan notebook secara berurutan. Pilih kernel Python dari virtual environment proyek (`.venv/bin/python`).

1. `01_data_inventory.ipynb` — metadata raster, AOI, CRS, transform, band, dan grid antarwaktu.
2. `02_dataset_exploration.ipynb` — statistik AOI, histogram, komposit True/False Color, dan distribusi SCL. Grafik/tabel disimpan ke `reports/eda/`.
3. `03_preprocessing.ipynb` — cropping AOI, konversi reflektansi, SCL quality mask, validasi grid, dan output untuk segmentasi.

Tahap berikutnya akan ditambahkan setelah anggota kelompok menyelesaikan metode segmentasi, ekstraksi fitur, representasi, dan evaluasi.

Notebook mengimpor fungsi reusable dari `src/`. Jangan menyalin ulang fungsi inti ke banyak notebook tanpa alasan.
