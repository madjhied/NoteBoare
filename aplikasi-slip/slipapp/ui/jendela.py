"""Jendela utama: menu, kunci otomatis, dan perpindahan halaman."""
import os

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QApplication, QButtonGroup, QHBoxLayout, QMainWindow, QStackedWidget,
                               QVBoxLayout, QWidget)

from ..brankas import Brankas
from ..gambar import ASET
from . import tema
from .atur import HalamanAtur
from .daftar import HalamanRiwayat, HalamanRutin
from .isi import HalamanIsi
from .kelola import DialogSlip, HalamanKelola, PengaturForm
from .masuk import LayarMasuk

MENU = (("🖨", "Isi & Cetak", HalamanIsi), ("⭐", "Slip Rutin", HalamanRutin), ("🗂", "Kelola Slip", HalamanKelola),
        ("🕘", "Riwayat", HalamanRiwayat), ("⚙", "Pengaturan", HalamanAtur))


class Jendela(QMainWindow):
    def __init__(self, folder):
        super().__init__()
        self.b = Brankas(folder)
        self.setWindowTitle("Cetak Slip")
        self.setWindowIcon(QIcon(os.path.join(ASET, "ikon.png")))
        self.resize(1240, 780)
        self.setMinimumSize(1040, 640)
        self.pakai_tema()
        self.lapis = QStackedWidget()
        self.setCentralWidget(self.lapis)
        self.masuk = LayarMasuk(self.b)
        self.masuk.berhasil.connect(self.terbuka)
        self.lapis.addWidget(self.masuk)
        self.utama = None
        self.waktu = QTimer(self, singleShot=True)
        self.waktu.timeout.connect(self.kunci)
        QApplication.instance().installEventFilter(self)

    def pakai_tema(self):
        QApplication.instance().setStyleSheet(tema.gaya(self.b.db["atur"]["tema"] if self.b.db else "terang"))

    def _bangun(self):
        self.utama = QWidget()
        l = QHBoxLayout(self.utama)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(0)
        menu = QWidget()
        menu.setObjectName("menu")
        menu.setAttribute(Qt.WA_StyledBackground)
        menu.setFixedWidth(220)
        m = QVBoxLayout(menu)
        m.setContentsMargins(14, 22, 14, 18)
        m.setSpacing(8)
        m.addWidget(tema.label("Cetak Slip", "merek"))
        self.isi, self.hal = QStackedWidget(), []
        self.grup = QButtonGroup(self)
        for i, (ikon, nama, Kelas) in enumerate(MENU):
            t = tema.tombol(f"{ikon}   {nama.replace('&', '&&')}", lambda n=i: self.ke(n))
            t.setCheckable(True)
            self.grup.addButton(t, i)
            m.addWidget(t)
            h = Kelas(self)
            self.hal.append(h)
            self.isi.addWidget(h)
        m.addStretch(1)
        m.addWidget(tema.tombol("🔒   Kunci", self.kunci))
        l.addWidget(menu)
        l.addWidget(self.isi, 1)
        self.lapis.addWidget(self.utama)
        self.ke(0)

    def terbuka(self):
        self.pakai_tema()
        if not self.utama:
            self._bangun()
        self.lapis.setCurrentWidget(self.utama)
        self.atur_kunci()

    def ke(self, i):
        self.grup.button(i).setChecked(True)
        self.hal[i].muat()
        self.isi.setCurrentIndex(i)

    def segarkan(self):
        for h in self.hal:
            h.muat()

    def kabar(self, teks):
        self.statusBar().showMessage(teks, 7000)

    # --- antarhalaman
    def buka_isian(self, iid):
        self.ke(0)
        self.hal[0].buka_isian(iid)

    def buka_isi(self, sid, isi):
        self.ke(0)
        self.hal[0].buka(sid, isi)

    def tambah_slip(self):
        d = DialogSlip(self, self.b)
        if not d.exec():
            return
        self.ke(2)
        if d.ditemukan is not None:
            tema.info(self, (f"{d.ditemukan} form ditemukan. Ini baru usulan: periksa letaknya, beri nama, dan pilih jenisnya."
                             if d.ditemukan else "Tidak ada form yang terdeteksi. Tambahkan sendiri dengan tombol Tambah Form."))
        self.atur_form(d.slip["id"])

    def atur_form(self, sid):
        PengaturForm(self, self.b, self.b.slip(sid)).exec()
        self.isi.currentWidget().muat()

    # --- kunci otomatis
    def atur_kunci(self):
        self.waktu.start(self.b.db["atur"]["kunci_menit"] * 60000)

    def terkunci(self):
        return self.lapis.currentWidget() is self.masuk

    def kunci(self):
        if self.terkunci():
            return
        self.lapis.setCurrentWidget(self.masuk)
        self.waktu.stop()
        # Dialog yang masih terbuka ikut ditutup supaya datanya tidak terlihat
        for _ in range(10):
            d = QApplication.activeModalWidget()
            if d is None:
                break
            d.paksa = True
            d.close()
            if d.isVisible():
                d.hide()

    def eventFilter(self, o, e):
        if self.b.db and self.waktu.isActive() and e.type() in (
                QEvent.KeyPress, QEvent.MouseButtonPress, QEvent.MouseMove, QEvent.Wheel):
            self.waktu.start()
        return False
