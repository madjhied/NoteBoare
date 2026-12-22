"""Warna, gaya, dan komponen timbul (3D halus)."""
from PySide6.QtCore import QLocale, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFrame, QGraphicsDropShadowEffect,
                               QHBoxLayout, QLabel, QMessageBox, QPushButton, QSpinBox, QVBoxLayout)

from ..gambar import ASET

WARNA = {
    "terang": dict(latar="#E3E9EC", kartu="#FBFCFC", kartu2="#F0F4F5", garis="#C6D1D6", teks="#17262C",
                   redup="#51656E", utama="#0E7C74", utama2="#12968C", tekan="#0A5C56", sisi="#083F3B",
                   tombol="#FFFFFF", tombol2="#E6ECEE", sorot="#FFF3D6", sorot_teks="#7A4B00",
                   menu="#17343B", menu2="#0F252B", menu_teks="#D5E4E6", bahaya="#B3372B", meja="#CBD5D9"),
    "gelap": dict(latar="#121C20", kartu="#1E2B30", kartu2="#26363C", garis="#3A4D55", teks="#EDF4F5",
                  redup="#A3B7BE", utama="#12897F", utama2="#17A498", tekan="#0B625B", sisi="#063B37",
                  tombol="#33464E", tombol2="#28393F", sorot="#4A3A14", sorot_teks="#FFD98A",
                  menu="#0C1518", menu2="#080F11", menu_teks="#C9DADD", bahaya="#E5766A", meja="#0D1518"),
}


def gaya(nama):
    c = WARNA[nama]
    return ("""
* { font-size: 11pt; color: %(teks)s; }
QMainWindow, QDialog, QMessageBox, #halaman { background: %(latar)s; }
QLabel { background: transparent; }
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }
#judul { font-size: 20pt; font-weight: 700; }
#subjudul { font-size: 13pt; font-weight: 600; }
#redup { color: %(redup)s; font-size: 10pt; }
#salah { color: %(bahaya)s; font-weight: 600; }
#kode { font-family: "Consolas", "DejaVu Sans Mono"; font-size: 16pt; font-weight: 700;
        background: %(sorot)s; color: %(sorot_teks)s; border-radius: 8px; padding: 14px; }
#kartu { background: %(kartu)s; border: 1px solid %(garis)s; border-radius: 14px; }
#hasil { background: %(sorot)s; color: %(sorot_teks)s; border-radius: 8px; padding: 8px 12px;
         font-size: 14pt; font-weight: 700; }
#hasilteks { background: %(kartu2)s; border-radius: 8px; padding: 8px 12px; }
#menu { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 %(menu)s, stop:1 %(menu2)s); }
#merek { color: white; font-size: 17pt; font-weight: 800; padding: 6px 8px 18px 8px; }
#menu QPushButton { background: transparent; color: %(menu_teks)s; border: 2px solid transparent;
    border-radius: 10px; text-align: left; padding: 12px 14px; font-size: 12pt; font-weight: 500; }
#menu QPushButton:hover { background: rgba(255,255,255,22); }
#menu QPushButton:focus { border-color: %(utama2)s; }
#menu QPushButton:checked { color: white; font-weight: 700;
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 %(utama2)s, stop:1 %(utama)s);
    border-bottom: 3px solid %(sisi)s; }
QPushButton { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 %(tombol)s, stop:1 %(tombol2)s);
    border: 1px solid %(garis)s; border-bottom: 3px solid %(garis)s; border-radius: 9px;
    padding: 7px 14px; font-weight: 600; }
QPushButton:hover { border-color: %(utama2)s; }
QPushButton:focus { border-color: %(utama2)s; }
QPushButton:pressed { border-bottom-width: 1px; padding-top: 9px; background: %(tombol2)s; }
QPushButton:disabled { color: %(redup)s; background: %(kartu2)s; }
QPushButton#utama { color: white; border: 1px solid %(tekan)s; border-bottom: 4px solid %(sisi)s;
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 %(utama2)s, stop:1 %(utama)s); }
QPushButton#utama:hover, QPushButton#utama:focus { background: %(utama2)s; border-color: %(menu_teks)s; border-bottom-color: %(sisi)s; }
QPushButton#utama:pressed { background: %(tekan)s; border-bottom-width: 1px; padding-top: 10px; }
QPushButton#besar { color: white; font-size: 15pt; font-weight: 800; padding: 12px 34px;
    border: 1px solid %(tekan)s; border-bottom: 5px solid %(sisi)s; border-radius: 12px;
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 %(utama2)s, stop:1 %(utama)s); }
QPushButton#besar:hover, QPushButton#besar:focus { background: %(utama2)s; }
QPushButton#besar:pressed { background: %(tekan)s; border-bottom-width: 1px; padding-top: 16px; }
QPushButton#bahaya { color: %(bahaya)s; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox { background: %(kartu)s; border: 1px solid %(garis)s;
    border-top: 2px solid %(garis)s; border-radius: 8px; padding: 6px 9px; min-height: 22px;
    selection-background-color: %(utama)s; selection-color: white; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border: 2px solid %(utama2)s; }
QComboBox QAbstractItemView, QMenu { background: %(kartu)s; color: %(teks)s; border: 1px solid %(garis)s;
    selection-background-color: %(utama)s; selection-color: white; }
QComboBox::drop-down { border: none; width: 30px; }
QComboBox::down-arrow, QSpinBox::down-arrow, QDoubleSpinBox::down-arrow { image: url("@/bawah.png"); width: 14px; height: 14px; }
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow { image: url("@/atas.png"); width: 14px; height: 14px; }
QSpinBox::up-button, QDoubleSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; border: none; width: 28px; }
QSpinBox::down-button, QDoubleSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; border: none; width: 28px; }
QCheckBox::indicator, QListWidget::indicator, QTableWidget::indicator { width: 18px; height: 18px; border: 2px solid %(redup)s; border-radius: 5px; background: %(kartu)s; }
QCheckBox::indicator:checked, QListWidget::indicator:checked, QTableWidget::indicator:checked { border-color: %(utama)s; background: %(utama)s; image: url("@/centang.png"); }
QCheckBox#silang::indicator:checked { image: url("@/silang.png"); }
QCheckBox::indicator:focus { border-color: %(utama2)s; }
QCheckBox, QRadioButton { background: transparent; spacing: 8px; }
QTableWidget, QListWidget { background: %(kartu)s; alternate-background-color: %(kartu2)s; border: 1px solid %(garis)s;
    border-radius: 10px; gridline-color: %(garis)s; }
QTableWidget::item, QListWidget::item { padding: 6px; }
QTableWidget::item:selected, QListWidget::item:selected { background: %(utama)s; color: white; }
QHeaderView::section { background: %(kartu2)s; border: none; border-bottom: 2px solid %(garis)s;
    padding: 9px; font-weight: 700; }
QTableCornerButton::section { background: %(kartu2)s; border: none; }
QGraphicsView { background: %(meja)s; border: 1px solid %(garis)s; border-radius: 10px; }
QToolTip { background: %(menu)s; color: white; border: none; padding: 5px; }
QScrollBar:vertical { background: transparent; width: 12px; }
QScrollBar::handle:vertical { background: %(garis)s; border-radius: 5px; min-height: 32px; margin: 1px; }
QScrollBar:horizontal { background: transparent; height: 12px; }
QScrollBar::handle:horizontal { background: %(garis)s; border-radius: 5px; min-width: 32px; margin: 1px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
""" % c).replace("@", ASET.replace("\\", "/"))


