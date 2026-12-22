"""Cetak Slip – aplikasi portable. Semua data berada di folder 'data' di sebelah aplikasi."""
import os
import sys
import traceback

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication

from slipapp.ui import tema


def folder_aplikasi():
    return os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))


def main():
    if "--uji-diri" in sys.argv:
        from slipapp.uji_diri import jalankan
        return jalankan(sys.argv[sys.argv.index("--uji-diri") + 1])
    app = QApplication(sys.argv)
    app.setApplicationName("Cetak Slip")
    app.setStyle("Fusion")
    app.setFont(tema.huruf_dasar())
    app.setStyleSheet(tema.gaya("terang"))
    folder = os.path.join(folder_aplikasi(), "data")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        tema.gagal(None, "Folder aplikasi tidak bisa ditulisi. Pindahkan ke folder lain, misalnya Dokumen.")
        return 1
    kunci = QLockFile(os.path.join(folder, "sedang-dipakai.lock"))
    kunci.setStaleLockTime(0)
    if not kunci.tryLock(200):
        tema.gagal(None, "Cetak Slip sudah terbuka, atau folder datanya tidak bisa ditulisi.")
        return 1
    from slipapp.ui.jendela import Jendela
    j = Jendela(folder)

    def galat(jenis, nilai, jejak):
        traceback.print_exception(jenis, nilai, jejak)
        tema.gagal(j, f"Terjadi kesalahan: {nilai}\n\nData yang sudah tersimpan tetap aman.", "Kesalahan")
    sys.excepthook = galat
    j.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
