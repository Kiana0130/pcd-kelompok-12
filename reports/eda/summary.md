# Ringkasan Temuan EDA — AOI Timbulsloko

**Citra:** Sentinel-2A 27 Agustus 2017 dan Sentinel-2B 25 Agustus 2026  
**AOI:** `data/aoi/aoi_demak_timbulsloko.geojson`  
**Cakupan statistik:** 1.099.163 piksel AOI per tanggal.

## 1. Statistik band (DN tersimpan)

| Tahun | Band | Min | P2 | Median | Mean | P98 | Maks |
|---|---|---:|---:|---:|---:|---:|---:|
| 2017 | B2 | 196 | 384 | 772 | 754,56 | 1.174 | 9.600 |
| 2017 | B3 | 235 | 493 | 968 | 943,28 | 1.442 | 10.232 |
| 2017 | B4 | 169 | 270 | 588 | 692,78 | 1.690 | 11.120 |
| 2017 | B8 | 115 | 152 | 290 | 742,37 | 3.132 | 11.584 |
| 2017 | B11 | 42 | 60 | 104 | 580,06 | 3.033 | 13.503 |
| 2026 | B2 | 230 | 351 | 704 | 751,11 | 1.680 | 11.104 |
| 2026 | B3 | 230 | 385 | 854 | 886,35 | 1.934 | 14.492 |
| 2026 | B4 | 132 | 226 | 522 | 659,04 | 2.219 | 16.357 |
| 2026 | B8 | 44 | 136 | 234 | 682,40 | 3.115 | 16.338 |
| 2026 | B11 | 38 | 59 | 106 | 516,80 | 3.149 | 15.341 |

Nilai merupakan DN/value yang tersimpan pada GeoTIFF, dihitung hanya di dalam AOI. B11 berasal dari kanal dengan resolusi native 20 m dan ditempatkan pada grid ekspor 10 m; jangan menafsirkannya sebagai pengukuran spasial native 10 m.

## 2. Distribusi SCL

| Kelas SCL | 2017 | 2026 |
|---|---:|---:|
| Dark area (2) | 0,001820% | 0,002547% |
| Vegetation (4) | 4,684292% | 4,026154% |
| Not vegetated (5) | 15,027798% | 13,948250% |
| Water (6) | 72,666929% | 76,534509% |
| Low probability cloud / Unclassified (7) | 7,618979% | 5,469980% |
| Cloud medium (8) | 0,000182% | 0,018196% |
| Cloud high (9) | 0% | 0,000364% |

Proporsi SCL Water meningkat sekitar **3,8676 poin persentase**, sedangkan kelas Low probability cloud / Unclassified berkurang sekitar **2,1490 poin persentase**.

Angka tersebut mendeskripsikan klasifikasi SCL dari produk Sentinel-2, bukan pengukuran kehilangan daratan dan bukan validasi independen garis pantai.

## 3. Interpretasi visual

- Komposit True Color dan False Color menampilkan pesisir, tambak, saluran, vegetasi, dan perairan.
- Pengamatan visual awal mencatat garis air 2026 tampak berbeda dibanding 2017. Hal ini hanya hipotesis visual yang harus diuji dengan segmentasi dan pengukuran.
- Histogram menunjukkan distribusi antarperiode berbeda; perubahan ini dapat dipengaruhi kondisi permukaan, kelembapan, atmosfer, musim, pasang-surut, dan pengolahan.

## 4. Batasan

- Statistik band dihitung pada AOI, tetapi nilainya masih DN/value dan belum dikonversi ke reflektansi di notebook EDA.
- Persentase cloud AOI dihitung dari SCL kelas 8–10; cloud shadow SCL kelas 3 dicatat terpisah.
- Cloud cover metadata scene (0,29% dan 0,43%) mengacu pada seluruh scene, bukan AOI.
- Kondisi pasang-surut pada waktu akuisisi belum diverifikasi.
- EDA tidak menghasilkan kesimpulan luas abrasi atau jarak mundur garis pantai.
