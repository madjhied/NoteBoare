"""Layar kata sandi: pertama kali, masuk, lupa, dan ganti sandi."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from ..brankas import FileRusak, SandiSalah
from . import tema


def kolom_sandi(contoh):
    e = QLineEdit()
    e.setEchoMode(QLineEdit.Password)
    e.setPlaceholderText(contoh)
    return e


def cek_baru(a, b):
    if len(a) < 6:
        return "Kata sandi minimal 6 huruf atau angka."
    return "" if a == b else "Kedua kata sandi tidak sama."


def tampil_kode(induk, kode):
    d = QDialog(induk)
    d.setWindowTitle("Kode Pemulihan")
    d.setWindowFlag(Qt.WindowCloseButtonHint, False)
    d.setMinimumWidth(560)
    l = QVBoxLayout(d)
    l.setContentsMargins(24, 22, 24, 22)
    l.setSpacing(14)
    l.addWidget(tema.label("Catat kode pemulihan ini", "judul"))
    l.addWidget(tema.label("Kode ini hanya ditampilkan sekali. Kalau lupa kata sandi, inilah satu-satunya cara membuka data. "
                           "Simpan di luar laptop. Kode lama, bila ada, tidak berlaku lagi.", "", True))
    k = tema.label(kode, "kode")
    k.setAlignment(Qt.AlignCenter)
    k.setTextInteractionFlags(Qt.TextSelectableByMouse)
    l.addWidget(k)
    sudah = QCheckBox("Saya sudah mencatat kodenya")
    lanjut = tema.tombol("Lanjut", d.accept, "utama")
    lanjut.setEnabled(False)
    sudah.toggled.connect(lanjut.setEnabled)
    l.addWidget(sudah)
    l.addLayout(tema.baris(tema.tombol("Salin", lambda: QApplication.clipboard().setText(kode)), None, lanjut))
    d.reject = lambda: None                 # Esc tidak boleh melewatkan kode
    d.exec()


class DialogSandi(QDialog):
    """Ganti sandi (dengan sandi lama), atau sandi baru setelah pemulihan."""

    def __init__(self, induk, b, pulih=False):
        super().__init__(induk)
        self.b = b
        self.setWindowTitle("Kata Sandi Baru")
        self.setMinimumWidth(420)
        l = QVBoxLayout(self)
        l.setContentsMargins(22, 20, 22, 20)
        self.lama = None if pulih else kolom_sandi("Kata sandi sekarang")
        self.baru, self.ulang = kolom_sandi("Kata sandi baru"), kolom_sandi("Ulangi kata sandi baru")
        self.pesan = tema.label("", "salah", True)
        for w in (self.lama, self.baru, self.ulang, self.pesan):
            if w:
                l.addWidget(w)
        ok = tema.tombol("Simpan", self.cek, "utama")
        ok.setDefault(True)
        l.addLayout(tema.baris(None, tema.tombol("Batal", self.reject), ok))

    def cek(self):
        if self.lama and not self.b.cek_sandi(self.lama.text()):
            self.pesan.setText("Kata sandi sekarang salah.")
            return
        self.pesan.setText(cek_baru(self.baru.text(), self.ulang.text()))
        if not self.pesan.text():
            self.accept()


class LayarMasuk(QWidget):
    berhasil = Signal()

    def __init__(self, b):
        super().__init__()
        self.b = b
        self.setObjectName("halaman")
        luar = QHBoxLayout(self)
        k, l = tema.kartu()
        k.setFixedWidth(440)
        l.setContentsMargins(34, 32, 34, 32)
        l.setSpacing(14)
        luar.addStretch(1)
        luar.addWidget(k, 0, Qt.AlignVCenter)
        luar.addStretch(1)
        l.addWidget(tema.label("Cetak Slip", "judul"))
        self.pertama = not b.ada()
        l.addWidget(tema.label("Buat kata sandi untuk melindungi data slip dan nomor rekening Anda." if self.pertama
                               else "Masukkan kata sandi untuk membuka data.", "redup", True))
        self.s1, self.s2 = kolom_sandi("Kata sandi"), kolom_sandi("Ulangi kata sandi")
        self.s2.setVisible(self.pertama)
        self.s1.returnPressed.connect(self.s2.setFocus if self.pertama else self.masuk)
        self.s2.returnPressed.connect(self.masuk)
        self.pesan = tema.label("", "salah", True)
        self.lupa = tema.tombol("Lupa kata sandi", self.pulihkan)
        self.lupa.setVisible(not self.pertama)
        for w in (self.s1, self.s2, self.pesan, tema.tombol("Mulai" if self.pertama else "Buka", self.masuk, "utama"), self.lupa):
            l.addWidget(w)

    def showEvent(self, e):
        super().showEvent(e)
        self.s1.clear()
        self.s1.setFocus()

    def masuk(self):
        sandi = self.s1.text()
        self.pesan.setText("")
        if self.pertama:
            self.pesan.setText(cek_baru(sandi, self.s2.text()))
            if self.pesan.text():
                return
            try:
                kode = self.b.buat(sandi)
            except OSError:
                self.pesan.setText("Folder aplikasi tidak bisa ditulisi. Pindahkan ke folder lain, misalnya Dokumen.")
                return
            tampil_kode(self, kode)
        elif self.b.db is not None:         # sedang terkunci; data masih di memori
            if not self.b.cek_sandi(sandi):
                self._salah()
                return
        else:
            try:
                self.b.buka(sandi)
            except SandiSalah:
                self._salah()
                return
            except FileRusak as e:
                self.pesan.setText(f"{e}. Kembalikan folder data dari salinan Anda.")
                return
        self._selesai()

    def _salah(self):
        self.pesan.setText("Kata sandi salah. Periksa Caps Lock, lalu coba lagi.")
        self.s1.selectAll()
        self.s1.setFocus()

    def _selesai(self):
        self.pertama = False
        self.s1.clear()
        self.s2.clear()
        self.s2.hide()
        self.lupa.show()
        self.berhasil.emit()

    def pulihkan(self):
        from PySide6.QtWidgets import QInputDialog
        kode, ok = QInputDialog.getText(self, "Lupa Kata Sandi", "Kode pemulihan")
        if not ok:
            return
        try:
            if self.b.db is None:
                self.b.buka(kode, pulih=True)
            else:
                from ..brankas import _buka_bungkus, _kode
                _buka_bungkus(self.b.bungkus["pulih"], _kode(kode))
        except (SandiSalah, FileRusak):
            self.pesan.setText("Kode pemulihan tidak cocok.")
            return
        d = DialogSandi(self, self.b, pulih=True)
        if d.exec():
            tampil_kode(self, self.b.ganti_sandi(d.baru.text()))
            self._selesai()
        else:
            self.pesan.setText("Kata sandi belum diganti.")
