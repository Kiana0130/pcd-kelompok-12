# Ringkasan Analisis dan Diskusi (Tahap 7) — AOI Timbulsloko

Sumber angka: `reports/features/tables/*.csv`, `reports/segmentation/tables/threshold_sensitivity.csv`, dan `reports/analysis/tables/*.csv` (dihasilkan `notebooks/07_analysis.ipynb`). Semua perubahan mencerminkan **batas air pada dua citra** (27 Agustus 2017 dan 25 Agustus 2026), bukan otomatis abrasi.

## 1. Jawaban atas pertanyaan penelitian

**Luas (piksel valid bersama, 9.875,66 ha).** Daratan -> perairan `567,29 ha`, perairan -> daratan `378,54 ha`; perubahan bersih daratan `-188,75 ha` (-1,91% wilayah valid bersama). Perubahan kotor (`945,83 ha`) hampir lima kali perubahan bersih, jadi sebagian besar perubahan saling meniadakan atau berupa pergeseran lokal.

**Posisi garis pantai.** Satu angka "mundur X meter" untuk seluruh AOI tidak layak dilaporkan karena hasilnya sangat berbeda antarzona:

| Ukuran | Hasil |
|---|---|
| Jarak terdekat bertanda 2017 -> 2026 (4.790 titik) | median `-14,1 m`, rerata `+3,7 m` (P10 `-325,6 m`, P90 `+395,6 m`); `60,8%` titik terindikasi mundur |
| Transek zona Utara (n=32) | median `+20 m` (mundur ke timur), rentang `-370..+150 m` |
| Transek zona Tengah (n=31) | median `+140 m`, `80,6%` transek mundur, maks `+580 m` |
| Transek Utara+Tengah (n=63) | median `+40 m`, rerata `+68,9 m` |
| Transek zona Selatan (n=32) | **tidak diinterpretasikan** (lihat kasus gagal) |

Median jarak bertanda (`14 m`) hanya sekitar 1,5 piksel 10 m, dan `B11` pada MNDWI beresolusi native 20 m, sehingga pergeseran puluhan meter berada dekat batas ketidakpastian posisi. Pergeseran zona Tengah (ratusan meter) jauh di atas batas itu. Laju indikatif zona Tengah ≈ `140 m / 9 tahun ≈ 15,6 m/tahun`, hanya dua titik waktu dan belum dikoreksi pasang-surut.

**Sebaran spasial.** Kemunduran terkuat di zona Tengah (hilangnya pematang/pulau kecil terdepan, `figures/01_land_water_change_map.png`). Luas perairan pedalaman naik `911,40 -> 1.878,52 ha` dan laut utama turun `6.461,29 -> 5.970,19 ha`, sebagian besar akibat struktur melengkung baru di barat daya.

## 2. Klaim–bukti–batasan
1. **Klaim:** batas daratan di AOI bergeser ke arah darat terutama di zona Tengah, dengan kehilangan bersih daratan `188,75 ha`. **Bukti:** tabel transisi dan transek di atas. **Batasan:** hanya dua tanggal, pasang-surut belum diverifikasi, dan belum ada evaluasi terhadap ground truth.
2. **Klaim:** angka bersih `-188,75 ha` stabil bila ambang Otsu bergeser sama pada kedua tahun (`-184,5` s.d. `-192,2 ha` untuk ±0,05), tetapi tidak bila ambang berbeda. **Bukti:** `threshold_uncertainty_net_change.csv`; dengan offset independen ±0,05 hasil berkisar `+42,5` s.d. `-419,2 ha`. **Batasan:** ini perkiraan orde besar dari tabel sensitivitas pra-morfologi, bukan selang kepercayaan.
3. **Klaim:** perubahan ini belum dapat disebut abrasi. **Bukti:** air -> darat `378,54 ha` menunjukkan ada akresi/reklamasi/surut juga. **Batasan:** pasang-surut, sedimentasi, tambak, dan mangrove tidak dipisahkan oleh data yang ada.

## 3. Evaluasi terhadap ground truth (150 titik referensi)

Label manual diisi satu anotator (Ariel) dari citra Sentinel-2 L2A True/False Color **tanpa melihat mask segmentasi**. Sebaran label: 2017 air 96 / darat 54; 2026 air 97 / darat 53; 11 titik berubah label antar tahun (6 darat->air, 5 air->darat). Stratum `transisi` (50 titik) diambil dari batas kelas SCL Water produk L2A, bukan dari garis pantai hasil segmentasi. Titik yang jatuh pada piksel SCL 7 (tidak valid) dilewati: 5 titik pada 2017 dan 7 titik pada 2026. Metrik lengkap: `reports/analysis/tables/accuracy_metrics.csv`.

