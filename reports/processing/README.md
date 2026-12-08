# Artefak Preprocessing

Ringkasan dan gambar prapemrosesan dihasilkan oleh `notebooks/03_preprocessing.ipynb`.

- `tables/preprocessing_summary.csv` — jumlah piksel AOI, piksel valid, piksel dikeluarkan, dan persentase valid per tahun.
- `tables/quality_mask_summary.csv` — ringkasan quality mask.
- `figures/01_preprocessed_true_color.png` — visualisasi RGB hasil crop dan quality mask.

Quality mask mempertahankan SCL 4, 5, dan 6. Mask ini bukan ground truth garis pantai. B11 dan SCL tetap memiliki resolusi native 20 m.
