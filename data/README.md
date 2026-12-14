# Data Proyek

## Penempatan

- `raw/`: GeoTIFF Sentinel-2 sumber. File mentah tidak diedit.
- `aoi/`: AOI resmi kelompok dalam GeoJSON.
- `processed/`: hasil turunan pipeline yang dapat dibuat ulang dari `raw/`, mencakup raster preprocessing Tahap 3 (`2017/`, `2026/`), hasil segmentasi Tahap 4 (`segmentation/`), serta raster perubahan dan vektor garis pantai Tahap 5 (`features/`). Lihat `data/processed/README.md`.
- `ground_truth/`: titik/poligon referensi independen untuk evaluasi tahap akhir.

## Data sumber saat ini

- `raw/demak_s2_awal.tif`: Sentinel-2A, 27 Agustus 2017, 02:59:52 UTC.
- `raw/demak_s2_2026.tif`: Sentinel-2B, 25 Agustus 2026, 02:59:49 UTC.
- `aoi/aoi_demak_timbulsloko.geojson`: AOI yang digunakan seluruh tahap.

Koleksi Earth Engine: `COPERNICUS/S2_SR_HARMONIZED`. Product ID dan metadata scene lengkap berada di `reports/scene_inventory.csv`.

## Aturan

Preview RGB hanya untuk inspeksi visual; bukan input analisis kuantitatif. Jangan mengubah file sumber secara in-place. Jika GeoTIFF disimpan di Google Drive, tuliskan tautan, nama file, checksum, dan langkah unduh di sini. Jangan menyimpan kredensial atau token.
