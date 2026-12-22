# Cetak Slip

Aplikasi Windows portable untuk mengisi dan mencetak slip di printer dot matrix (bawaan: Epson PLQ-30).
Petunjuk pemakaian ada di `BACA-SAYA.txt`.

- Jalankan dari sumber: `pip install -r requirements.txt` lalu `python main.py`
- Uji: `pip install pytest` lalu `QT_QPA_PLATFORM=offscreen python -m pytest`
- `.exe` dibuat oleh `.github/workflows/cetak-slip.yml`; unduh dari bagian Artifacts pada halaman Actions.
