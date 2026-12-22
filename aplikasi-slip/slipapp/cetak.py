"""Pencetakan dengan ukuran kertas sesuai slip."""
import re

from PySide6.QtCore import QMarginsF, QSizeF
from PySide6.QtGui import QPageLayout, QPageSize, QPainter
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo

from . import gambar


class GagalCetak(Exception):
    pass


def daftar_printer():
    return list(QPrinterInfo.availablePrinterNames())


def printer_bawaan():
    """Utamakan Epson PLQ, lalu dot matrix lain, lalu printer bawaan Windows."""
    semua = daftar_printer()
    for pola in (r"PLQ", r"\b(LQ|LX|FX|DFX)[- ]?\d", r"dot ?matrix"):
        for n in semua:
            if re.search(pola, n, re.I):
                return n
    return QPrinterInfo.defaultPrinterName() or (semua[0] if semua else "")


def siapkan(nama, slip, pdf=None):
    """(printer, ukuran_ditolak). ukuran_ditolak = (w, h) nyata bila driver tidak menurut."""
    p = QPrinter(QPrinter.HighResolution)
    if pdf:
        p.setOutputFormat(QPrinter.PdfFormat)
        p.setOutputFileName(pdf)
    else:
        if nama not in daftar_printer():
            raise GagalCetak(f"Printer “{nama}” tidak ditemukan di komputer ini.")
        p.setPrinterName(nama)
    p.setFullPage(True)
    p.setPageSize(QPageSize(QSizeF(slip["w"], slip["h"]), QPageSize.Millimeter,
                            "Slip", QPageSize.ExactMatch))
    p.setPageOrientation(QPageLayout.Portrait)
    p.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Millimeter)
    r = p.pageLayout().fullRect(QPageLayout.Millimeter)
    beda = abs(r.width() - slip["w"]) > 2 or abs(r.height() - slip["h"]) > 2
    return p, ((r.width(), r.height()) if beda else None)


def cetak(printer, slip, teks, latar=None, geser=(0, 0), uji=False, judul="Slip"):
    """Kirim satu slip. latar diisi hanya pada mode 'seluruh slip'."""
    printer.setDocName(judul)
    p = QPainter()
    if not p.begin(printer):
        raise GagalCetak("Printer tidak bisa dipakai. Periksa apakah printer menyala dan tersambung.")
    # Resolusi mendatar dan tegak printer 24-pin bisa berbeda
    p.scale(printer.logicalDpiX() / 25.4, printer.logicalDpiY() / 25.4)
    p.translate(*geser)
    if uji:
        gambar.gambar_uji(p, slip)
    else:
        gambar.gambar_slip(p, slip, teks, latar)
    if not p.end() or printer.printerState() == QPrinter.Error:
        raise GagalCetak("Pencetakan gagal di tengah jalan. Periksa printer.")
