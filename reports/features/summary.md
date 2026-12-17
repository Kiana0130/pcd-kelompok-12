# Ringkasan Temuan Ekstraksi Fitur (Tahap 5) — AOI Timbulsloko

**Acuan spasial:** `EPSG:32749`, piksel `10 × 10 m` (`100 m² = 0,01 ha/piksel`).  
**Piksel valid bersama (`common_valid`):** `987.566` piksel (`9.875,66 ha`) yang valid pada 27 Agustus 2017 sekaligus 25 Agustus 2026.

## 1. Luas fisik per tahun dan transisi darat–air (`tables/area_summary_by_year.csv`, `tables/temporal_change_summary.csv`)

| Tahun | Piksel Valid | Daratan (ha) | Laut Utama (ha) | Tambak/Pedalaman (ha) | Total Air (ha) |
|---|---:|---:|---:|---:|---:|
| 2017 | 1.015.396 | 2.781,27 (27,39%) | 6.461,29 (63,63%) | 911,40 (8,98%) | 7.372,69 (72,61%) |
| 2026 | 1.038.807 | 2.539,36 (24,44%) | 5.970,19 (57,47%) | 1.878,52 (18,08%) | 7.848,71 (75,56%) |

Transisi pada piksel `common_valid` (`figures/01_land_water_change_map.png`):

| Transisi | Piksel | Luas (ha) | Persentase `common_valid` |
|---|---:|---:|---:|
| Daratan tetap | 197.001 | 1.970,01 | 19,95% |
| Perairan tetap | 695.982 | 6.959,82 | 70,47% |
| Daratan -> Perairan (indikasi genangan/abrasi) | 56.729 | 567,29 | 5,74% |
| Perairan -> Daratan (indikasi akresi/surut/reklamasi) | 37.854 | 378,54 | 3,83% |
| **Perubahan bersih daratan** | **-18.875** | **-188,75** | **-1,91%** |

**Catatan komponen:** Pada 2026 muncul struktur tanggul/jalan melengkung baru di pesisir barat daya yang memisahkan cekungan air di belakangnya dari laut terbuka, sehingga `inland_water` meningkat dari `911,40 ha` menjadi `1.878,52 ha` sementara `coastal_sea` berkurang dari `6.461,29 ha` menjadi `5.970,19 ha`.

## 2. Ringkasan fitur geometris dan spektral per objek (`tables/object_features_summary.csv`)

| Tahun | Kelas | Jumlah Objek (`>= 25 px`) | Total Luas (ha) | Median Luas (ha) | Median Compactness | Mean MNDWI | Mean NDVI |
|---|---|---:|---:|---:|---:|---:|---:|
| 2017 | `coastal_sea` | 1 | 6.461,29 | 6.461,29 | 0,0325 | 0,8109 | -0,4016 |
| 2017 | `inland_water` | 113 | 898,68 | 1,22 | 0,5353 | 0,4604 | -0,0785 |
| 2017 | `land` | 114 | 2.781,27 | 0,66 | 0,5503 | 0,1134 | 0,2212 |
| 2026 | `coastal_sea` | 1 | 5.970,19 | 5.970,19 | 0,0792 | 0,7817 | -0,3508 |
| 2026 | `inland_water` | 133 | 1.869,09 | 1,33 | 0,5942 | 0,5036 | -0,1509 |
| 2026 | `land` | 136 | 2.539,36 | 0,56 | 0,6004 | 0,1185 | 0,2556 |

Distribusi kekompakan dan luas objek ditampilkan pada `figures/02_object_geometry_spectral.png`.

## 3. Validasi dan profil tekstur GLCM *from scratch* (`tables/glcm_validation.csv`, `tables/glcm_class_features.csv`)

- **Validasi terhadap `skimage.feature.graycomatrix` & `graycoprops`:** `max_matrix_abs_diff = 0,0` dan selisih maksimum keenam properti Haralick (`contrast`, `dissimilarity`, `homogeneity`, `ASM`, `energy`, `correlation`) = `0,0`.

