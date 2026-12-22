"""Pengaturan: printer, geseran, tampilan, kata sandi, cadangan, dan impor."""
import os
import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QDialog, QFileDialog, QFormLayout, QInputDialog, QLineEdit,
                               QListWidget, QListWidgetItem, QVBoxLayout, QWidget)

from .. import cetak
from ..brankas import FileRusak, SandiSalah
from . import alur_cetak, tema
from .daftar import Halaman
from .isi import gulir

BERKAS = "Cadangan Cetak Slip (*.cadslip)"


class HalamanAtur(Halaman):
    def __init__(self, jendela):
        super().__init__(jendela, "Pengaturan", "Pilihan printer dan geseran disimpan khusus untuk komputer ini.")
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(4, 4, 14, 14)
        l.setSpacing(18)

        k, kl = tema.kartu()
        kl.addWidget(tema.label("Printer dan geseran cetak", "subjudul"))
        f = QFormLayout()
        self.printer = tema.Pilihan()
        self.printer.activated.connect(self._printer)
        f.addRow("Printer", self.printer)
        self.untuk = tema.Pilihan()
        self.untuk.activated.connect(self._isi_geser)
        f.addRow("Geseran untuk", self.untuk)
        self.dx, self.dy = tema.mm(0, -50, 50, .5), tema.mm(0, -50, 50, .5)
        self.dx.valueChanged.connect(self._geser)
        self.dy.valueChanged.connect(self._geser)
        f.addRow("Ke kanan (minus = ke kiri)", self.dx)
        f.addRow("Ke bawah (minus = ke atas)", self.dy)
        kl.addLayout(f)
        kl.addWidget(tema.label("Caranya: tekan Cetak Uji di Isi & Cetak, tempelkan hasilnya ke slip asli, ukur selisihnya, "
                                "lalu isikan di sini. Geseran per slip ditambahkan ke geseran semua slip.", "redup", True))
        l.addWidget(k)

        k, kl = tema.kartu()
        kl.addWidget(tema.label("Data", "subjudul"))
        kl.addWidget(tema.label("Cadangan terenkripsi dan dibuka dengan kata sandi yang berlaku saat cadangan dibuat. "
                                "Untuk pindah komputer, salin seluruh folder aplikasi, atau cadangkan di sini lalu impor di sana.",
                                "redup", True))
        kl.addLayout(tema.baris(tema.tombol("Cadangkan Data…", self.cadangkan, "utama"), tema.tombol("Impor Data…", self.impor)))
        l.addWidget(k)

        k, kl = tema.kartu()
        kl.addWidget(tema.label("Keamanan dan tampilan", "subjudul"))
        f = QFormLayout()
        self.menit = tema.Bulat()
        self.menit.setRange(1, 240)
        self.menit.setSuffix(" menit")
        self.menit.setValue(self.b.db["atur"]["kunci_menit"])
        self.menit.valueChanged.connect(self._menit)
        f.addRow("Kunci otomatis setelah", self.menit)
        self.tema = tema.Pilihan()
        self.tema.addItem("Terang", "terang")
        self.tema.addItem("Gelap", "gelap")
        self.tema.setCurrentIndex(self.tema.findData(self.b.db["atur"]["tema"]))
        self.tema.activated.connect(self._tema)
        f.addRow("Tema", self.tema)
        kl.addLayout(f)
        kl.addLayout(tema.baris(tema.tombol("Ganti Kata Sandi…", self.sandi)))
        l.addWidget(k)
        l.addStretch(1)
        self.l.addWidget(gulir(w), 1)
        self.muat()

    def muat(self):
        self.printer.clear()
        self.printer.addItems(cetak.daftar_printer() or ["(belum ada printer terpasang)"])
        self.printer.setCurrentIndex(max(0, self.printer.findText(alur_cetak.printer_aktif(self.b))))
        self.untuk.clear()
        self.untuk.addItem("Semua slip", "umum")
        for s in sorted(self.b.db["slip"], key=lambda s: s["nama"].casefold()):
            self.untuk.addItem(s["nama"], s["id"])
        self._isi_geser()

    def _printer(self, _):
        if self.printer.currentText() in cetak.daftar_printer():
            self.b.mesin()["printer"] = self.printer.currentText()
            self.b.simpan()
        self._isi_geser()

    def _isi_geser(self, _=0):
        g = self.b.mesin()["geser"].get(alur_cetak.printer_aktif(self.b), {}).get(self.untuk.currentData(), [0, 0])
        for w, v in zip((self.dx, self.dy), g):
            w.blockSignals(True)
            w.setValue(v)
            w.blockSignals(False)

    def _geser(self, _):
        self.b.atur_geser(alur_cetak.printer_aktif(self.b), self.untuk.currentData(), self.dx.value(), self.dy.value())
        self.b.simpan()

    def _menit(self, v):
        self.b.db["atur"]["kunci_menit"] = v
        self.b.simpan()
        self.j.atur_kunci()

    def _tema(self, _):
        self.b.db["atur"]["tema"] = self.tema.currentData()
        self.b.simpan()
        self.j.pakai_tema()

    def sandi(self):
        from .masuk import DialogSandi, tampil_kode
        d = DialogSandi(self, self.b)
        if d.exec():
            tampil_kode(self, self.b.ganti_sandi(d.baru.text()))

    def cadangkan(self):
        d = DialogCadangan(self, self.b)
        if not d.exec():
            return
        path, _ = QFileDialog.getSaveFileName(self, "Simpan cadangan", time.strftime("cadangan-slip-%Y-%m-%d.cadslip"), BERKAS)
        if not path:
            return
        if not path.lower().endswith(".cadslip"):
            path += ".cadslip"
        try:
            self.b.cadangkan(path, d.pilihan())
        except OSError as e:
            tema.gagal(self, f"Cadangan gagal disimpan: {e.strerror}")
            return
        tema.info(self, f"Cadangan tersimpan:\n{path}\n\nIngat kata sandi Anda sekarang, karena itu yang diminta saat impor.")

    def impor(self):
        path, _ = QFileDialog.getOpenFileName(self, "Pilih cadangan", "", BERKAS)
        if not path:
            return
        while True:
            s, ok = QInputDialog.getText(self, "Impor Data", "Kata sandi saat cadangan dibuat", QLineEdit.Password)
            if not ok:
                return
            try:
                paket = self.b.baca_cadangan(path, s)
                break
            except SandiSalah:
                tema.gagal(self, "Kata sandi tidak cocok dengan cadangan ini.")
            except FileRusak as e:
                tema.gagal(self, str(e))
                return
        n = len(paket["db"]["slip"])
        cara = tema.tanya(self, f"Cadangan berisi {n} slip dan {len(paket['db']['isian'])} isian.\n\n"
                          "Gabungkan dengan data yang ada, atau ganti semua data di komputer ini?",
                          "Gabungkan", "Ganti Semua", "Batal")
        if cara == 2:
            return

        def bentrok(nama):
            return ("timpa", "keduanya", "lewati")[tema.tanya(
                self, f"Slip “{nama}” sudah ada di komputer ini.", "Timpa", "Simpan Keduanya", "Lewati")]
        try:
            cadangan, masuk = self.b.impor(paket, cara == 1, bentrok)
        except Exception as e:
            tema.gagal(self, f"Impor gagal dan data lama tidak berubah.\n\n{e}")
            return
        self.j.segarkan()
        tema.info(self, f"{masuk} slip masuk.\n\nData sebelum impor dicadangkan di:\ncadangan-otomatis/{os.path.basename(cadangan)}")


