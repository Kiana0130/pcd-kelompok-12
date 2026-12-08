# AGENTS.md — Tugas Besar PCD (Abrasi dan Rob Pesisir Demak)

Instruksi kerja bersama untuk seluruh anggota kelompok dan agen AI yang membantu repositori ini. Dokumen ini menjadi pedoman konsistensi struktur, kode, analisis, dokumentasi, dan kolaborasi.

---

## 1. Tujuan Proyek

Menyelesaikan Tugas Besar Pengolahan Citra Digital (PCD) Gasal 2026/2027 dengan tema **Abrasi dan Rob Pesisir Demak**, berfokus pada wilayah pesisir Desa Timbulsloko, Kecamatan Sayung, Kabupaten Demak.

Penelitian menggunakan citra penginderaan jauh multiwaktu untuk mengidentifikasi perubahan batas darat–air/garis pantai, mengukur perubahan posisi garis pantai, dan mengestimasi perubahan luas daratan.

Acuan topik pada brief:
- Pertanyaan contoh pada brief: berapa meter garis pantai mundur dan berapa hektare daratan yang hilang. Kelompok menetapkan periode operasional 2017–2026 sesuai tanggal scene yang tersedia.
- Brief merekomendasikan Landsat 8/9 dan Sentinel-2; kelompok memilih Sentinel-2 saja sebagai sumber citra utama.
- Metode yang disebutkan: NDWI atau MNDWI, ambang (thresholding), deteksi tepi, representasi garis pantai sebagai kontur, kode rantai, deskriptor Fourier, dan pengukuran jarak antargaris.
- Risiko utama: posisi garis pantai dipengaruhi pasang surut. Catat waktu akuisisi dan usahakan membandingkan kondisi pasang yang serupa.

---

## 2. Prinsip Utama Pengerjaan

1. **Berbasis brief resmi.** Penuhi tujuh tahap pipeline wajib sebelum mengerjakan fitur tambahan atau model ML/DL.
2. **Berbasis bukti.** Setiap keputusan metode, parameter, dan interpretasi harus didukung statistik, visualisasi, pengujian, atau sumber yang dapat ditelusuri.
3. **Tidak mengarang hasil.** Jangan membuat tanggal akuisisi, nilai pasang surut, angka luas, jarak abrasi, akurasi, ground truth, atau sitasi yang belum diverifikasi.
4. **Pisahkan fakta dan interpretasi.** Bedakan hasil pengukuran citra dari dugaan penyebab perubahan.
5. **Reprodusibel.** Hasil harus dapat dihasilkan ulang dari data dan konfigurasi yang terdokumentasi.
6. **Kolaboratif.** Hormati kode dan pekerjaan anggota lain; diskusikan perubahan yang memengaruhi modul bersama.
7. **Pahami keterbatasan citra.** Perubahan batas air pada citra tidak otomatis berarti abrasi. Pasang surut, musim, sedimentasi, kekeruhan, awan, bayangan, dan perbedaan sensor dapat memengaruhi hasil.

---

## 3. Struktur Repositori

Pertahankan struktur berikut. Jika struktur aktual berbeda, perbarui README dan dokumen ini melalui kesepakatan kelompok.

```text
demak-pcd-repo/
├── AGENTS.md
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/                 # Data sumber; jangan diedit atau ditimpa
│   ├── aoi/                 # AOI GeoJSON
│   ├── processed/           # Hasil preprocessing
│   ├── ground_truth/        # Titik/poligon referensi dan metadata
│   └── README.md            # Sumber, tanggal, band, dan checksum data
├── notebooks/               # Notebook 00–07 sesuai urutan pipeline
├── src/                     # Kode Python modular
├── tests/                   # Pengujian fungsi dan pipeline
├── reports/
│   ├── eda/                 # Gambar dan tabel EDA
│   ├── processing/          # Ringkasan preprocessing
│   └── scene_inventory.csv
├── slides/                  # Presentasi progres dan akhir
└── logs/
    └── contribution.md      # Kontribusi mingguan dan tautan commit
```

### Aturan data

