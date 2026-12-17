# Titik Referensi (Ground Truth) — SUDAH DILABEL

`reference_points.csv` berisi 150 titik, dibuat oleh `notebooks/07_analysis.ipynb` (`seed = 42`, EPSG:32749), dan **sudah dilabel manual** (anotator: Ariel; sumber: Sentinel-2 L2A visual; 2017 air 96/darat 54, 2026 air 97/darat 53):
- 100 titik `acak_spasial`: satu titik acak per sel grid 10 × 10 pada AOI (tidak memakai hasil segmentasi).
- 50 titik `transisi`: acak pada piksel valid yang berjarak ≤ 100 m dari batas kelas **SCL Water (6) produk Sentinel-2 L2A** tahun 2017/2026 — bukan dari garis pantai hasil segmentasi — agar kerangka sampling tidak bergantung pada metode yang dievaluasi. Dilaporkan terpisah dari strata acak.

## Cara melabel (dilakukan manusia)
1. Buka `reference_points.csv` di QGIS (X = `easting_m`, Y = `northing_m`, EPSG:32749) atau Google Earth (`lat`, `lon`).
2. Lihat komposit true/false color scene yang sama untuk tiap tahun. **Jangan membuka mask segmentasi.**
3. Isi `label_2017` dan `label_2026` dengan `darat`, `air`, atau `ragu`. Isi `anotator`, `sumber_label`, `catatan`.
4. Jalankan ulang `notebooks/07_analysis.ipynb`; metrik ditulis ke `reports/analysis/tables/accuracy_metrics.csv`.

Hasil saat ini: akurasi Otsu 0,910 (2017) / 0,888 (2026), IoU 0,874 / 0,843; Sauvola 0,552 / 0,483 (IoU 0,363 / 0,288). Ringkasan dan keterbatasan ada di `reports/analysis/summary.md` bagian 3. Keterbatasan: anotator tunggal dan label dari citra Sentinel-2 yang sama.

Keterbatasan yang harus ditulis di laporan: label dari citra Sentinel-2 yang sama tidak sepenuhnya independen terhadap sensor; resolusi 10 m membuat piksel campuran sulit dilabel; pasang-surut tidak terverifikasi. Jika tersedia citra resolusi tinggi bertanggal dekat, gunakan sebagai sumber label dan catat tanggalnya. Anotasi sebaiknya oleh minimal dua orang; catat kesepakatan antar-anotator.
