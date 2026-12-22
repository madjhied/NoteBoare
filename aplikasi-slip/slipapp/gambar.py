"""Menggambar slip dalam milimeter. Dipakai bersama oleh pratinjau dan printer."""
import os
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QPainterPath, QPen

from .model import terpilih

ASET = os.path.join(os.path.dirname(__file__), "aset")
LEBAR_HURUF = 0.602      # lebar huruf DejaVu Sans Mono terhadap tinggi em
TINGGI_KAPITAL = 0.729


@lru_cache(None)
def _huruf():
    i = QFontDatabase.addApplicationFont(os.path.join(ASET, "DejaVuSansMono.ttf"))
    fam = QFontDatabase.applicationFontFamilies(i) if i >= 0 else []
    f = QFont(fam[0] if fam else "Courier New")
    f.setPixelSize(200)
    f.setHintingPreference(QFont.PreferNoHinting)
    return f


@lru_cache(None)
def _bentuk(ch):
    p = QPainterPath()
    p.addText(0, 0, _huruf(), ch)
    return p, QFontMetricsF(_huruf()).horizontalAdvance(ch)


def _bungkus(teks, muat):
    """Pecah per kata; kata yang lebih panjang dari satu baris dipotong ke baris berikut."""
    baris, kini = [], ""
    for kata in teks.split():
        while True:
            calon = f"{kini} {kata}" if kini else kata
            if len(calon) <= muat:
                kini = calon
                break
            if kini:
                baris.append(kini)
                kini = ""
                continue
            baris.append(kata[:muat])
            kata = kata[muat:]
            if not kata:
                break
    return baris + ([kini] if kini else [])


def tata(f, teks):
    """Posisi tiap huruf: ([(huruf, x_tengah, y_dasar)], kelebihan)."""
    if not teks or f["jenis"] == "pilihan":
        return [], False
    em = f["huruf_pt"] * 25.4 / 72
    hasil = []
    if f["mode"] == "kotak":
        n, b = f["n_kotak"], f["baris"]
        langkah_x, langkah_y = f["kotak_w"] + f["kotak_jarak"], f["kotak_h"] + f["kotak_jarak"]
        lebih = len(teks) > n * b
        teks = teks[:n * b]
        geser = 0
        if b == 1:
            geser = {"kiri": 0, "tengah": (n - len(teks)) // 2, "kanan": n - len(teks)}[f["rata"]]
        for i, ch in enumerate(teks):
            r, k = divmod(i + geser, n)
            hasil.append((ch, f["x"] + k * langkah_x + f["kotak_w"] / 2,
                          f["y"] + r * langkah_y + f["kotak_h"] / 2 + em * TINGGI_KAPITAL / 2))
        return hasil, lebih
    maju = em * LEBAR_HURUF + f["spasi"]
    muat = max(1, int((f["w"] + f["spasi"] + 0.01) / maju))
    # Satu baris: spasi yang diketik pengguna dipertahankan
    baris = [teks[:muat]] if f["baris"] == 1 else _bungkus(teks, muat)
    lebih = len(teks) > muat if f["baris"] == 1 else len(baris) > f["baris"]
    tinggi = f["h"] / f["baris"]
    for r, isi in enumerate(baris[:f["baris"]]):
        sisa = f["w"] - (len(isi) * maju - f["spasi"])
        x = f["x"] + {"kiri": 0, "tengah": sisa / 2, "kanan": sisa}[f["rata"]]
        for i, ch in enumerate(isi):
            hasil.append((ch, x + i * maju + (maju - f["spasi"]) / 2,
                          f["y"] + tinggi * (r + .5) + em * TINGGI_KAPITAL / 2))
    return hasil, lebih


def kelebihan(slip, teks):
    """Form yang isinya tidak muat. Tidak boleh dipotong diam-diam."""
    return [f for f in slip["forms"] if tata(f, teks.get(f["id"], ""))[1]]


def gambar_tanda(p, f, nilai, warna):
    w, h = f["kotak_w"], f["kotak_h"]
    p.save()
    p.setPen(QPen(warna, max(.35, min(w, h) * .11), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    for o in terpilih(f, nilai):
        x, y = f["x"] + o["dx"], f["y"] + o["dy"]
        if f["tanda"] == "silang":
            p.drawLine(QPointF(x + w * .2, y + h * .2), QPointF(x + w * .8, y + h * .8))
            p.drawLine(QPointF(x + w * .8, y + h * .2), QPointF(x + w * .2, y + h * .8))
        else:
            p.drawPolyline([QPointF(x + w * a, y + h * b) for a, b in ((.18, .52), (.42, .78), (.84, .22))])
    p.restore()


def gambar_teks(p, f, teks, warna=QColor("black")):
    if f["jenis"] == "pilihan":
        gambar_tanda(p, f, teks, warna)
        return
    skala = f["huruf_pt"] * 25.4 / 72 / 200
    for ch, x, y in tata(f, teks)[0]:
        if ch == " ":
            continue
        jalur, lebar = _bentuk(ch)
        p.save()
        p.translate(x - lebar * skala / 2, y)
        p.scale(skala, skala)
        p.fillPath(jalur, warna)
        p.restore()


def kotak_form(f):
    if f["jenis"] == "pilihan":
        return [QRectF(f["x"] + o["dx"], f["y"] + o["dy"], f["kotak_w"], f["kotak_h"]) for o in f["opsi"]]
    if f["mode"] != "kotak":
        return [QRectF(f["x"], f["y"], f["w"], f["h"])]
    dx, dy = f["kotak_w"] + f["kotak_jarak"], f["kotak_h"] + f["kotak_jarak"]
    return [QRectF(f["x"] + k * dx, f["y"] + r * dy, f["kotak_w"], f["kotak_h"])
            for r in range(f["baris"]) for k in range(f["n_kotak"])]


def gambar_slip(p, slip, teks, latar=None):
    """Painter harus sudah berskala milimeter."""
    p.setRenderHint(p.RenderHint.Antialiasing)
    if latar is not None and not latar.isNull():
        p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
        p.drawImage(QRectF(0, 0, slip["w"], slip["h"]), latar)
    for f in slip["forms"]:
        gambar_teks(p, f, teks.get(f["id"], ""))


def gambar_uji(p, slip):
    """Lembar uji: bingkai form, penggaris milimeter, dan tanda 10 mm dari sudut."""
    pena = QPen(QColor("black"), 0.2)
    p.setPen(pena)
    p.setBrush(Qt.NoBrush)
    for i in range(0, int(slip["w"]) + 1):
        p.drawLine(QPointF(i, 0), QPointF(i, 4 if i % 10 == 0 else 2 if i % 5 == 0 else 1))
    for i in range(0, int(slip["h"]) + 1):
        p.drawLine(QPointF(0, i), QPointF(4 if i % 10 == 0 else 2 if i % 5 == 0 else 1, i))
    p.drawLine(QPointF(10, 6), QPointF(10, 14))
    p.drawLine(QPointF(6, 10), QPointF(14, 10))
    for f in slip["forms"]:
        for r in kotak_form(f):
            p.drawRect(r)
