"""Slip Rutin, cetak berurutan, dan Riwayat."""
import copy

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QHeaderView, QInputDialog, QLineEdit,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .. import model
from . import alur_cetak, tema
from .isi import Formulir, gulir


def tabel(kolom):
    t = QTableWidget(0, len(kolom))
    t.setHorizontalHeaderLabels(kolom)
    t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(42)
    t.setAlternatingRowColors(True)
    t.setShowGrid(False)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    return t


class Halaman(QWidget):
    def __init__(self, jendela, judul, ket):
        super().__init__()
        self.j, self.b = jendela, jendela.b
        self.setObjectName("halaman")
        self.l = QVBoxLayout(self)
        self.l.setContentsMargins(26, 22, 26, 22)
        self.l.setSpacing(14)
        self.l.addWidget(tema.label(judul, "judul"))
        self.l.addWidget(tema.label(ket, "redup", True))

    def pencari(self, contoh):
        self.cari = QLineEdit()
        self.cari.setPlaceholderText(contoh)
        self.cari.setClearButtonEnabled(True)
        self.cari.textChanged.connect(self.muat)
        self.l.addWidget(self.cari)

    def terpilih(self):
        r = self.t.currentRow()
        if r < 0:
            tema.info(self, "Pilih dulu salah satu baris di daftar.")
            return None
        return self.t.item(r, 0).data(Qt.UserRole)


class HalamanRutin(Halaman):
    def __init__(self, jendela):
        super().__init__(jendela, "Slip Rutin", "Isian tersimpan, misalnya Biaya A, Biaya B, Biaya C. "
                         "Klik dua kali untuk membuka, atau centang beberapa untuk dicetak berurutan.")
        self.centang = set()
        self.pencari("Cari nama isian, slip, atau nomor rekening…")
        self.t = tabel(["Nama isian", "Slip", "Data tetap"])
        self.t.itemChanged.connect(self._centang)
        self.t.itemDoubleClicked.connect(lambda i: i.column() and self.buka())
        self.l.addWidget(self.t, 1)
        self.l.addLayout(tema.baris(
            tema.tombol("Buka & Isi", self.buka, "utama"), tema.tombol("Salin", self.salin),
            tema.tombol("Ganti Nama", self.ganti_nama), tema.tombol("Hapus", self.hapus, "bahaya"),
            None, tema.tombol("🖨  Cetak yang Dicentang", self.berurutan, "utama")))
        self.muat()

    def muat(self):
        kata = self.cari.text().casefold()
        self.t.blockSignals(True)
        self.t.setRowCount(0)
        self.centang &= {i["id"] for i in self.b.db["isian"]}
        for i in sorted(self.b.db["isian"], key=lambda i: i["nama"].casefold()):
            s = self.b.slip(i["slip"])
            if not s:
                continue
            ringkas = " · ".join(model.ringkas(f, i["isi"][f["id"]]) for f in s["forms"] if f["tetap"] and i["isi"].get(f["id"]))
            if kata not in f"{i['nama']} {s['nama']} {ringkas}".casefold():
                continue
            r = self.t.rowCount()
            self.t.insertRow(r)
            for k, teks in enumerate((i["nama"], s["nama"], ringkas)):
                self.t.setItem(r, k, QTableWidgetItem(teks))
            a = self.t.item(r, 0)
            a.setData(Qt.UserRole, i["id"])
            a.setFlags(a.flags() | Qt.ItemIsUserCheckable)
            a.setCheckState(Qt.Checked if i["id"] in self.centang else Qt.Unchecked)
        self.t.blockSignals(False)

    def _centang(self, it):
        if it.column() == 0:
            (self.centang.add if it.checkState() == Qt.Checked else self.centang.discard)(it.data(Qt.UserRole))

    def buka(self):
        if iid := self.terpilih():
            self.j.buka_isian(iid)

    def _nama(self, judul, awal, slip, kecuali=None):
        nama, ok = QInputDialog.getText(self, judul, "Nama isian", text=awal)
        nama = nama.strip()
        if not ok or not nama:
            return None
        if any(i["slip"] == slip and i["id"] != kecuali and i["nama"].casefold() == nama.casefold()
               for i in self.b.db["isian"]):
            tema.gagal(self, f"Nama “{nama}” sudah dipakai untuk slip ini.")
            return None
        return nama

    def salin(self):
        if iid := self.terpilih():
            i = self.b.isian(iid)
            if nama := self._nama("Salin Isian", i["nama"] + " (salinan)", i["slip"]):
                self.b.db["isian"].append(dict(copy.deepcopy(i), id=model.id_baru(), nama=nama))
                self.b.simpan()
                self.muat()

    def ganti_nama(self):
        if iid := self.terpilih():
            i = self.b.isian(iid)
            if nama := self._nama("Ganti Nama", i["nama"], i["slip"], iid):
                i["nama"] = nama
                self.b.simpan()
                self.muat()

    def hapus(self):
        if iid := self.terpilih():
            if tema.tanya(self, f"Hapus isian “{self.b.isian(iid)['nama']}”?", "Hapus", "Batal") == 0:
                self.b.db["isian"] = [i for i in self.b.db["isian"] if i["id"] != iid]
                self.b.simpan()
                self.muat()

    def berurutan(self):
        pilih = sorted((i for i in self.b.db["isian"] if i["id"] in self.centang), key=lambda i: i["nama"].casefold())
        if not pilih:
            tema.info(self, "Centang dulu isian yang mau dicetak.")
            return
        CetakBerurutan(self, self.b, pilih).exec()