| Tahun | Kelas | Contrast | Dissimilarity | Homogeneity | ASM | Energy | Correlation |
|---|---|---:|---:|---:|---:|---:|---:|
| 2017 | `land` | 0,9970 | 0,5998 | 0,7376 | 0,0805 | 0,2834 | 0,8535 |
| 2017 | `coastal_sea` | 0,1804 | 0,1381 | 0,9351 | 0,4237 | 0,6509 | 0,8832 |
| 2017 | `inland_water` | 0,6493 | 0,4657 | 0,7854 | 0,1022 | 0,3190 | 0,7842 |
| 2026 | `land` | 1,4173 | 0,7478 | 0,6873 | 0,0593 | 0,2431 | 0,7788 |
| 2026 | `coastal_sea` | 0,1401 | 0,1016 | 0,9529 | 0,3413 | 0,5842 | 0,8823 |
| 2026 | `inland_water` | 0,6523 | 0,4150 | 0,8156 | 0,1191 | 0,3448 | 0,8249 |

- **Sensitivitas jarak dan arah GLCM (`tables/glcm_distance_angle_sensitivity.csv`):** untuk jarak 1–3 piksel dan tiap arah tunggal, urutan kelas `coastal_sea` > `inland_water` > `land` pada homogenitas dipertahankan di 13 dari 14 kombinasi (satu pengecualian: jarak 3 piksel 2017, `land` 0,664 vs `inland_water` 0,659). Rentang lintas kombinasi: `coastal_sea` homogenitas 0,90–0,96 dan kontras 0,11–0,33; `inland_water` 0,66–0,85 dan 0,47–1,31; `land` 0,62–0,78 dan 0,72–2,06. Jarak lebih jauh hanya menaikkan kontras (tekstur lebih kasar), sehingga jarak 1 piksel (10 m) dan rata-rata 4 arah dipilih agar fitur mewakili tekstur lokal dan tidak bergantung orientasi.

`coastal_sea` memiliki homogenitas tertinggi dan kontras terendah, `land` paling heterogen, sedangkan `inland_water` (tambak/saluran berbatasan pematang) berada di antara keduanya. Uji sensitivitas level kuantisasi (`8, 16, 32, 64` di `tables/glcm_levels_sensitivity.csv` dan `figures/03_glcm_texture_analysis.png`) menunjukkan pemisahan antar kelas tetap konsisten di semua level.

## 4. Kontur garis pantai: Moore boundary tracing, Kode Rantai Freeman 8-arah & Deskriptor Fourier *from scratch* (`tables/shoreline_contour_descriptors.csv`)

Garis pantai diekstrak sebagai kontur terluar kawasan laut utama (`coastal_sea`) dengan *Moore-neighbor boundary tracing* pada grid piksel; celah nodata (SCL-7) di dalam AOI diisi kelas valid terdekat dan piksel tepi-potong AOI dikeluarkan.

| Tahun | Piksel Garis Pantai | Langkah Kode Rantai | Panjang Kontur (km) | Deviasi Relatif DFT vs `np.fft.fft` | Rasio Energi Frekuensi Rendah |
|---|---:|---:|---:|---:|---:|
| 2017 | 4.884 | 4.883 | 59,48 | 8,83 × 10⁻¹⁵ | 0,9851 |
| 2026 | 3.773 | 3.772 | 45,83 | 8,83 × 10⁻¹⁵ | 0,9952 |

