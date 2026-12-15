# Titik Referensi (Ground Truth) — BELUM DILABEL

`reference_points.csv` berisi 150 titik tanpa label, dibuat oleh `notebooks/07_analysis.ipynb` (`seed = 42`, EPSG:32749):
- 100 titik `acak_spasial`: satu titik acak per sel grid 10 × 10 pada AOI (tidak memakai hasil segmentasi).
- 50 titik `transisi`: acak dalam jarak 100 m dari garis pantai 2017 atau 2026, agar area ambigu terwakili. Dilaporkan terpisah dari strata acak.

## Cara melabel (dilakukan manusia)
1. Buka `reference_points.csv` di QGIS (X = `easting_m`, Y = `northing_m`, EPSG:32749) atau Google Earth (`lat`, `lon`).
2. Lihat komposit true/false color scene yang sama untuk tiap tahun. **Jangan membuka mask segmentasi.**
3. Isi `label_2017` dan `label_2026` dengan `darat`, `air`, atau `ragu`. Isi `anotator`, `sumber_label`, `catatan`.
4. Jalankan ulang `notebooks/07_analysis.ipynb`; metrik ditulis ke `reports/analysis/tables/accuracy_metrics.csv`.

Keterbatasan yang harus ditulis di laporan: label dari citra Sentinel-2 yang sama tidak sepenuhnya independen terhadap sensor; resolusi 10 m membuat piksel campuran sulit dilabel; pasang-surut tidak terverifikasi. Jika tersedia citra resolusi tinggi bertanggal dekat, gunakan sebagai sumber label dan catat tanggalnya. Anotasi sebaiknya oleh minimal dua orang; catat kesepakatan antar-anotator.