class CetakBerurutan(QDialog):
    def __init__(self, induk, b, isian):
        super().__init__(induk)
        self.b, self.kartu = b, []
        self.setWindowTitle("Cetak Berurutan")
        self.resize(720, 680)
        l = QVBoxLayout(self)
        l.setContentsMargins(22, 20, 22, 20)
        l.addWidget(tema.label("Isi nilai tiap slip", "judul"))
        l.addWidget(tema.label("Aplikasi berhenti sebelum tiap slip supaya Anda sempat memasukkan kertasnya.", "redup", True))
        w = QWidget()
        d = QVBoxLayout(w)
        d.setSpacing(14)
        for i in isian:
            s = b.slip(i["slip"])
            k, kl = tema.kartu()
            kl.addWidget(tema.label(f"{i['nama']}  ·  {s['nama']}", "subjudul"))
            f = Formulir(s, model.isi_awal(s, i["isi"]), hanya_berubah=True)
            kl.addWidget(f)
            d.addWidget(k)
            self.kartu.append((i, s, f))
        d.addStretch(1)
        l.addWidget(gulir(w), 1)
        l.addLayout(tema.baris(None, tema.tombol("Tutup", self.reject), tema.tombol("🖨  Mulai Cetak", self.mulai, "utama")))
        self.kartu[0][2].mulai()

    def mulai(self):
        siap = []
        for i, s, f in self.kartu:           # semua diperiksa dulu sebelum kertas pertama
            teks = alur_cetak.periksa(self, s, f.isi, i["nama"])
            if not teks:
                return
            siap.append((i, s, f, teks))
        selesai = 0
        for n, (i, s, f, teks) in enumerate(siap, 1):
            j = tema.tanya(self, f"Slip {n} dari {len(siap)}: {i['nama']}\n\nMasukkan kertas “{s['nama']}” "
                           f"({s['w']:g} × {s['h']:g} mm), lalu tekan Cetak.", "Cetak", "Lewati", "Berhenti")
            if j == 1:
                continue
            if j == 2 or not alur_cetak.kirim(self, self.b, s, teks, judul=i["nama"]):
                break
            alur_cetak.catat(self.b, s, f.isi, i["nama"])
            selesai += 1
        tema.info(self, f"{selesai} dari {len(siap)} slip dikirim ke printer.")
        if selesai == len(siap):
            self.accept()


class HalamanRiwayat(Halaman):
    def __init__(self, jendela):
        super().__init__(jendela, "Riwayat", "Slip yang sudah dikirim ke printer. Buka lagi untuk memeriksa atau mencetak ulang.")
        self.pencari("Cari tanggal (2026-12-22), nama, atau nilai…")
        self.t = tabel(["Waktu", "Slip", "Isian", "Nilai"])
        self.t.itemDoubleClicked.connect(lambda _: self.buka())
        self.l.addWidget(self.t, 1)
        self.l.addLayout(tema.baris(tema.tombol("Buka Lagi", self.buka, "utama"), None,
                                    tema.tombol("Hapus Baris", self.hapus, "bahaya")))
        self.muat()

    def muat(self):
        kata = self.cari.text().casefold()
        self.t.setRowCount(0)
        for r in reversed(self.b.db["riwayat"]):
            isi = (r["waktu"], r["slip_nama"], r["nama"], r["nilai"])
            if kata not in " ".join(isi).casefold():
                continue
            n = self.t.rowCount()
            self.t.insertRow(n)
            for k, teks in enumerate(isi):
                self.t.setItem(n, k, QTableWidgetItem(teks))
            self.t.item(n, 0).setData(Qt.UserRole, r["id"])
            if n >= 999:                     # cukup untuk dilihat; sisanya lewat pencarian
                break

    def buka(self):
        if rid := self.terpilih():
            r = next(r for r in self.b.db["riwayat"] if r["id"] == rid)
            if not self.b.slip(r["slip"]):
                tema.gagal(self, "Slip untuk riwayat ini sudah dihapus.")
                return
            self.j.buka_isi(r["slip"], r["isi"])

    def hapus(self):
        if rid := self.terpilih():
            if tema.tanya(self, "Hapus baris riwayat ini?", "Hapus", "Batal") == 0:
                self.b.db["riwayat"] = [r for r in self.b.db["riwayat"] if r["id"] != rid]
                self.b.simpan()
                self.muat()
