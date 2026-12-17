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

## Tautan data (Google Drive)

Folder: https://drive.google.com/drive/folders/1cVT4nV58Cm1Ci9oJnGfKSDeHUOwAquSn (`PCD_Demak_2026`)

| Berkas | Ukuran | SHA-256 | Penempatan |
|---|---|---|---|
| `demak_s2_awal.tif` | 9,4 MB | `422450b0e5f5202b30229698d7dae8699dbbe86b91b513ed7b951e72e3f39da2` | `data/raw/demak_s2_awal.tif` |
| `demak_s2_2026.tif` | 9,8 MB | `88d09c093b28dc7d1f93acd065f4dfec9adc1cb72b3acb1d42e7d9d71cd7e9cb` | `data/raw/demak_s2_2026.tif` |

Folder Drive juga berisi salinan raster hasil olahan (`segmentation/2017`, `segmentation/2026`, `features/land_water_change_2017_2026.tif`) serta `preview_2017.png` dan `preview_2026.png` (pratinjau visual, bukan input analisis).

Langkah unduh:
1. Buka tautan folder Drive di atas, unduh `demak_s2_awal.tif` dan `demak_s2_2026.tif`.
2. Salin ke `data/raw/` dengan nama yang sama.
3. Verifikasi checksum: `sha256sum data/raw/demak_s2_*.tif` harus sama dengan tabel di atas.
4. Jalankan notebook 01–07 secara berurutan; raster `data/processed/` akan dibangun ulang dari `data/raw/`.

## Aturan

Preview RGB hanya untuk inspeksi visual; bukan input analisis kuantitatif. Jangan mengubah file sumber secara in-place. Jika GeoTIFF disimpan di Google Drive, tuliskan tautan, nama file, checksum, dan langkah unduh di sini. Jangan menyimpan kredensial atau token.
