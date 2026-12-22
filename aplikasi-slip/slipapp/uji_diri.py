"""Pemeriksaan otomatis hasil .exe di Windows: CetakSlip.exe --uji-diri <folder>"""
import os
import re
import sys
import time
import traceback


def jalankan(folder):
    os.makedirs(folder, exist_ok=True)
    catatan = []
    kode = 0
    try:
        from PySide6.QtWidgets import QApplication
        from . import cetak, model
        from .ui import masuk, tema
        from .ui.jendela import Jendela
        from .ui.kelola import PengaturForm
        import cv2
        catatan.append(f"opencv {cv2.__version__}")
        app = QApplication(sys.argv[:1])
        app.setStyle("Fusion")
        app.setFont(tema.huruf_dasar())
        masuk.tampil_kode = lambda *a: None
        j = Jendela(os.path.join(folder, "data"))
        j.show()
        j.masuk.s1.setText("contoh123")
        j.masuk.s2.setText("contoh123")
        j.masuk.masuk()
        n = model.form_baru("Jumlah", 120, 30, 60, 8, "nilai", rata="kanan")
        r = model.form_baru("No Rekening", 60, 15, mode="kotak")
        t = model.form_baru("Terbilang", 60, 45, 120, 12, "terbilang", baris=2, sumber=[n["id"]])
        s = model.slip_baru("Slip Contoh", 200, 90, [r, n, t])
        j.b.db["slip"].append(s)
        j.b.simpan()
        j.segarkan()
        isi = {r["id"]: "1234567890", n["id"]: "1.500.000"}
        j.buka_isi(s["id"], isi)
        app.processEvents()
        j.grab().save(os.path.join(folder, "isi.png"))
        e = PengaturForm(j, j.b, s)
        e.show()
        e.pilih([r["id"]])
        for _ in range(3):
            app.processEvents()
        e.grab().save(os.path.join(folder, "atur.png"))
        e.close()
        teks = model.hitung(s, isi)
        assert teks[t["id"]] == "satu juta lima ratus ribu rupiah"
        p, _ = cetak.siapkan("", s, pdf=os.path.join(folder, "qt.pdf"))
        cetak.cetak(p, s, teks)
        catatan.append(f"printer: {cetak.daftar_printer()}")
        for nama in cetak.daftar_printer():
            if "Print to PDF" in nama:       # driver Windows sungguhan
                p, tolak = cetak.siapkan(nama, s)
                keluar = os.path.join(folder, "driver.pdf")
                p.setOutputFileName(keluar)
                catatan.append(f"{nama}: ukuran ditolak={tolak} dpi={p.logicalDpiX()}x{p.logicalDpiY()}")
                cetak.cetak(p, s, teks)
                for _ in range(20):          # driver menulis berkas di latar belakang
                    if os.path.exists(keluar) and os.path.getsize(keluar):
                        break
                    time.sleep(.5)
                with open(keluar, "rb") as f:
                    catatan.append(f"kertas driver: {re.findall(rb'/MediaBox *.[^]]*.', f.read())} (harap 567 x 255)")
        j.kunci()
        catatan.append("LULUS")
    except Exception:
        catatan.append(traceback.format_exc())
        kode = 1
    with open(os.path.join(folder, "laporan.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(catatan))
    return kode
