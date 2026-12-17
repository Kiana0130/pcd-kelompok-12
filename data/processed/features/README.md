# Data Processed — Ekstraksi Fitur (Tahap 5)

Direktori ini berisi produk raster perubahan darat–air dan kontur vektor garis pantai hasil **Tahap 5 (Ekstraksi Fitur)** yang dihasilkan oleh `notebooks/05_feature_extraction.ipynb` menggunakan modul `src/features.py` untuk dipakai pada Tahap 6–7.

## Daftar berkas pada folder ini

1. `land_water_change_2017_2026.tif` (raster `uint8`, `EPSG:32749`, dimensi `1107 × 998` piksel, grid `10 × 10 m`, nodata `255`):
   - `0`: Daratan tetap (`stable_land`)
   - `1`: Perairan tetap (`stable_water`)
   - `2`: Daratan -> Perairan (`land_to_water`, indikasi genangan/abrasi)
   - `3`: Perairan -> Daratan (`water_to_land`, indikasi akresi/surut/reklamasi)
   - `255`: Tidak valid pada salah satu atau kedua tanggal (di luar `common_valid`)
   - *Catatan:* diabaikan oleh `.gitignore` (`*.tif`) dan dapat dibuat ulang oleh Notebook 05.
2. `shoreline_2017.geojson` (`FeatureCollection` GeoJSON `LineString`, RFC 7946 `EPSG:4326`):
   - Kontur terluar garis pantai utama 27 Agustus 2017 (hasil Moore boundary tracing, `4.884` piksel, panjang `59,48 km`); properti: `year`, `length_km`, `source_crs` (`EPSG:32749`).
3. `shoreline_2026.geojson` (`FeatureCollection` GeoJSON `LineString`, RFC 7946 `EPSG:4326`):
   - Kontur terluar garis pantai utama 25 Agustus 2026 (hasil Moore boundary tracing, `3.773` piksel, panjang `45,83 km`); properti: `year`, `length_km`, `source_crs` (`EPSG:32749`).
4. `shoreline_transects_2017_2026.geojson` (`FeatureCollection` GeoJSON `LineString`, RFC 7946 `EPSG:4326`):
   - `95` garis transek Timur–Barat setiap `100 m` sepanjang sumbu Utara–Selatan; properti tiap fitur: `row`, `northing_m`, `easting_2017_m`, `easting_2026_m`, `shift_east_m`, `zone` (`Utara`/`Tengah`/`Selatan`), `direction`, `source_crs` (`EPSG:32749`).

## Satuan fisik dan reproduksi
- Konversi luas pada CRS raster `EPSG:32749`: `1 piksel (10 × 10 m) = 100 m² = 0,01 ha`.
- Perhitungan transisi hanya menggunakan piksel valid bersama (`common_valid = valid_2017 & valid_2026`, `987.566` piksel = `9.875,66 ha`) agar perbedaan cakupan awan/SCL-7 antar-tahun tidak membiaskan hasil.
- Dapat dibangun ulang dari output Tahap 3 dan Tahap 4 dengan menjalankan `notebooks/05_feature_extraction.ipynb`.

## Keterbatasan
Perubahan batas air maupun pergeseran garis pantai pada berkas ini belum dikoreksi pasang-surut dan belum divalidasi dengan *ground truth* independen (Tahap 7).