class DialogCadangan(QDialog):
    def __init__(self, induk, b):
        super().__init__(induk)
        self.setWindowTitle("Cadangkan Data")
        self.setMinimumWidth(440)
        l = QVBoxLayout(self)
        l.setContentsMargins(22, 20, 22, 20)
        self.semua = QCheckBox("Semua data, termasuk riwayat")
        self.semua.setChecked(True)
        l.addWidget(self.semua)
        l.addWidget(tema.label("Atau pilih slip tertentu (beserta isian tersimpannya):", "redup"))
        self.d = QListWidget()
        for s in b.db["slip"]:
            i = QListWidgetItem(s["nama"])
            i.setData(Qt.UserRole, s["id"])
            i.setCheckState(Qt.Unchecked)
            self.d.addItem(i)
        self.d.setEnabled(False)
        self.semua.toggled.connect(self.d.setDisabled)
        l.addWidget(self.d)
        l.addLayout(tema.baris(None, tema.tombol("Batal", self.reject), tema.tombol("Lanjut", self.lanjut, "utama")))

    def pilihan(self):
        if self.semua.isChecked():
            return None
        return {self.d.item(i).data(Qt.UserRole) for i in range(self.d.count())
                if self.d.item(i).checkState() == Qt.Checked}

    def lanjut(self):
        if self.pilihan() == set():
            tema.gagal(self, "Centang minimal satu slip.")
        else:
            self.accept()
