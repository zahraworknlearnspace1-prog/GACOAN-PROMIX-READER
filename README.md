# PROMIX PDF Reader — versi awal

Aplikasi Streamlit untuk membaca laporan PDF PROMIX, membuat Report Closing, dan menampilkan rekap Qty per kategori.

## Fitur versi awal
- Upload satu PDF.
- Ekstraksi Outlet, tanggal, Sales Gross, Sales Net, Porsi Mie, TC, dan AC.
- Tiga kolom Review Operasional manual.
- Preview kategori: Mie, Paket, Dimsum, Beverages, Beverages Forest - AW, dan Packaging.
- Menyediakan blok teks yang dapat disalin melalui tombol copy bawaan blok kode Streamlit.

## Menjalankan di laptop
1. Install Python 3.10 atau lebih baru.
2. Ekstrak ZIP ini.
3. Buka terminal di folder project.
4. Jalankan:

```bash
python -m venv .venv
```

Aktifkan virtual environment:
- Windows: `.venv\Scripts\activate`
- macOS/Linux: `source .venv/bin/activate`

Install library:

```bash
pip install -r requirements.txt
```

Jalankan aplikasi:

```bash
streamlit run app.py
```

Browser akan membuka alamat lokal Streamlit.

## Deploy online
Project ini dapat di-deploy ke Streamlit Community Cloud dengan menghubungkan repository GitHub yang berisi:
- `app.py`
- `promix_parser.py`
- `requirements.txt`

## Catatan akurasi
PDF contoh yang dipakai untuk rancangan ini memiliki 13 halaman dan bagian `Sales By Menu`.
Parser versi awal membaca teks PDF, bukan gambar hasil scan. Jika PDF berupa scan, diperlukan OCR.
Format laporan PROMIX dapat berubah. Selalu periksa hasil ekstraksi sebelum digunakan sebagai laporan resmi.

Pemetaan awal:
- `MIE`, `MIE ISIAN`, `MIE.` digabung ke kategori Mie.
- `ES BUAH` digabung ke Beverages.
- Baris `Total - ...` diabaikan agar tidak dihitung ganda.
- Porsi Mie diambil dari Qty pada `Total - MIE`.