- `data/raw/` adalah data sumber yang tidak boleh diubah. Simpan salinan kerja di `data/processed/`.
- Jangan mengunggah file GeoTIFF besar ke Git tanpa persetujuan kelompok. Jika data tidak masuk Git, dokumentasikan tautan sumber, cara memperoleh, nama file, ukuran, checksum, dan struktur folder.
- GeoJSON AOI boleh disimpan di repositori jika ukurannya wajar dan tidak melanggar ketentuan sumber.
- Jangan memasukkan token, API key, kredensial, data pribadi, atau file rahasia ke Git.
- Gunakan `.gitignore` untuk cache, file sementara, output besar, checkpoint, dan rahasia.
- Jangan mengganti nama atau menghapus data sumber tanpa persetujuan dan pembaruan dokumentasi.

### Dataset awal yang diketahui

Berkas yang digunakan:
- `data/aoi/aoi_demak_timbulsloko.geojson`
- `data/raw/demak_s2_awal.tif`
- `data/raw/demak_s2_2026.tif`

Metadata scene yang telah ditelusuri dari notebook Google Earth Engine:
- 2017: Sentinel-2A, 27 Agustus 2017 02:59:52 UTC; Product ID `S2A_MSIL2A_20170827T023551_N0500_R089_T49MDN_20230830T142326`; cloud cover scene 0,29%.
- 2026: Sentinel-2B, 25 Agustus 2026 02:59:49 UTC; Product ID `S2B_MSIL2A_20260825T023529_N0512_R089_T49MDN_20260825T053203`; cloud cover scene 0,43%.
- Koleksi: `COPERNICUS/S2_SR_HARMONIZED`.
- Kedua raster berukuran 1107 × 998 piksel, 6 band, CRS EPSG:32749, dengan grid ekspor 10 meter.
- Band: B2, B3, B4, B8, B11, SCL. B11 dan SCL memiliki resolusi native 20 meter; ekspor grid 10 meter tidak menambah detail asli.
- Product ID, waktu, sumber, dan cloud percentage AOI berbasis SCL dicatat pada `reports/scene_inventory.csv`.

**Catatan:** cloud cover scene berbeda dari persentase awan di AOI. Cloud percentage AOI dihitung terpisah dari kelas SCL 8–10; kelas cloud shadow SCL 3 dilaporkan terpisah. Waktu pasang-surut saat akuisisi belum diverifikasi.

---

## 4. Pipeline PCD — Tujuh Tahap Wajib

Setiap tahap harus memiliki: (a) tujuan, (b) metode dan alasan pemilihan, (c) parameter, (d) hasil numerik, (e) bukti visual, dan (f) keterbatasan/temuan.

### Tahap 1 — Akuisisi Citra

- Tetapkan AOI dan simpan GeoJSON.
- Inventarisasi setiap scene: platform/sensor, ID scene, tanggal dan jam akuisisi, kanal/band, resolusi, CRS, level produk, cloud cover, sumber, dan lisensi/atribusi.
- Pastikan scene mencakup AOI dan periode penelitian.
- Buat tabel scene dan peta AOI.
- Jangan menyatakan citra mewakili kondisi pasang tertentu tanpa data pasang surut yang mendukung.

### Tahap 2 — Eksplorasi Dataset

- Periksa dimensi, jumlah band, tipe data, CRS, transformasi affine, nodata, resolusi, dan rentang nilai.
- Hitung statistik per band: minimum, maksimum, rerata, persentil, dan jumlah piksel valid/nodata.
- Buat histogram dan komposit warna asli/semu yang relevan.
- Periksa awan, bayangan, kekeruhan, piksel kosong, dan perbedaan antarwaktu.
- Sajikan minimal tiga grafik dengan satu kalimat temuan untuk masing-masing grafik.

### Tahap 3 — Prapemrosesan

- Crop/mask citra menggunakan AOI.
- Pastikan alignment spasial, CRS, transformasi, ukuran piksel, dan grid antarwaktu konsisten.
- Terapkan cloud/shadow masking jika informasi yang diperlukan tersedia; jelaskan kelas SCL yang digunakan.
- Tangani nodata dan piksel tepi AOI secara eksplisit.
- Lakukan normalisasi hanya jika diperlukan dan jelaskan metode serta dampaknya.
- Tampilkan bukti sebelum–sesudah untuk setiap langkah penting.
- Jangan melakukan resampling tanpa alasan; dokumentasikan metode resampling dan konsekuensinya.