| Tahun | Metode | Stratum | n | Akurasi | Presisi | Recall | F1 | IoU |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 2017 | Otsu (mask bersih) | semua | 145 | 0,910 | 0,918 | 0,947 | 0,933 | 0,874 |
| 2017 | Otsu (mask bersih) | acak_spasial | 97 | 0,928 | 0,915 | 0,985 | 0,949 | 0,903 |
| 2017 | Otsu (mask bersih) | transisi | 48 | 0,875 | 0,926 | 0,862 | 0,893 | 0,806 |
| 2026 | Otsu (mask bersih) | semua | 143 | 0,888 | 0,925 | 0,905 | 0,915 | 0,843 |
| 2026 | Otsu (mask bersih) | acak_spasial | 95 | 0,884 | 0,930 | 0,917 | 0,923 | 0,857 |
| 2026 | Otsu (mask bersih) | transisi | 48 | 0,896 | 0,909 | 0,870 | 0,889 | 0,800 |
| 2017 | Sauvola lokal | semua | 145 | 0,552 | 0,841 | 0,389 | 0,532 | 0,363 |
| 2026 | Sauvola lokal | semua | 143 | 0,483 | 0,769 | 0,316 | 0,448 | 0,288 |

Matriks konfusi Otsu (positif = air): 2017 TP 90, FP 8, FN 5, TN 42; 2026 TP 86, FP 7, FN 9, TN 41. Evaluasi ini mengonfirmasi secara kuantitatif bahwa Otsu jauh mengungguli Sauvola pada AOI ini (IoU 0,87/0,84 vs 0,36/0,29) — konsisten dengan kegagalan Sauvola di laut homogen yang dijelaskan pada Tahap 4.

**Keterbatasan evaluasi:** (1) label berasal dari citra Sentinel-2 yang sama, sehingga independen terhadap metode segmentasi tetapi tidak terhadap sensor; (2) anotator tunggal, belum ada kesepakatan antar-anotator; (3) resolusi 10 m membuat piksel campuran tambak/pematang sulit dilabel (sebagian label `darat` di tambak gelap berlawanan dengan SCL Water); (4) 5–7 titik dilewati karena SCL 7.

## 4. Kasus gagal yang dijelaskan: transek zona Selatan
Pergeseran transek mencapai `-3.710 m` s.d. `+3.300 m`. Penyebabnya bukan pergerakan pantai: pada 2026 muncul tanggul/jalan melengkung (`figures` Tahap 6, peta overlay) yang menutup cekungan air dari laut utama. Aturan "tepi laut = kolom laut pertama sebelum non-laut" lalu melompat antara sisi tanggul dan tepi cekungan. Zona ini dikeluarkan dari ringkasan utama; pengukuran yang layak butuh garis referensi digitasi manual atau tanggul diperlakukan sebagai garis pantai baru.

## 5. Sumber galat (dari yang paling berpengaruh menurut bukti saat ini)
- **Ambang segmentasi:** ±0,05 setara ±106–124 ha luas air per tahun (`threshold_sensitivity.csv`).
- **Piksel dikeluarkan:** SCL 7 menutup `7,62%` (2017) dan `5,47%` (2026) AOI, terkonsentrasi di area tambak/pesisir (area putih pada peta transisi); luas perubahan hanya dihitung di piksel valid bersama.
- **Pasang-surut:** jam akuisisi ±02:59:50 UTC (≈10:00 WIB); tinggi pasang tidak diverifikasi, sehingga garis tepi dan tambak bisa tampak berbeda antartanggal.
- **Resolusi:** B11/SCL native 20 m.
- **Sensor:** Sentinel-2A (2017) vs 2B (2026), versi pemrosesan berbeda (N0500 vs N0512).
- **Label referensi:** anotator tunggal, label dari sensor yang sama, dan sebagian piksel campuran tambak/pematang sulit dilabel; akurasi 0,91/0,89 berlaku untuk 150 titik ini, bukan untuk seluruh AOI.

## 6. Yang perlu diputuskan kelompok
1. ~~Melabel 150 titik referensi~~ — **selesai**: 150 titik berlabel (lihat bagian 3); bila ada waktu, tambah anotator kedua untuk menghitung kesepakatan antar-anotator.
2. Memeriksa data pasang-surut resmi (mis. BMKG/BIG) untuk dua jam akuisisi.
3. Menentukan perlakuan tanggul 2026 pada pengukuran jarak.
