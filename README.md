# Analisis Abrasi dan Rob Pesisir Timbulsloko, Demak (2017–2026)

Repositori tugas besar **Pengolahan Citra Digital (PCD)** — Semester Gasal 2026/2027, Program Studi Informatika, Institut Teknologi Kalimantan.

## Status proyek

Tahap 1–3 (akuisisi/inventarisasi, eksplorasi dataset, dan prapemrosesan) telah dikerjakan oleh Anggota 1. Tahap 4–5 (pemrosesan/segmentasi dan ekstraksi fitur) telah diselesaikan, dieksekusi, dan diverifikasi pada data riil Sentinel-2 2017 & 2026 oleh Anggota 2 (ringkasan hasil ada pada `reports/segmentation/summary.md` dan `reports/features/summary.md`). Tahap 6 (peta overlay, tabel atribut, signature kontur; `reports/representation/`) dan Tahap 7 (analisis, ketidakpastian, diskusi; `reports/analysis/summary.md`) telah dikerjakan dengan bantuan AI. **Evaluasi terhadap ground truth belum selesai:** 150 titik referensi sudah dirancang tetapi masih harus dilabel manual oleh kelompok (`data/ground_truth/README.md`).

## Tujuan penelitian

Menganalisis perubahan garis pantai dan perubahan luas daratan di wilayah pesisir Desa Timbulsloko, Kecamatan Sayung, Kabupaten Demak, selama periode **27 Agustus 2017–25 Agustus 2026** menggunakan citra Sentinel-2.

### Pertanyaan penelitian

1. Bagaimana perubahan posisi garis pantai pada AOI antara 27 Agustus 2017 dan 25 Agustus 2026?
2. Berapa luas daratan yang terindikasi berubah menjadi perairan atau sebaliknya pada AOI?
3. Bagaimana variasi perubahan tersebut secara spasial?

Perubahan batas air pada citra tidak otomatis berarti abrasi. Perbedaan pasang-surut, sedimentasi, musim, kondisi perairan, dan ketidakpastian ekstraksi garis pantai harus dibahas sebelum membuat klaim.

## Data dan area studi

- AOI: `data/aoi/aoi_demak_timbulsloko.geojson`.
- Citra awal: Sentinel-2A, 27 Agustus 2017, 02:59:52 UTC.
- Citra akhir: Sentinel-2B, 25 Agustus 2026, 02:59:49 UTC.
- Koleksi: `COPERNICUS/S2_SR_HARMONIZED`.
- CRS raster: EPSG:32749.
- Band: B2, B3, B4, B8, B11, SCL.
- Grid ekspor: 10 m; resolusi native B11 dan SCL adalah 20 m.
- Product ID, cloud cover scene, dan estimasi cloud percentage berbasis SCL dalam AOI dicatat pada `reports/scene_inventory.csv`.

Cloud cover scene adalah metadata seluruh scene dan tidak sama dengan persentase awan di AOI. Kolom `cloud_percentage_aoi` pada inventaris dihitung dari kelas SCL 8–10 pada raster AOI; cloud shadow SCL kelas 3 dicatat terpisah. Kelas SCL 7 pada katalog Earth Engine dijelaskan sebagai *low probability cloud / unclassified*; persentasenya dicatat terpisah karena kelas tersebut ambigu.

## Pipeline wajib

1. **Akuisisi citra** — AOI, scene, tanggal/jam UTC, produk, kanal, resolusi, CRS, dan sumber.
2. **Eksplorasi dataset** — statistik kanal, histogram, komposit, kualitas piksel, dan perbandingan temporal.
3. **Prapemrosesan** — cropping AOI, quality masking, konversi skala reflektansi, serta validasi grid.
4. **Pemrosesan dan segmentasi** — indeks air dan minimal dua metode segmentasi pada AOI yang sama.
5. **Ekstraksi fitur** — luas, keliling, bentuk, posisi, ukuran, atau fitur garis pantai.
6. **Representasi dan deskripsi** — kontur/garis pantai, peta berlegenda dan berskala, serta tabel atribut dalam satuan fisik.
7. **Analisis dan diskusi** — perubahan dalam meter/hektare, evaluasi terhadap ground truth, sumber galat, keterbatasan, dan kaitan dengan isu pesisir.

Minimal dua algoritma inti harus diimplementasikan sendiri sesuai definisi pada brief dan dibandingkan dengan implementasi pustaka. ML/DL bersifat opsional dan dikerjakan hanya setelah tujuh tahap wajib lengkap.

## Struktur repositori