### Tahap 4 — Pemrosesan dan Segmentasi

- Uji indeks air yang relevan, misalnya NDWI dan/atau MNDWI, sesuai band yang benar-benar tersedia.
- Bandingkan minimal dua metode segmentasi pada AOI dan data yang sama, misalnya Otsu dan threshold adaptif/berbasis wilayah.
- Dokumentasikan rumus indeks, rentang nilai, threshold, dan alasan pemilihan.
- Lakukan operasi morfologi hanya jika dibutuhkan; catat kernel dan jumlah iterasi.
- Lakukan connected-component labeling bila relevan untuk memisahkan objek.
- Periksa secara visual apakah air, daratan, tambak, sungai, awan, dan area keruh salah terklasifikasi.
- Minimal dua algoritma inti yang diwajibkan brief harus diimplementasikan sendiri (*from scratch*) berdasarkan definisinya, bukan hanya memanggil fungsi siap pakai. Library boleh dipakai sebagai pembanding/validasi. Tentukan dan dokumentasikan algoritma mana yang memenuhi ketentuan ini; jangan mengklaim suatu algoritma sebagai from-scratch jika hanya membungkus library.

### Tahap 5 — Ekstraksi Fitur

- Ekstrak fitur yang menjawab pertanyaan penelitian, sekurang-kurangnya fitur geometris garis/area yang relevan.
- Kandidat fitur: luas daratan/air, panjang garis pantai, keliling, jarak perubahan garis pantai, orientasi/arah lokal, dan deskriptor bentuk seperti chain code atau Fourier descriptor bila sesuai.
- Simpan satuan dan sistem koordinat yang digunakan.
- Pastikan konversi piksel ke meter/hektare benar berdasarkan resolusi dan CRS.
- Hindari menyamakan jumlah piksel air dengan luas daratan hilang tanpa definisi kelas dan validasi yang jelas.

### Tahap 6 — Representasi dan Deskripsi

- Sajikan kontur/garis pantai tiap tanggal pada peta dengan CRS, skala, legenda, arah utara, dan sumber citra.
- Tampilkan overlay garis pantai multiwaktu agar perubahan mudah diperiksa.
- Buat tabel atribut dan ringkasan angka dalam satuan fisik (m, km, ha).
- Pastikan geometri valid dan hasil peta tidak menyesatkan.
- Cantumkan tanggal citra pada setiap garis, bukan hanya label “awal” dan “akhir”.

### Tahap 7 — Analisis dan Diskusi

- Jawab pertanyaan penelitian dengan angka yang berasal dari pipeline.
- Evaluasi hasil terhadap ground truth/referensi yang independen dan terdokumentasi.
- Laporkan metrik yang sesuai dengan bentuk data, misalnya confusion matrix, precision, recall, F1, IoU untuk klasifikasi/segmentasi; atau galat jarak garis (mis. MAE/RMSE) untuk posisi garis pantai, jika ground truth memungkinkan.
- Lakukan error analysis: lokasi dan penyebab kesalahan, termasuk pasang surut, musim, kekeruhan, tambak, vegetasi mangrove, awan/bayangan, dan perbedaan sensor.
- Bahas keterbatasan resolusi, tanggal akuisisi, ketidakpastian garis pantai, dan representativitas ground truth.
- Jangan menyimpulkan seluruh perubahan sebagai abrasi jika data hanya menunjukkan perpindahan batas air. Bedakan abrasi, akresi, genangan pasang, sedimentasi, dan perubahan penggunaan lahan sejauh data mendukung.

---

## 5. Ground Truth dan Evaluasi

