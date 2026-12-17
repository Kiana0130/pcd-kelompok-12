# Representasi dan Deskripsi (Tahap 6)

Dihasilkan oleh `notebooks/06_representation.ipynb` (`src/representation.py`).

- `figures/01_shoreline_overlay.png` — peta overlay garis pantai 2017 & 2026 di atas bidang AOI (legenda, skala 2 km, arah utara, CRS, atribusi Copernicus).
- `figures/02_overlay_on_image_2017.png`, `02_overlay_on_image_2026.png` — peta overlay garis pantai di atas citra True Color hasil Tahap 3.
- `figures/03_centroid_signature.png` — signature kontur (jarak ke centroid, ternormalisasi 0–1).
- `tables/shoreline_attributes.csv` — atribut garis pantai dalam satuan fisik: panjang (km), jarak ujung ke ujung (km), sinuositas, rentang timur–barat/utara–selatan (km), jumlah langkah kode rantai, rasio energi frekuensi rendah.
- `tables/area_attributes.csv` — luas per kelas per tahun (ha) dari Tahap 5.

Catatan: `01_shoreline_overlay.png` digambar tanpa latar citra; latar citra ditampilkan pada berkas `02_overlay_on_image_*.png` yang dibuat otomatis bila raster reflektansi Tahap 3 tersedia di `data/processed/{tahun}/`.
