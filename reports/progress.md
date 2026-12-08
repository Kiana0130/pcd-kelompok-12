# Laporan Progres

## 1. Akuisisi dan inventarisasi scene

Data utama menggunakan koleksi `COPERNICUS/S2_SR_HARMONIZED`:

- 2017: Sentinel-2A, 27 Agustus 2017 pukul 02:59:52 UTC.
- 2026: Sentinel-2B, 25 Agustus 2026 pukul 02:59:49 UTC.
- Kedua citra berada pada CRS EPSG:32749 dengan grid ekspor 10 m dan enam band (B2, B3, B4, B8, B11, SCL).
- Product ID, cloud cover scene, cloud percentage AOI berbasis SCL, resolusi native, dan sumber dicatat di `scene_inventory.csv`.

Catatan: B11 dan SCL memiliki resolusi native 20 m. AOI akuisisi berbentuk rectangle dan telah diperiksa sama dengan geometri GeoJSON proyek.

## 2. Eksplorasi dataset

- Komposit True Color dan False Color dibuat untuk kedua periode.
- Histogram lima band spektral dihitung hanya pada piksel di dalam AOI.
- Distribusi SCL dihitung pada AOI; kelas low probability cloud/unclassified (7) perlu dikeluarkan dari quality mask.
- Artefak gambar dan tabel disimpan ke `reports/eda/`.

## 3. Prapemrosesan

- Kedua citra dipotong menggunakan AOI GeoJSON.
- Faktor skala reflektansi 10.000 diterapkan.
- Quality mask mempertahankan SCL 4, 5, dan 6.
- Tahun 2017: 1.015.396 dari 1.099.163 piksel AOI valid (92,38%).
- Tahun 2026: 1.038.807 dari 1.099.163 piksel AOI valid (94,51%).
- Grid kedua raster output identik; output terdiri dari reflectance, SCL, dan valid mask untuk masing-masing tahun.

## 4. Status segmentasi dan evaluasi

Tahap 4–7 belum diselesaikan pada checkpoint ini. Belum ada hasil final luas abrasi, jarak kemunduran garis pantai, maupun metrik evaluasi ground truth. Angka eksperimen lama yang belum tervalidasi tidak boleh dipakai sebagai hasil penelitian.

## 5. Kendala dan risiko

- Perbedaan pasang-surut dan kondisi perairan dapat menggeser batas air.
- SCL kelas 7 (low probability cloud/unclassified) cukup besar pada citra 2017 dan 2026.
- B11 dan SCL beresolusi native 20 m meski grid ekspor 10 m.
- Ground truth 100–200 titik/poligon masih perlu disiapkan secara independen.
- Hasil segmentasi perlu membedakan laut, tambak, saluran, air keruh, dan area daratan.

## 6. Rencana kerja berikutnya

1. Serahkan raster hasil preprocessing dan README kepada Anggota 2.
2. Bandingkan minimal dua metode segmentasi pada AOI yang sama.
3. Dokumentasikan algoritma inti from-scratch dan pembanding library.
4. Siapkan ground truth independen dan evaluasi.
5. Lanjutkan ekstraksi fitur, representasi garis pantai, dan analisis perubahan.
