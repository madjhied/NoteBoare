"""Pratinjau slip sebagai lembar kertas."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from .. import gambar


class Pratinjau(QWidget):
    def __init__(self):
        super().__init__()
        self.slip = self.latar = self.fokus = None
        self.teks, self.lebih = {}, set()
        self.setMinimumSize(320, 220)

    def tampil(self, slip, teks, data_gambar=None):
        self.slip, self.teks = slip, teks
        self.latar = QImage.fromData(data_gambar) if data_gambar else None
        self.segarkan(teks)

    def segarkan(self, teks):
        self.teks = teks
        self.lebih = {f["id"] for f in gambar.kelebihan(self.slip, teks)} if self.slip else set()
        self.update()

    def paintEvent(self, _):
        if not self.slip:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.slip
        k = min((self.width() - 44) / s["w"], (self.height() - 44) / s["h"])
        w, h = s["w"] * k, s["h"] * k
        x, y = (self.width() - w) / 2, (self.height() - h) / 2
        p.setPen(Qt.NoPen)
        for i in range(12, 0, -1):          # bayangan lembut di bawah kertas
            p.setBrush(QColor(10, 30, 38, 5))
            p.drawRoundedRect(QRectF(x - i * .6, y + 5 - i * .3, w + i * 1.2, h + i), 4 + i * .5, 4 + i * .5)
        p.fillRect(QRectF(x, y, w, h), QColor("white"))
        p.setClipRect(QRectF(x, y, w, h))
        p.translate(x, y)
        p.scale(k, k)
        if self.latar and not self.latar.isNull():
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(QRectF(0, 0, s["w"], s["h"]), self.latar)
        for f in s["forms"]:
            lebih = f["id"] in self.lebih
            warna = QColor("#C62F20") if lebih else QColor("#0E7C74")
            pena = QPen(warna, 2 if lebih or f["id"] == self.fokus else 1)
            pena.setCosmetic(True)
            if not lebih and f["id"] != self.fokus:
                pena.setStyle(Qt.DotLine)
            isi = QColor(warna)
            isi.setAlpha(40 if lebih or f["id"] == self.fokus else 12)
            p.setPen(pena)
            p.setBrush(isi)
            for r in gambar.kotak_form(f):
                p.drawRect(r)
            gambar.gambar_teks(p, f, self.teks.get(f["id"], ""), QColor("#A3261A" if lebih else "#101C5C"))
