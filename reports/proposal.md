# Proposal Tugas Besar PCD

## Judul
Analisis Perubahan Garis Pantai dan Indikasi Kehilangan Daratan di Timbulsloko, Demak, Menggunakan Citra Sentinel-2 Periode 2017–2026

## Latar belakang dan sumber isu
Tulis konteks abrasi dan rob pesisir Demak berdasarkan sumber berita atau data resmi. Brief tugas menyebut peristiwa/proyek tanggul laut Pantura dan penanaman mangrove di Desa Timbulsloko pada Oktober 2026. Tambahkan sitasi sumber primer/berita dengan gaya Harvard dan jelaskan relevansinya dengan AOI penelitian.

## Tujuan
Menganalisis perubahan posisi garis pantai dan luas daratan di wilayah pesisir Desa Timbulsloko, Kecamatan Sayung, Kabupaten Demak, antara 27 Agustus 2017 dan 25 Agustus 2026 menggunakan citra Sentinel-2.

## Rumusan masalah
1. Bagaimana perubahan posisi garis pantai pada AOI antara 27 Agustus 2017 dan 25 Agustus 2026?
2. Berapa luas area yang terindikasi berubah dari daratan menjadi perairan atau sebaliknya?
3. Bagaimana sebaran spasial perubahan tersebut pada AOI?

Perubahan batas air tidak otomatis berarti abrasi. Pengaruh pasang-surut, sedimentasi, kondisi perairan, dan ketidakpastian metode harus dibahas.

## AOI dan data
- AOI: `data/aoi/aoi_demak_timbulsloko.geojson`.
- Koleksi: `COPERNICUS/S2_SR_HARMONIZED`.
- Citra 2017: Sentinel-2A, 27 Agustus 2017, 02:59:52 UTC.
- Citra 2026: Sentinel-2B, 25 Agustus 2026, 02:59:49 UTC.
- Band: B2, B3, B4, B8, B11, SCL.
- CRS: EPSG:32749; grid ekspor 10 m. B11 dan SCL memiliki resolusi native 20 m.
- Product ID dan metadata scene ada pada `reports/scene_inventory.csv`.

## Metode
Uraikan tujuh tahap pipeline sesuai metode yang benar-benar diterapkan:
1. Akuisisi dan dokumentasi scene.
2. Eksplorasi statistik, histogram, komposit, dan SCL pada AOI.
3. Cropping AOI, konversi DN/reflektansi, quality mask SCL, dan validasi grid.
4. Indeks air dan minimal dua metode segmentasi pada AOI yang sama.
5. Ekstraksi fitur geometris/spektral/tekstur yang relevan.
6. Representasi garis pantai, overlay peta, dan tabel satuan fisik.
7. Evaluasi terhadap ground truth independen, analisis kesalahan, dan pembahasan keterbatasan.

Ground truth 100–200 titik atau poligon harus disiapkan secara independen dari output segmentasi yang dievaluasi. Periksa kondisi pasang-surut pada waktu citra dan jelaskan jika data pasut tidak tersedia.

## Pembagian tugas
- Anggota 1 (Orang 1): Tahap 1–3 — akuisisi/inventarisasi, eksplorasi dataset, dan prapemrosesan.
- Anggota 2 (Orang 2): Tahap 4–5 — pemrosesan/segmentasi dan ekstraksi fitur.
- Anggota 3 (Orang 3): Tahap 6–7 — representasi, analisis, evaluasi, dan diskusi.

Isi nama anggota dan username GitHub setelah disepakati kelompok.

## Referensi
Tambahkan sumber kejadian, data resmi, dokumentasi koleksi Sentinel-2, dan referensi metode dalam gaya Harvard.