- Siapkan ground truth/referensi independen sebelum menghitung metrik evaluasi.
- Brief meminta sekitar 100–200 titik atau poligon referensi untuk evaluasi. Dokumentasikan sumber, tanggal, metode penentuan label, kelas, CRS, dan siapa yang melakukan anotasi.
- Pastikan sampel mewakili air, daratan, dan area transisi/ambigu; hindari memilih sampel hanya pada area yang mudah.
- Jangan membuat label ground truth dari output model/segmentasi yang sedang dievaluasi.
- Pisahkan data untuk pengembangan metode dan evaluasi akhir bila desain evaluasi memerlukannya.
- Jika ground truth yang memadai tidak tersedia, nyatakan keterbatasan dan jangan mengarang metrik.

---

## 6. Aturan Implementasi Kode

1. Gunakan Python dan pustaka yang relevan dengan brief, terutama NumPy, OpenCV, scikit-image, dan rasterio. Pustaka tambahan boleh digunakan jika diperlukan dan dicatat.
2. Gunakan nama fungsi/variabel yang deskriptif; hindari satu sel notebook yang berisi seluruh pipeline.
3. Pisahkan fungsi pemrosesan dari kode visualisasi dan eksperimen.
4. Tetapkan parameter eksperimen di satu tempat (konfigurasi) agar mudah direproduksi.
5. Set random seed jika ada proses stokastik.
6. Validasi input: file tersedia, band benar, CRS sesuai, nodata tertangani, dan dimensi masuk akal.
7. Jangan menelan error dengan `except` kosong. Berikan pesan error yang membantu.
8. Tambahkan docstring untuk fungsi utama dan komentar untuk keputusan yang tidak langsung jelas.
9. Jangan mengubah data mentah secara in-place.
10. Setiap eksperimen harus menyimpan parameter dan hasil penting agar dapat dibandingkan.
11. Notebook harus dapat dijalankan ulang dari awal sampai akhir dengan urutan yang jelas; hindari ketergantungan pada variabel tersembunyi dari sesi sebelumnya.
12. Sebelum commit, jalankan pemeriksaan/test yang relevan dan pastikan notebook tidak menyimpan output yang menyesatkan atau traceback.

---

## 7. Aturan Notebook

- Gunakan penomoran dan nama konsisten, misalnya `01_data_inventory.ipynb`, `02_dataset_exploration.ipynb`, `03_preprocessing.ipynb`, dan seterusnya.
- Awali notebook dengan tujuan, input, output, dan tahap pipeline yang dikerjakan.
- Setiap bagian berisi penjelasan singkat, kode, hasil, dan interpretasi.
- Tampilkan satuan pada semua angka yang memiliki dimensi.
- Simpan hasil penting ke `data/processed/` atau `reports/figures/`, bukan hanya di memori notebook.
- Hindari mengulang kode yang sama; pindahkan fungsi reusable ke `src/`.
- Catat versi data dan parameter yang digunakan.

---

## 8. Pembagian Tahap untuk Tiga Anggota

Pembagian kerja operasional kelompok saat ini:
- **Anggota 1 (Orang 1):** Tahap 1–3 — akuisisi/inventarisasi, eksplorasi dataset, dan prapemrosesan.
- **Anggota 2 (Orang 2):** Tahap 4–5 — pemrosesan/segmentasi dan ekstraksi fitur.
- **Anggota 3 (Orang 3):** Tahap 6–7 — representasi, analisis, evaluasi, dan diskusi.

Nama dan username GitHub anggota dicatat pada README setelah dikonfirmasi. Semua anggota tetap wajib memahami keseluruhan pipeline dan ikut meninjau hasil tim.

## 9. Aturan Kolaborasi Kelompok

1. Jangan menghapus, memindahkan, atau menimpa file anggota lain tanpa diskusi dan persetujuan.
2. Jangan mengubah API/fungsi publik modul anggota lain tanpa koordinasi.
3. Gunakan branch untuk pekerjaan fitur/perubahan yang cukup besar; gabungkan melalui pull request atau review bersama.
4. Buat commit kecil dengan pesan jelas, misalnya `feat: add MNDWI calculation` atau `docs: update scene metadata`.
5. Catat kontribusi tiap anggota setiap minggu di `logs/contribution.md`, termasuk pekerjaan, tanggal, hasil, dan tautan commit/PR.
6. Jika terjadi konflik Git, jangan menggunakan force push atau menghapus perubahan orang lain tanpa persetujuan.
7. Setiap anggota wajib memahami bagian yang menjadi tanggung jawabnya dan mampu menjelaskan kode kelompok saat tanya jawab.
8. Jika ada anggota tidak aktif atau hambatan kontribusi, komunikasikan kepada asisten sedini mungkin sesuai brief.