```text
.
├── data/
│   ├── raw/              # GeoTIFF sumber (disimpan di luar Git jika besar)
│   ├── aoi/              # AOI GeoJSON
│   ├── processed/        # hasil Tahap 3 (2017/, 2026/), Tahap 4 (segmentation/), Tahap 5 (features/)
│   └── ground_truth/     # titik/poligon referensi independen
├── logs/
│   └── contribution.md
├── notebooks/
│   ├── 01_data_inventory.ipynb
│   ├── 02_dataset_exploration.ipynb
│   ├── 03_preprocessing.ipynb
│   ├── 04_segmentation.ipynb
│   ├── 05_feature_extraction.ipynb
│   ├── 06_representation.ipynb
│   └── 07_analysis.ipynb
├── reports/
│   ├── eda/              # grafik, tabel, dan ringkasan eksplorasi (Tahap 2)
│   ├── processing/       # ringkasan preprocessing (Tahap 3)
│   ├── segmentation/     # grafik, tabel, dan ringkasan segmentasi (Tahap 4)
│   ├── features/         # grafik, tabel, dan ringkasan ekstraksi fitur (Tahap 5)
│   ├── representation/   # peta overlay, tabel atribut, signature kontur (Tahap 6)
│   ├── analysis/         # ringkasan per zona, ketidakpastian, evaluasi (Tahap 7)
│   ├── scene_inventory.csv
│   ├── proposal.md
│   ├── progress.md
│   └── final_report.md
├── slides/
├── src/                  # fungsi pipeline reusable
├── tests/
├── AGENTS.md
└── requirements.txt
```

Akuisisi scene (Google Earth Engine, koleksi `COPERNICUS/S2_SR_HARMONIZED`, ekspor grid 10 m `EPSG:32749`) dilakukan di luar repositori; hasilnya didokumentasikan di `reports/scene_inventory.csv`, dan tautan unduh + checksum data mentah ada di `data/README.md`.

## Menyiapkan environment

Disarankan menggunakan Python 3.11 atau lebih baru dan virtual environment.

```bash
python -m venv .venv
source .venv/bin/activate       # Linux/macOS
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Versi pustaka dipin pada `requirements.txt` (versi terpasang saat pipeline dijalankan). Pilih kernel `.venv/bin/python` atau kernel `Python (Demak PCD)` pada VS Code.

## Menjalankan notebook

Unduh data mentah lebih dulu sesuai `data/README.md`, lalu jalankan berurutan:

1. `01_data_inventory.ipynb` — inventaris metadata dan validasi awal.
2. `02_dataset_exploration.ipynb` — EDA dan penyimpanan grafik/tabel.
3. `03_preprocessing.ipynb` — cropping, reflektansi, quality mask, dan output siap segmentasi.
4. `04_segmentation.ipynb` — indeks air (NDWI/MNDWI), perbandingan Otsu *from scratch* vs Sauvola adaptif lokal, uji sensitivitas, morfologi, dan pelabelan komponen.
5. `05_feature_extraction.ipynb` — luas fisik & perubahan darat–air, fitur bentuk/spektral objek, GLCM *from scratch*, kode rantai Freeman & deskriptor Fourier *from scratch*, serta jarak pergeseran garis pantai.

6. `06_representation.ipynb` — peta overlay garis pantai (latar citra bila raster Tahap 3 tersedia), tabel atribut, signature kontur.
7. `07_analysis.ipynb` — ringkasan per zona, ketidakpastian ambang, perancangan titik referensi, dan evaluasi (otomatis setelah label diisi).

Fungsi reusable berada di `src/`. Notebook berperan sebagai orkestrasi, visualisasi, dan interpretasi.

## Penyimpanan data

GeoTIFF sumber dan hasil pemrosesan tidak di-commit ke Git secara default karena ukuran dan sifatnya sebagai data turunan. Simpan file di Google Drive atau penyimpanan bersama kelompok. Cantumkan tautan akses, checksum, nama file, dan instruksi penempatan pada `data/README.md` dan `data/processed/README.md`.

Jangan menghapus atau mengubah file sumber secara in-place. `data/processed/` harus dapat dibangun ulang dari `data/raw/` menggunakan notebook dan modul pada repositori.

## Reprodusibilitas dan integritas akademik

- Catat sumber, Product ID, tanggal/jam akuisisi, cloud cover, band, resolusi native dan grid ekspor, CRS, serta faktor skala.
- Gunakan nilai raster, bukan preview PNG/JPG/WEBP, untuk analisis kuantitatif.
- Jangan menyebut grid ekspor 10 m sebagai resolusi native B11/SCL.
- Setiap gambar Sentinel mencantumkan atribusi yang sesuai, misalnya `Contains modified Copernicus Sentinel data 2017` atau `Contains modified Copernicus Sentinel data 2026`.
- Sitasi berita, data kejadian, tutorial, kode, dan gagasan pihak lain.
- Penggunaan AI wajib diungkapkan dalam laporan sesuai brief. Setiap anggota harus memahami kode yang dipresentasikan.
- Ground truth harus independen dari hasil segmentasi yang dievaluasi.
- Jangan menyimpulkan perubahan seluruhnya sebagai abrasi tanpa menguji pasang-surut, sedimentasi, dan faktor lain.

## Pembagian kerja kelompok

| Anggota | GitHub | Tanggung jawab |
|---|---|---|
| Anggota 1 (Orang 1) | TODO | Tahap 1–3: akuisisi/inventarisasi, eksplorasi dataset, prapemrosesan |
| Anggota 2 (Orang 2) | TODO | Tahap 4–5: pemrosesan/segmentasi dan ekstraksi fitur |
| Anggota 3 (Orang 3) | TODO | Tahap 6–7: representasi, analisis, evaluasi, dan diskusi |

