# Ringkasan Temuan Segmentasi (Tahap 4) — AOI Timbulsloko

**Citra:** Sentinel-2A 27 Agustus 2017 dan Sentinel-2B 25 Agustus 2026 (`COPERNICUS/S2_SR_HARMONIZED`)  
**Cakupan analisis:** 1.015.396 piksel valid (2017) dan 1.038.807 piksel valid (2026) pada grid `10 × 10 m` (`EPSG:32749`).

## 1. Statistik indeks spektral pada piksel valid (`tables/index_statistics.csv`)

| Tahun | Indeks | Min | P2 | Median | Mean | P98 | Maks |
|---|---|---:|---:|---:|---:|---:|---:|
| 2017 | NDWI | -0,7774 | -0,5838 | 0,5707 | 0,3302 | 0,7251 | 0,7774 |
| 2017 | MNDWI | -0,8473 | -0,4707 | 0,7845 | 0,5046 | 0,8936 | 0,9270 |
| 2017 | NDVI | -0,6379 | -0,5411 | -0,3459 | -0,1905 | 0,6751 | 0,8765 |
| 2026 | NDWI | -0,8062 | -0,5769 | 0,5256 | 0,3468 | 0,7355 | 0,7990 |
| 2026 | MNDWI | -0,8623 | -0,4298 | 0,7153 | 0,5235 | 0,8992 | 0,9384 |
| 2026 | NDVI | -0,7281 | -0,5755 | -0,2426 | -0,1852 | 0,6725 | 0,8941 |

Distribusi `MNDWI` menunjukkan pemisahan bimodal yang lebih lebar antara perairan dan daratan dibandingkan `NDWI` (`figures/01_water_indices_and_histograms.png`).

## 2. Validasi Otsu *from scratch* vs `scikit-image` (`tables/otsu_validation.csv`)

| Tahun | Ambang Otsu (From Scratch) | Ambang `skimage` | Selisih Absolut | Kesesuaian Mask | IoU Mask |
|---|---:|---:|---:|---:|---:|
| 2017 | 0,272009 | 0,272009 | 0,0 | 100,00% | 1,0000 |
| 2026 | 0,280710 | 0,280710 | 0,0 | 100,00% | 1,0000 |

Kurva optimasi varians antarkelas $\sigma_B^2(t)$ mencapai puncak tunggal yang tajam di lembah antara puncak daratan dan puncak perairan (`figures/02_otsu_variance_curve.png`).

## 3. Perbandingan metode segmentasi pada AOI yang sama (`tables/segmentation_method_comparison.csv`)

| Tahun | Pasangan Perbandingan | Kesesuaian (%) | IoU | Dice F1 | Cohen's Kappa |
|---|---|---:|---:|---:|---:|
| 2017 | MNDWI Otsu vs Sauvola Lokal | 50,72% | 0,3341 | 0,5009 | 0,1950 |
| 2017 | MNDWI Otsu vs Ambang Tetap `t = 0` | 94,56% | 0,9307 | 0,9641 | 0,8525 |
| 2017 | MNDWI Otsu vs NDWI Otsu (`t = 0,1731`) | 93,81% | 0,9161 | 0,9562 | 0,8507 |
| 2026 | MNDWI Otsu vs Sauvola Lokal | 50,60% | 0,3572 | 0,5264 | 0,1959 |
| 2026 | MNDWI Otsu vs Ambang Tetap `t = 0` | 94,77% | 0,9357 | 0,9668 | 0,8442 |
| 2026 | MNDWI Otsu vs NDWI Otsu (`t = 0,1626`) | 94,17% | 0,9247 | 0,9609 | 0,8465 |

**Temuan metode:** Sauvola adaptif lokal gagal mengklasifikasikan bagian interior laut terbuka yang homogen ($\sigma_{\text{MNDWI}} \approx 0$) karena ambang adaptifnya turun di bawah rata-rata lokal, sehingga hanya menandai zona transisi pantai dan tambak (`figures/03_segmentation_method_comparison.png`). Otsu global pada `MNDWI` konsisten dengan ambang nol maupun `NDWI` Otsu (`IoU > 0,91`) dan lebih sesuai untuk pemisahan laut terbuka serta tambak.