---

## 10. Dokumentasi, Atribusi, dan Integritas Akademik

- Gunakan bahasa Indonesia untuk README, laporan, notebook, dan komentar penjelas; nama API, library, istilah teknis, serta kode boleh tetap menggunakan bahasa Inggris.
- Sitasi berita/data kejadian dengan gaya Harvard.
- Setiap citra harus mencantumkan atribusi penyedia data (misalnya Copernicus atau USGS sesuai sumber citra yang benar).
- Kode, gambar, dan laporan harus merupakan karya kelompok. Kode/gagasan dari tutorial, artikel, dokumentasi, atau repositori publik wajib diberi sitasi/atribusi.
- AI boleh digunakan dengan pengungkapan. Lampiran laporan harus menyebut alat AI yang digunakan, tujuan penggunaannya, dan bagian pekerjaan yang dibantu.
- Setiap anggota harus mampu menjelaskan kode dan keputusan analisis kelompok.
- Jangan menyalin kode atau laporan kelompok lain. Repository lain hanya boleh menjadi referensi struktur/alur dengan atribusi bila gagasannya digunakan.

---

## 11. Luaran dan Batasan Brief

Pastikan repositori mendukung enam luaran berikut:
- Proposal maksimal 2 halaman.
- Slide progres maksimal 8 slide.
- Repositori Git yang dapat dijalankan ulang dari data sampai angka akhir, disertai README, versi pustaka, benih acak bila relevan, tautan data, dan AOI.
- Laporan teknis maksimal 15 halaman, dengan pendahuluan/isu, data, metode tujuh tahap, hasil, analisis dan diskusi, kesimpulan, pustaka gaya Harvard, serta lampiran tabel scene dan kontribusi.
- Slide presentasi akhir.
- Log kontribusi mingguan dan penilaian sejawat.

Tujuh tahap pipeline merupakan fokus utama. Model ML/Deep Learning bersifat opsional dan hanya dikerjakan sebagai poin tambahan setelah tujuh tahap selesai.

---

## 12. Checklist Sebelum Menyatakan Pekerjaan Selesai

- [ ] Perubahan sesuai brief dan pertanyaan penelitian.
- [ ] Tidak ada tanggal, angka, label, sumber, atau hasil yang dibuat-buat.
- [ ] Metadata dan sumber data tercatat.
- [ ] Parameter dan satuan dijelaskan.
- [ ] Bukti visual dan hasil numerik tersedia.
- [ ] Minimal dua metode segmentasi dibandingkan.
- [ ] Dua algoritma inti from-scratch telah diidentifikasi dan didokumentasikan sesuai brief.
- [ ] Ground truth independen dan evaluasi dijelaskan.
- [ ] Keterbatasan pasang surut dan perbedaan kondisi citra dibahas.
- [ ] Notebook/script dapat dijalankan ulang.
- [ ] Test/pemeriksaan yang relevan lulus.
- [ ] Atribusi dan sitasi tersedia.
- [ ] Kontribusi anggota dicatat.
- [ ] README dan requirements diperbarui jika ada perubahan cara menjalankan proyek.

---

## 13. Prioritas Saat Instruksi Bertentangan

Urutan acuan:
1. Brief resmi Tugas Besar PCD dan arahan terbaru dosen/asisten.
2. Keputusan kelompok yang telah disepakati dan tidak bertentangan dengan brief.
3. AGENTS.md ini.
4. Preferensi implementasi pribadi.

Jika ada konflik, jangan diam-diam memilih salah satu. Catat konflik, jelaskan dampaknya, lalu minta keputusan kelompok. Perbarui AGENTS.md setelah keputusan disepakati.