def bayangan(w, tebal=22, turun=5, pekat=60):
    e = QGraphicsDropShadowEffect(w)
    e.setBlurRadius(tebal)
    e.setOffset(0, turun)
    e.setColor(QColor(10, 30, 38, pekat))
    w.setGraphicsEffect(e)
    return w


def label(teks, nama="", bungkus=False):
    l = QLabel(teks)
    l.setTextFormat(Qt.PlainText)
    l.setObjectName(nama)
    l.setWordWrap(bungkus)
    return l


def tombol(teks, aksi=None, nama="", tip=""):
    b = QPushButton(teks)
    b.setObjectName(nama)
    b.setCursor(Qt.PointingHandCursor)
    b.setAutoDefault(False)
    b.setToolTip(tip)
    if aksi:
        b.clicked.connect(lambda *_: aksi())
    return b


def kartu(tegak=True, timbul=True):
    f = QFrame()
    f.setObjectName("kartu")
    l = (QVBoxLayout if tegak else QHBoxLayout)(f)
    l.setContentsMargins(18, 16, 18, 16)
    l.setSpacing(10)
    if timbul:
        bayangan(f)
    return f, l


def baris(*isi, regang=True):
    l = QHBoxLayout()
    l.setSpacing(8)
    for w in isi:
        if w is None:
            l.addStretch(1)
        else:
            l.addWidget(w)
    if regang and None not in isi:
        l.addStretch(1)
    return l


class _TanpaRoda:
    """Roda mouse menggulir halaman, bukan mengubah angka tanpa sengaja."""
    def wheelEvent(self, e):
        e.ignore()


class Pilihan(_TanpaRoda, QComboBox):
    def __init__(self):
        super().__init__()
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(12)


class Bulat(_TanpaRoda, QSpinBox):
    pass


class Desimal(_TanpaRoda, QDoubleSpinBox):
    pass


def mm(nilai=0.0, a=0.0, b=1000.0, langkah=.5, satuan=" mm"):
    s = Desimal()
    s.setDecimals(2)
    s.setRange(a, b)
    s.setSingleStep(langkah)
    s.setSuffix(satuan)
    s.setValue(nilai)
    s.setKeyboardTracking(False)
    return s


def _kotak(induk, ikon, judul, teks):
    m = QMessageBox(ikon, judul, teks, QMessageBox.NoButton, induk)
    m.setTextFormat(Qt.PlainText)
    return m


def info(induk, teks, judul="Cetak Slip"):
    m = _kotak(induk, QMessageBox.Information, judul, teks)
    m.addButton("Mengerti", QMessageBox.AcceptRole)
    m.exec()


def gagal(induk, teks, judul="Tidak bisa dilanjutkan"):
    m = _kotak(induk, QMessageBox.Warning, judul, teks)
    m.addButton("Mengerti", QMessageBox.AcceptRole)
    m.exec()


def tanya(induk, teks, *pilihan, judul="Cetak Slip"):
    """Kembalikan nomor pilihan. Pilihan terakhir dianggap batal."""
    m = _kotak(induk, QMessageBox.Question, judul, teks)
    tombol_ = [m.addButton(p, QMessageBox.RejectRole if i == len(pilihan) - 1 else QMessageBox.AcceptRole)
               for i, p in enumerate(pilihan)]
    m.setEscapeButton(tombol_[-1])
    m.setDefaultButton(tombol_[-1])
    m.exec()
    return tombol_.index(m.clickedButton()) if m.clickedButton() in tombol_ else len(pilihan) - 1


def huruf_dasar():
    QLocale.setDefault(QLocale(QLocale.Indonesian, QLocale.Indonesia))
    f = QFont("Segoe UI")
    f.setPointSize(11)
    return f