## 4. Uji sensitivitas parameter (`tables/threshold_sensitivity.csv`, `tables/morphology_sensitivity.csv`)

- **Pergeseran ambang Otsu ($\pm 0{,}05$ s.d. $\pm 0{,}10$):** pada rentang $\pm 0{,}05$, IoU terhadap mask dasar tetap tinggi (`0,983–0,985` untuk 2017; `0,985–0,987` untuk 2026) dengan variasi luas `-123,62` s.d. `+111,14 ha` (2017) dan `-120,13` s.d. `+106,88 ha` (2026).
- **Radius kernel morfologi (`0..3` piksel):** radius `1` piksel menurunkan jumlah komponen air dari `284` menjadi `261` (2017) dan dari `284` menjadi `266` (2026) tanpa menghapus pematang tambak utama (`figures/04_parameter_sensitivity.png`).
- **Sensitivitas parameter Sauvola (`tables/sauvola_parameter_sensitivity.csv`):** pada `window_size` 31–101 dan `k` 0,1–0,3, kesesuaian Sauvola terhadap Otsu tetap rendah (41,9–62,3%) dengan IoU 0,21–0,51. Memperbesar `window_size` atau mengecilkan `k` hanya menaikkan luas air secara terbatas dan tidak menyelesaikan kegagalan pada laut homogen. Nilai baku `window_size = 51` (±510 m), `k = 0,2`, `r = 0,5` (Sauvola & Pietikäinen, 2000) dipertahankan; justifikasi parameter ada di Notebook 04.

- **Sensitivitas jumlah bin histogram Otsu (`tables/otsu_nbins_sensitivity.csv`):** pada `nbins` 64–512, ambang bergeser paling banyak 0,0035 dan IoU mask terhadap `nbins = 256` tetap ≥ 0,9989; luas air bervariasi < 0,25%. `nbins = 256` (resolusi histogram standar) dipertahankan.
- **Sensitivitas ambang ukuran objek minimum (`tables/min_object_pixels_sensitivity.csv`):** menaikkan `min_water_pixels = min_land_pixels` dari 0 ke 50 piksel (0–0,5 ha) mengubah luas air 7.337,70 -> 7.377,50 ha (2017) dan 7.816,47 -> 7.855,33 ha (2026), yaitu < 0,6%, dan mengubah jumlah komponen dari 239 menjadi 251 (2017) serta dari 256 menjadi 248 (2026). Nilai `25` piksel (0,25 ha) berada di tengah rentang dan dipakai untuk membuang derau tanpa menghapus petak tambak.

## 5. Ringkasan komponen pascapemrosesan (`tables/component_summary.csv`)

| Tahun | Daratan (ha) | Laut Utama (ha) | Tambak/Pedalaman (ha) | Komponen Pedalaman | Fallback Sisi Laut |
|---|---:|---:|---:|---:|---|
| 2017 | 2.781,27 | 6.461,29 | 911,40 | 260 | `False` |
| 2026 | 2.539,36 | 5.970,19 | 1.878,52 | 265 | `False` |

Pelabelan komponen memisahkan laut Jawa terbuka (`coastal_sea`) dari perairan tambak dan saluran (`inland_water`), serta menunjukkan kemunculan tanggul melengkung di pesisir barat daya pada 2026 yang menutup cekungan di belakangnya dari laut terbuka (`figures/05_components_and_edges.png`).

## 6. Keterbatasan
- `B11` (digunakan oleh `MNDWI`) memiliki resolusi native 20 m meskipun ditempatkan pada grid 10 m.
- Piksel `SCL = 7` (*low probability cloud / unclassified*) dikeluarkan pada Tahap 3 sehingga membentuk celah tidak valid di beberapa area tambak dan pesisir.
- Posisi batas air bergantung pada kondisi pasang-surut pada jam akuisisi (`~02:59:50 UTC`) yang belum diverifikasi.
