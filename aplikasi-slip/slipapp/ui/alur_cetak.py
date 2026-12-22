"""Langkah pemeriksaan dan pencetakan, dipakai semua halaman."""
import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from .. import cetak, gambar, model
from . import tema


def printer_aktif(b):
    nama = b.mesin()["printer"]
    return nama if nama in cetak.daftar_printer() else cetak.printer_bawaan()


def periksa(induk, slip, isi, nama=""):
    """Tolak isian yang tidak muat; ingatkan isian kosong."""
    teks = model.hitung(slip, isi)
    di = f" pada “{nama}”" if nama else ""
    lebih = gambar.kelebihan(slip, teks)
    if lebih:
        tema.gagal(induk, f"Isian berikut tidak muat di formnya{di}, jadi belum dicetak supaya tidak "
                   "terpotong:\n\n" + "\n".join(f"• {f['nama']}: {model.ringkas(f, teks[f['id']])}" for f in lebih)
                   + "\n\nPendekkan isiannya, atau perbesar form lewat Kelola Slip.")
        return None
    if not any(teks.values()):
        tema.gagal(induk, f"Belum ada yang diisi{di}.")
        return None
    kosong = [f["nama"] for f in slip["forms"] if not teks[f["id"]]]
    if kosong and tema.tanya(induk, f"Form ini masih kosong{di}:\n\n" + "\n".join(f"• {k}" for k in kosong[:12])
                             + ("\n…" if len(kosong) > 12 else ""), "Tetap Cetak", "Kembali") == 1:
        return None
    return teks


def kirim(induk, b, slip, teks, uji=False, judul=""):
    nama = printer_aktif(b)
    if not nama:
        tema.gagal(induk, "Belum ada printer yang terpasang di komputer ini.\n\n"
                   "Pasang dulu printernya di Windows, lalu pilih di menu Pengaturan.")
        return False
    try:
        p, nyata = cetak.siapkan(nama, slip)
        if nyata and tema.tanya(
                induk, f"Printer “{nama}” tidak menerima ukuran {slip['w']:g} × {slip['h']:g} mm dan memakai "
                f"{nyata[0]:.0f} × {nyata[1]:.0f} mm.\n\nPosisi tetap dihitung dari sudut kiri atas, tetapi "
                "bisa meleset. Sebaiknya cetak uji dulu di kertas biasa.", "Lanjut Cetak", "Batal") == 1:
            return False
        latar = None
        if slip["cetak"] == "seluruh" and not uji:
            data = b.baca_gambar(slip["gambar"])
            if not data:
                tema.gagal(induk, "Slip ini tidak punya foto, jadi hanya bisa dicetak isiannya saja.")
                return False
            latar = QImage.fromData(data)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            cetak.cetak(p, slip, teks, latar, b.geser(nama, slip["id"]), uji, judul or slip["nama"])
        finally:
            QApplication.restoreOverrideCursor()
    except cetak.GagalCetak as e:
        tema.gagal(induk, str(e))
        return False
    return True


def catat(b, slip, isi, nama=""):
    b.db["riwayat"].append(dict(id=model.id_baru(), waktu=time.strftime("%Y-%m-%d %H:%M:%S"),
                                slip=slip["id"], slip_nama=slip["nama"], nama=nama,
                                nilai=model.nilai_utama(slip, isi), isi=dict(isi)))
    b.simpan()
