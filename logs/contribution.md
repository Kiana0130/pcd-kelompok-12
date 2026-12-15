# Log Kontribusi Kelompok

Catat aktivitas pada minggu berjalan, hasil yang dihasilkan, dan tautan commit/PR setelah perubahan dipush. Jangan mengisi nama atau username anggota tanpa konfirmasi.

| Tanggal/Minggu | Anggota | Pekerjaan | Bukti (commit/tautan) | Catatan |
|---|---|---|---|---|
| 9 Desember 2026 | Anggota 1 (Orang 1) | Inventarisasi dan validasi raster/AOI; dokumentasi scene Sentinel-2; EDA; preprocessing crop AOI dan quality mask SCL; penyusunan modul reusable serta dokumentasi output | Menunggu commit/push | Tahap 1–3; output preprocessing 2017 dan 2026 tersedia; evaluasi ground truth dan segmentasi belum dikerjakan |
| 14 Desember 2026 | Anggota 2 (Orang 2) | Implementasi dan eksekusi Tahap 4 (`src/segmentation.py`, `notebooks/04_segmentation.ipynb`) dan Tahap 5 (`src/features.py`, `notebooks/05_feature_extraction.ipynb`) pada data riil Sentinel-2 2017 & 2026, termasuk algoritma *from scratch* (Otsu, GLCM+Haralick, Freeman chain code, Fourier descriptors), uji sensitivitas, uji unit (16/16 lulus), serta ringkasan temuan | Menunggu commit/push | Tahap 4–5 selesai dieksekusi pada data riil (`reports/segmentation/summary.md`, `reports/features/summary.md`); output GeoTIFF & GeoJSON siap untuk Tahap 6–7 |
| 15 Desember 2026 | Anggota 3 (Orang 3) | Tahap 6–7 dibantu AI: `src/representation.py`, `src/analysis.py`, notebook 06–07, peta overlay, tabel atribut, analisis ketidakpastian, rancangan 150 titik referensi, `tests/test_analysis.py` | Menunggu commit/push | Evaluasi ground truth belum dihitung: label manual belum ada. Perlu ditinjau anggota sebelum dinyatakan selesai |
