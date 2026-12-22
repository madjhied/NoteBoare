"""Isi & Cetak, termasuk kartu isian yang juga dipakai cetak berurutan."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QInputDialog, QLineEdit, QScrollArea, QVBoxLayout, QWidget

from .. import angka, model
from . import alur_cetak, tema
from .kertas import Pratinjau


class Masukan(QLineEdit):
    difokus = Signal(str)

    def __init__(self, form):
        super().__init__()
        self.form = form
        if form["jenis"] == "nilai":
            self.setAlignment(Qt.AlignRight)
            self.setPlaceholderText("0")
            self.textEdited.connect(self._rapikan)

    def _rapikan(self, t):
        # Pertahankan jumlah angka di kanan kursor
        kanan = sum(c.isdigit() or c == "," for c in t[self.cursorPosition():])
        baru = angka.rapikan_ketikan(t)
        self.setText(baru)
        i = len(baru)
        while i > 0 and kanan > 0:
            i -= 1
            kanan -= baru[i].isdigit() or baru[i] == ","
        self.setCursorPosition(i)

    def focusInEvent(self, e):
        super().focusInEvent(e)
        self.difokus.emit(self.form["id"])


class _Opsi(QCheckBox):
    enter = Signal()
    difokus = Signal()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.enter.emit()
        else:
            super().keyPressEvent(e)

    def focusInEvent(self, e):
        super().focusInEvent(e)
        self.difokus.emit()


class MasukanPilihan(QWidget):
    """Beberapa kotak centang dalam satu form. Antarmukanya sama dengan Masukan."""
    difokus = Signal(str)
    textChanged = Signal(str)
    returnPressed = Signal()

    def __init__(self, form):
        super().__init__()
        self.form = form
        l = QVBoxLayout(self)
        l.setContentsMargins(2, 2, 2, 2)
        l.setSpacing(6)
        self.kotak = {}
        for o in form["opsi"]:
            k = _Opsi(o["nama"].replace("&", "&&"))
            k.setObjectName(form["tanda"])
            k.toggled.connect(lambda ya, i=o["id"]: self._ubah(i, ya))
            k.enter.connect(self.returnPressed)
            k.difokus.connect(lambda: self.difokus.emit(form["id"]))
            l.addWidget(k)
            self.kotak[o["id"]] = k
        if self.kotak:
            self.setFocusProxy(next(iter(self.kotak.values())))

    def _ubah(self, oid, ya):
        if ya and not self.form["ganda"]:
            self.setText(oid)
        self.textChanged.emit(self.text())

    def text(self):
        return ",".join(i for i, k in self.kotak.items() if k.isChecked())

    def setText(self, t):
        pilih = [o["id"] for o in model.terpilih(self.form, t)]
        for i, k in self.kotak.items():
            k.blockSignals(True)
            k.setChecked(i in pilih)
            k.blockSignals(False)

    def selectAll(self):
        pass


class Formulir(QWidget):
    """Kumpulan isian satu slip. hanya_berubah: sembunyikan form 'tetap' yang sudah terisi."""
    berubah = Signal()
    habis = Signal()
    fokus = Signal(str)

    def __init__(self, slip, isi=None, hanya_berubah=False):
        super().__init__()
        self.slip, self.isi = slip, dict(isi or {})
        self.masukan, self.hasil = {}, {}
        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(4)
        for f in slip["forms"]:
            if f["jenis"] in model.DIISI:
                if hanya_berubah and f["tetap"] and self.isi.get(f["id"]):
                    continue
                w = MasukanPilihan(f) if f["jenis"] == "pilihan" else Masukan(f)
                w.setText(self.isi.get(f["id"], ""))
                w.setAccessibleName(f["nama"])
                w.textChanged.connect(lambda _, i=f["id"], a=w: self._ubah(i, a.text()))
                w.difokus.connect(self.fokus)
                self.masukan[f["id"]] = w
            else:
                w = tema.label("", "hasil" if f["jenis"] == "jumlah" else "hasilteks", True)
                if f["jenis"] == "jumlah":
                    w.setAlignment(Qt.AlignRight)
                self.hasil[f["id"]] = w
            l.addWidget(tema.label(f["nama"], "redup"))
            l.addWidget(w)
            l.addSpacing(6)
        for w in self.masukan.values():
            w.returnPressed.connect(lambda a=w: self.lanjut(a))
        self._hitung()

    def lanjut(self, w):
        """Enter: pindah ke isian berikutnya menurut urutan slip."""
        semua = list(self.masukan.values())
        i = semua.index(w) + 1
        if i == len(semua):
            self.habis.emit()
            return
        semua[i].setFocus()
        semua[i].selectAll()
        induk = self.parentWidget()
        while induk and not isinstance(induk, QScrollArea):
            induk = induk.parentWidget()
        if induk:
            induk.ensureWidgetVisible(semua[i], 0, 60)

    def _ubah(self, fid, t):
        self.isi[fid] = t
        self._hitung()
        self.berubah.emit()

    def _hitung(self):
        self.teks = model.hitung(self.slip, self.isi)
        for fid, w in self.hasil.items():
            t = self.teks[fid]
            if model.cari(self.slip, fid)["jenis"] == "jumlah":
                t = angka.tulis(model.angka_form(self.slip, model.cari(self.slip, fid), self.isi))
            w.setText(t or "–")

    def mulai(self):
        for w in self.masukan.values():
            if not w.text():
                w.setFocus()
                return


def gulir(w):
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    s.setWidget(w)
    return s


class HalamanIsi(QWidget):
    def __init__(self, jendela):
        super().__init__()
        self.j, self.b = jendela, jendela.b
        self.slip = self.isian = self.form = None
        self.setObjectName("halaman")
        l = QVBoxLayout(self)
        l.setContentsMargins(26, 22, 26, 22)
        l.setSpacing(14)
        l.addWidget(tema.label("Isi & Cetak", "judul"))
        self.pilih = tema.Pilihan()
        self.pilih.setMinimumWidth(240)
        self.pilih.activated.connect(lambda _: self.buka(self.pilih.currentData()))
        self.pilih_isian = tema.Pilihan()
        self.pilih_isian.setMinimumWidth(220)
        self.pilih_isian.activated.connect(self._pilih_isian)
        l.addLayout(tema.baris(tema.label("Slip"), self.pilih, tema.label("Isian tersimpan"), self.pilih_isian,
                               None, tema.tombol("Kosongkan", self.kosongkan)))
        tengah = QHBoxLayout()
        tengah.setSpacing(18)
        k, self.kiri = tema.kartu()
        k.setFixedWidth(400)
        self.wadah = gulir(QWidget())
        self.kiri.addWidget(self.wadah)
        kanan, r = tema.kartu()
        self.keterangan = tema.label("", "redup")
        r.addWidget(self.keterangan)
        self.pratinjau = Pratinjau()
        r.addWidget(self.pratinjau, 1)
        tengah.addWidget(k)
        tengah.addWidget(kanan, 1)
        l.addLayout(tengah, 1)
        self.mode = tema.Pilihan()
        self.mode.addItem("Cetak isian saja", "isian")
        self.mode.addItem("Cetak seluruh slip", "seluruh")
        self.mode.activated.connect(self._mode)
        self.t_simpan = tema.tombol("💾  Simpan Isian", self.simpan)
        self.t_uji = tema.tombol("Cetak Uji", self.uji, tip="Cetak bingkai form dan penggaris di kertas biasa")
        self.t_cetak = tema.tombol("🖨  CETAK", self.cetak, "besar")
        l.addLayout(tema.baris(self.t_simpan, self.t_uji, None, self.mode, self.t_cetak))
        self.muat()

    def muat(self):
        """Segarkan daftar slip; isian yang sedang diketik dipertahankan."""
        lama = self.form.isi if self.form else {}
        sid = self.slip["id"] if self.slip else None
        self.pilih.clear()
        for s in sorted(self.b.db["slip"], key=lambda s: s["nama"].casefold()):
            self.pilih.addItem(s["nama"], s["id"])
        if not self.b.slip(sid):
            sid, lama = self.pilih.itemData(0), {}
        iid = self.isian["id"] if self.isian and self.b.isian(self.isian["id"]) else None
        self.buka(sid, lama, iid)

    def buka(self, sid, isi=None, iid=None):
        self.slip = self.b.slip(sid)
        self.isian = self.b.isian(iid)
        ada = self.slip is not None
        for w in (self.t_simpan, self.t_uji, self.t_cetak, self.mode, self.pilih, self.pilih_isian):
            w.setEnabled(ada)
        self.pilih_isian.clear()
        if not ada:
            self.form = None
            w = QWidget()
            l = QVBoxLayout(w)
            l.addWidget(tema.label("Belum ada slip", "subjudul"))
            l.addWidget(tema.label("Tambahkan slip pertama Anda dari foto, lalu atur letak formnya.", "", True))
            l.addWidget(tema.tombol("+ Tambah Slip", self.j.tambah_slip, "utama"))
            l.addStretch(1)
            self.wadah.setWidget(w)
            self.keterangan.setText("")
            self.pratinjau.tampil(None, {})
            return
        self.pilih.setCurrentIndex(self.pilih.findData(sid))
        self.pilih_isian.addItem("(isian baru)", None)
        for i in sorted((i for i in self.b.db["isian"] if i["slip"] == sid), key=lambda i: i["nama"].casefold()):
            self.pilih_isian.addItem(i["nama"], i["id"])
        self.pilih_isian.setCurrentIndex(max(0, self.pilih_isian.findData(iid)))
        self.mode.setCurrentIndex(self.mode.findData(self.slip["cetak"]))
        self.form = Formulir(self.slip, isi)
        self.form.berubah.connect(lambda: self.pratinjau.segarkan(self.form.teks))
        self.form.fokus.connect(self._fokus)
        self.form.habis.connect(self.t_cetak.setFocus)
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 8, 0)
        if self.slip["forms"]:
            l.addWidget(self.form)
        else:
            l.addWidget(tema.label("Slip ini belum punya form.", "", True))
            l.addWidget(tema.tombol("Atur Form", lambda: self.j.atur_form(sid), "utama"))
        l.addStretch(1)
        self.wadah.setWidget(w)
        self.keterangan.setText(f"Pratinjau  ·  {self.slip['w']:g} × {self.slip['h']:g} mm")
        self.pratinjau.tampil(self.slip, self.form.teks, self.b.baca_gambar(self.slip["gambar"]))
        self.form.mulai()

    def buka_isian(self, iid):
        i = self.b.isian(iid)
        self.buka(i["slip"], model.isi_awal(self.b.slip(i["slip"]), i["isi"]), iid)

    def _pilih_isian(self, _):
        iid = self.pilih_isian.currentData()
        self.buka_isian(iid) if iid else self.kosongkan()

    def _fokus(self, fid):
        self.pratinjau.fokus = fid
        self.pratinjau.update()

    def _mode(self, _):
        if self.mode.currentData() == "seluruh" and not self.slip["gambar"]:
            self.mode.setCurrentIndex(0)
            tema.gagal(self, "Slip ini tidak punya foto, jadi hanya bisa dicetak isiannya saja.")
        self.slip["cetak"] = self.mode.currentData()
        self.b.simpan()

    def kosongkan(self):
        if self.slip:
            self.buka(self.slip["id"])

    def simpan(self):
        nama, ok = QInputDialog.getText(self, "Simpan Isian", "Nama isian (misalnya: Biaya A)",
                                        text=self.isian["nama"] if self.isian else "")
        nama = nama.strip()
        if not ok or not nama:
            return
        sama = next((i for i in self.b.db["isian"]
                     if i["slip"] == self.slip["id"] and i["nama"].casefold() == nama.casefold()), None)
        if sama and sama is not self.isian and tema.tanya(
                self, f"Isian “{sama['nama']}” sudah ada. Ganti dengan yang ini?", "Ganti", "Batal") == 1:
            return
        if not sama:
            sama = dict(id=model.id_baru(), slip=self.slip["id"])
            self.b.db["isian"].append(sama)
        sama.update(nama=nama, isi=dict(self.form.isi))
        self.b.simpan()
        self.buka(self.slip["id"], self.form.isi, sama["id"])
        self.j.kabar(f"Isian “{nama}” tersimpan di Slip Rutin")

    def uji(self):
        if alur_cetak.kirim(self, self.b, self.slip, {}, uji=True, judul="Cetak uji"):
            self.j.kabar("Lembar uji dikirim. Cocokkan dengan slip asli, lalu atur geseran di Pengaturan")

    def cetak(self):
        teks = alur_cetak.periksa(self, self.slip, self.form.isi)
        if teks and alur_cetak.kirim(self, self.b, self.slip, teks):
            alur_cetak.catat(self.b, self.slip, self.form.isi, self.isian["nama"] if self.isian else "")
            self.j.kabar("Slip dikirim ke printer dan dicatat di Riwayat")