- Rekonstruksi koordinat dari kode rantai Freeman pada kedua tahun memiliki galat `0` piksel (`figures/04_chain_code_and_fourier.png`).
- **Sensitivitas parameter Fourier (`tables/fourier_parameter_sensitivity.csv`):** pada `num_samples` 128/256/512, rasio energi frekuensi rendah praktis tidak berubah (0,9851/0,9851/0,9851 untuk 2017 dan 0,9952 untuk 2026), sehingga kerapatan sampel tidak memengaruhi deskriptor. Galat rekonstruksi (RMSE terhadap kontur asli) turun dari 755 m (2017; 509 m 2026) pada K=4 menjadi 362 m (K=8), 204 m (K=16), 78 m (K=32), dan 42 m (K=64) untuk 256 titik sampel; K=32 dipakai karena sudah menangkap bentuk utama (RMSE < 1% panjang kontur) tanpa menyalin derau piksel.
- Deskriptor Fourier dihitung pada kurva tertutup (titik awal ditambahkan kembali) sehingga sinyal periodik; rasio energi frekuensi rendah 0,985 (2017) dan 0,995 (2026) menunjukkan bentuk garis pantai didominasi komponen frekuensi rendah.

## 5. Jarak pergeseran garis pantai 2017 vs 2026 (`tables/shoreline_distance_summary.csv`, `tables/shoreline_zone_summary.csv`)

- **Jarak terdekat bertanda (`4.790` titik garis pantai 2017 pada piksel valid 2026):** rerata `+3,67 m`, median `-14,14 m` (negatif = mundur ke darat), P10 `-325,59 m`, P90 `+395,60 m`; `60,81%` titik terindikasi mundur/tergenang dan `29,87%` maju ke arah laut. Jarak terdekat sangat bervariasi (simpangan baku 313 m), sehingga statistik per titik dipakai sebagai indikasi sebaran, sedangkan arah kemunduran utama dibaca dari transek per zona.
- **Transek Timur–Barat per 100 m (`95` transek, `figures/05_shoreline_shift_profile.png`; positif = bergeser ke Timur/darat):**

| Zona Spasial | Jumlah Transek | Rerata Pergeseran (m) | Median (m) | Rentang Min s.d. Maks (m) |
|---|---:|---:|---:|---:|
| Utara | 32 | +2,19 | +20,0 | -370,0 s.d. +150,0 |
| Tengah | 31 | +137,74 | +140,0 | -220,0 s.d. +580,0 |
| Selatan | 32 | -61,25 | +25,0 | -3.710,0 s.d. +3.300,0 |

- **Sensitivitas jarak transek (`tables/transect_spacing_sensitivity.csv`):** median seluruh transek tetap `+40 m` untuk jarak 50 m (191 transek), 100 m (95 transek), dan 200 m (47 transek). Median zona Tengah tetap yang terbesar (`+100 m`, `+140 m`, `+150 m`); median zona Utara `+10..+20 m`. Zona Selatan berubah liar (`+40` -> `+25` -> `+215 m`) karena kasus tanggul, sehingga tidak dipakai untuk interpretasi. Jarak 100 m dipilih karena setara 10 piksel dan memberi ~95 transek (cukup rapat untuk profil, tanpa tumpang tindih).

**Interpretasi spasial:** Kemunduran batas laut paling konsisten terlihat di **zona Tengah** (median `+140,0 m`, maks `+580,0 m`), sejalan dengan hilangnya sebagian pulau kecil/pematang terdepan. Di **zona Selatan**, pergeseran ekstrem ke barat (`-3.710,0 m`) disebabkan oleh tanggul lengkung baru pada 2026 yang menutup teluk tambak dari laut terbuka.

## 6. Keterbatasan
- Panjang kontur adalah panjang penelusuran kode rantai pada grid piksel (langkah lurus 10 m, diagonal 10√2 m) dari kontur terluar laut utama; pulau kecil yang seluruhnya dikelilingi laut tidak ikut terhitung.
- Perubahan batas air dan garis pantai tidak dapat disimpulkan otomatis sebagai abrasi permanen sebelum divalidasi terhadap data pasang-surut dan *ground truth* independen pada Tahap 7.
- Perhitungan luas perubahan pada `common_valid` mengecualikan piksel tidak valid (`SCL = 7` atau awan) di salah satu tanggal.
