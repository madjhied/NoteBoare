"""Kelola Slip: tambah slip dari foto, dan pengatur letak form."""
import copy
import json

import cv2
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QKeySequence, QPainter, QPen, QPixmap, QPolygonF, QShortcut
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QFileDialog, QFormLayout, QGraphicsItem,
                               QGraphicsObject, QGraphicsScene, QGraphicsView, QHBoxLayout, QLineEdit,
                               QListWidget, QListWidgetItem, QVBoxLayout, QWidget)

from .. import deteksi, gambar, model
from . import alur_cetak, tema
from .daftar import Halaman
from .isi import gulir

FOTO = "Foto slip (*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff)"


class Titik(QGraphicsObject):
    geser = Signal()

    def __init__(self, x, y):
        super().__init__()
        self.setPos(x, y)
        self.setFlags(self.GraphicsItemFlag.ItemIsMovable | self.GraphicsItemFlag.ItemSendsGeometryChanges
                      | self.GraphicsItemFlag.ItemIgnoresTransformations)
        self.setCursor(Qt.SizeAllCursor)
        self.setZValue(5)

    def boundingRect(self):
        return QRectF(-16, -16, 32, 32)

    def paint(self, p, *_):
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("white"), 3))
        p.setBrush(QColor("#0E7C74"))
        p.drawEllipse(QRectF(-12, -12, 24, 24))

    def itemChange(self, ubah, nilai):
        if ubah == self.GraphicsItemChange.ItemPositionChange and self.scene():
            r = self.scene().sceneRect()
            nilai = QPointF(min(max(nilai.x(), r.left()), r.right()), min(max(nilai.y(), r.top()), r.bottom()))
        if ubah == self.GraphicsItemChange.ItemPositionHasChanged:
            self.geser.emit()
        return super().itemChange(ubah, nilai)


class Pandangan(QGraphicsView):
    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)


class DialogSudut(QDialog):
    """Pengguna memastikan keempat sudut kertas sebelum foto diluruskan."""

    def __init__(self, induk, img):
        super().__init__(induk)
        self.img = img
        self.setWindowTitle("Luruskan Foto")
        self.resize(900, 680)
        l = QVBoxLayout(self)
        l.addWidget(tema.label("Geser empat titik ke sudut kertas slip", "subjudul"))
        l.addWidget(tema.label("Ketepatan sudut menentukan ketepatan posisi cetak. Putar foto bila slip tidak tegak.", "redup", True))
        self.v = Pandangan()
        l.addWidget(self.v, 1)
        l.addLayout(tema.baris(tema.tombol("⟳  Putar 90°", self.putar), None, tema.tombol("Batal", self.reject),
                               tema.tombol("Luruskan", self.accept, "utama")))
        self.pasang()

    def pasang(self):
        t, l = self.img.shape[:2]
        rgb = cv2.cvtColor(self.img, cv2.COLOR_BGR2RGB)
        s = QGraphicsScene(self)
        s.addPixmap(QPixmap.fromImage(QImage(rgb.tobytes(), l, t, 3 * l, QImage.Format_RGB888)))
        s.setSceneRect(-l * .03, -t * .03, l * 1.06, t * 1.06)
        pena = QPen(QColor("#12968C"), 3)
        pena.setCosmetic(True)
        self.garis = s.addPolygon(QPolygonF(), pena)
        self.titik = [Titik(float(x), float(y)) for x, y in deteksi.sudut(self.img)]
        for k in self.titik:
            s.addItem(k)
            k.geser.connect(self._garis)
        self.v.setScene(s)
        self.v.fitInView(s.sceneRect(), Qt.KeepAspectRatio)
        self._garis()

    def _garis(self):
        self.garis.setPolygon(QPolygonF([k.pos() for k in self.titik]))

    def putar(self):
        self.img = cv2.rotate(self.img, cv2.ROTATE_90_CLOCKWISE)
        self.pasang()

    def sudut(self):
        return [[k.x(), k.y()] for k in self.titik]


class DialogSlip(QDialog):
    """Tambah slip baru, atau ubah nama, ukuran, dan fotonya."""

    def __init__(self, induk, b, slip=None):
        super().__init__(induk)
        self.b, self.slip, self.lurus = b, slip, None
        self.img = None
        self.setWindowTitle("Ubah Data Slip" if slip else "Tambah Slip")
        self.setMinimumWidth(560)
        l = QVBoxLayout(self)
        l.setContentsMargins(24, 22, 24, 22)
        l.setSpacing(14)
        l.addWidget(tema.label(self.windowTitle(), "judul"))
        f = QFormLayout()
        f.setSpacing(10)
        self.nama = QLineEdit(slip["nama"] if slip else "")
        self.nama.setPlaceholderText("Misalnya: Slip Setoran Bank")
        self.w = tema.mm(slip["w"] if slip else 200, 30, 420, 1)
        self.h = tema.mm(slip["h"] if slip else 90, 30, 420, 1)
        f.addRow("Nama slip", self.nama)
        f.addRow("Panjang (mendatar)", self.w)
        f.addRow("Lebar (tegak)", self.h)
        l.addLayout(f)
        l.addWidget(tema.label("Ukur kertas aslinya dengan penggaris. 1 cm = 10 mm.", "redup"))
        self.ket = tema.label("Foto lama dipakai" if slip and slip["gambar"] else "Belum ada foto (boleh dilewati)", "redup", True)
        l.addLayout(tema.baris(tema.tombol("📷  Pilih Foto…", self.pilih), self.ket))
        self.deteksi = QCheckBox("Cari form isian otomatis dari foto")
        self.deteksi.setChecked(not slip)
        self.deteksi.setEnabled(False)
        l.addWidget(self.deteksi)
        l.addLayout(tema.baris(None, tema.tombol("Batal", self.reject), tema.tombol("Simpan Slip", self.simpan, "utama")))

    def pilih(self):
        path, _ = QFileDialog.getOpenFileName(self, "Pilih foto slip", "", FOTO)
        if path:
            self.pakai(path)

    def pakai(self, path):
        try:
            img = deteksi.buka(path)
        except ValueError as e:
            tema.gagal(self, str(e))
            return
        d = DialogSudut(self, img)
        if d.exec():
            self.img, self.titik = d.img, d.sudut()
            self.ket.setText("✓ Foto siap diluruskan")
            self.deteksi.setEnabled(True)

    def simpan(self):
        nama = self.nama.text().strip()
        if not nama:
            tema.gagal(self, "Isi dulu nama slipnya.")
            return
        if any(s["nama"].casefold() == nama.casefold() and s is not self.slip for s in self.b.db["slip"]):
            tema.gagal(self, f"Nama “{nama}” sudah dipakai slip lain.")
            return
        w, h = self.w.value(), self.h.value()
        forms, foto = [], None
        if self.img is not None:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                lurus = deteksi.luruskan(self.img, self.titik, w, h)
                foto = self.b.simpan_gambar(deteksi.ke_jpg(lurus))
                if self.deteksi.isChecked():
                    forms = deteksi.cari_form(lurus, w, h)
            except cv2.error:
                foto, forms = None, []
            finally:
                QApplication.restoreOverrideCursor()
            if not foto:
                tema.gagal(self, "Foto tidak bisa diluruskan. Periksa lagi posisi keempat titik sudutnya.")
                return
        baru = self.slip is None
        if baru:
            self.slip = model.slip_baru(nama, w, h)
            self.b.db["slip"].append(self.slip)
        self.slip.update(nama=nama, w=w, h=h)
        if foto:
            self.slip["gambar"] = foto
        self.slip["forms"] += forms
        self.b.simpan()
        self.b.bersihkan_gambar()
        self.ditemukan = len(forms) if self.img is not None and self.deteksi.isChecked() else None
        self.accept()


class ItemForm(QGraphicsItem):
    PEGANG = 2.4

    def __init__(self, ed, f):
        super().__init__()
        self.ed, self.f, self.tarik = ed, f, None
        self.setFlags(self.GraphicsItemFlag.ItemIsMovable | self.GraphicsItemFlag.ItemIsSelectable
                      | self.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setAcceptHoverEvents(True)
        self.setPos(f["x"], f["y"])

    def boundingRect(self):
        d = self.PEGANG
        return QRectF(-d, -d, self.f["w"] + 2 * d, self.f["h"] + 2 * d)

    def shape(self):
        from PySide6.QtGui import QPainterPath
        p = QPainterPath()
        p.addRect(QRectF(0, 0, self.f["w"], self.f["h"]))
        if self.isSelected():
            p.addRect(self._pegang())
        return p

    def _pegang(self):
        d = self.PEGANG
        return QRectF(self.f["w"] - d / 2, self.f["h"] - d / 2, d, d)

    def paint(self, p, *_):
        f, pilih = self.f, self.isSelected()
        warna = QColor({"teks": "#0E7C74", "nilai": "#1D5FA8", "jumlah": "#A65E00", "terbilang": "#7A3E9D", "pilihan": "#A8325A"}[f["jenis"]])
        pena = QPen(warna, 2.5 if pilih else 1.3)
        pena.setCosmetic(True)
        isi = QColor(warna)
        isi.setAlpha(70 if pilih else 35)
        p.setPen(pena)
        p.setBrush(isi)
        nol = dict(f, x=0, y=0)
        if f["jenis"] == "pilihan" and pilih:
            tipis = QPen(warna, 1, Qt.DashLine)
            tipis.setCosmetic(True)
            p.setPen(tipis)
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(0, 0, f["w"], f["h"]))
            p.setPen(pena)
            p.setBrush(isi)
        for r in gambar.kotak_form(nol):
            p.drawRect(r)
        contoh = {"nilai": "1.500.000", "jumlah": "1.500.000", "terbilang": "satu juta lima ratus ribu rupiah"}.get(
            f["jenis"], f["nama"])
        if f["jenis"] == "pilihan":
            contoh = ",".join(o["id"] for o in f["opsi"])
        elif f["mode"] == "kotak":
            contoh = "1234567890" * 20
            contoh = contoh[:f["n_kotak"] * f["baris"]]
        gambar.gambar_teks(p, nol, contoh.upper() if f["kapital"] and f["jenis"] != "pilihan" else contoh, warna.darker(130))
        if pilih:
            p.setBrush(QColor("white"))
            p.drawRect(self._pegang())

    def itemChange(self, ubah, nilai):
        if ubah == self.GraphicsItemChange.ItemPositionChange and self.ed.siap:
            s = self.ed.slip
            nilai = QPointF(round(min(max(nilai.x(), 0), max(0, s["w"] - self.f["w"])), 1),
                            round(min(max(nilai.y(), 0), max(0, s["h"] - self.f["h"])), 1))
        elif ubah == self.GraphicsItemChange.ItemPositionHasChanged:
            self.f["x"], self.f["y"] = round(self.x(), 2), round(self.y(), 2)
            self.ed.bergerak()
        elif ubah == self.GraphicsItemChange.ItemSelectedHasChanged:
            self.prepareGeometryChange()
        return super().itemChange(ubah, nilai)

    def hoverMoveEvent(self, e):
        self.setCursor(Qt.SizeFDiagCursor if self.isSelected() and self._pegang().contains(e.pos()) else Qt.SizeAllCursor)

    def _opsi_di(self, pos):
        f = self.f
        return next((o for o in f["opsi"] if QRectF(o["dx"], o["dy"], f["kotak_w"], f["kotak_h"]).contains(pos)),
                    None) if f["jenis"] == "pilihan" else None

    def letak_opsi(self, o, x, y):
        """Pindahkan satu opsi ke posisi slip (x, y)."""
        f, s = self.f, self.ed.slip
        self.prepareGeometryChange()
        o["dx"] = round(min(max(x, 0), s["w"] - f["kotak_w"]) - f["x"], 2)
        o["dy"] = round(min(max(y, 0), s["h"] - f["kotak_h"]) - f["y"], 2)
        model.samakan_ukuran(f)
        self.setPos(f["x"], f["y"])
        self.update()

    def mousePressEvent(self, e):
        opsi = self._opsi_di(e.pos()) if self.isSelected() else None
        if self.isSelected() and self._pegang().contains(e.pos()):
            self.tarik = True
            e.accept()
        elif opsi:                           # geser satu kotak pilihan saja
            self.tarik = opsi
            self.pegang_di = e.pos() - QPointF(opsi["dx"], opsi["dy"])
            e.accept()
        else:
            super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if not self.tarik:
            super().mouseMoveEvent(e)
            return
        if isinstance(self.tarik, dict):
            p = e.scenePos() - self.pegang_di
            self.letak_opsi(self.tarik, p.x(), p.y())
            self.ed.bergerak()
            return
        self.prepareGeometryChange()
        f, w, h = self.f, max(2.0, e.pos().x()), max(2.0, e.pos().y())
        if f["jenis"] == "pilihan":
            f["kotak_w"] = round(max(1.5, w - max(o["dx"] for o in f["opsi"])), 1)
            f["kotak_h"] = round(max(1.5, h - max(o["dy"] for o in f["opsi"])), 1)
            model.samakan_ukuran(f)
        elif f["mode"] == "kotak":
            n, b, j = f["n_kotak"], f["baris"], f["kotak_jarak"]
            f["kotak_w"] = round(max(1.0, (w - (n - 1) * j) / n), 2)
            f["kotak_h"] = round(max(1.0, (h - (b - 1) * j) / b), 2)
            model.samakan_ukuran(f)
        else:
            f["w"], f["h"] = round(w, 1), round(h, 1)
        self.update()
        self.ed.bergerak()

    def mouseReleaseEvent(self, e):
        self.tarik = None
        super().mouseReleaseEvent(e)
        self.ed.rekam()
        if self.f["jenis"] == "pilihan":
            QTimer.singleShot(0, self.ed.isi_panel)


class KanvasForm(QGraphicsView):
    digambar = Signal(QRectF)

    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.gambar = False
        self.awal = None

    def mode_gambar(self, ya):
        self.gambar = ya
        self.setCursor(Qt.CrossCursor if ya else Qt.ArrowCursor)
        self.viewport().setCursor(Qt.CrossCursor if ya else Qt.ArrowCursor)

    def mousePressEvent(self, e):
        if self.gambar and e.button() == Qt.LeftButton:
            self.awal = self.mapToScene(e.position().toPoint())
            pena = QPen(QColor("#0E7C74"), 2, Qt.DashLine)
            pena.setCosmetic(True)
            self.bayang = self.scene().addRect(QRectF(self.awal, self.awal), pena)
        else:
            super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self.awal is not None:
            self.bayang.setRect(QRectF(self.awal, self.mapToScene(e.position().toPoint())).normalized())
        else:
            super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self.awal is not None:
            r = self.bayang.rect()
            self.scene().removeItem(self.bayang)
            self.awal = None
            self.digambar.emit(r)
        else:
            super().mouseReleaseEvent(e)

    def wheelEvent(self, e):
        if e.modifiers() & Qt.ControlModifier:
            self.perbesar(1.15 if e.angleDelta().y() > 0 else 1 / 1.15)
        else:
            super().wheelEvent(e)

    def perbesar(self, k):
        if .8 < self.transform().m11() * k < 60:
            self.scale(k, k)


class PengaturForm(QDialog):
    def __init__(self, induk, b, slip):
        super().__init__(induk)
        self.b, self.asli = b, slip
        self.slip = copy.deepcopy(slip)      # perubahan baru masuk saat Simpan ditekan
        self.siap = self._isi_panel = False
        self.setWindowTitle(f"Atur Form – {slip['nama']}")
        self.setWindowFlag(Qt.WindowMaximizeButtonHint)
        self.resize(1280, 780)
        l = QVBoxLayout(self)
        l.setContentsMargins(18, 16, 18, 16)
        l.setSpacing(10)
        self.t_gambar = tema.tombol("+ Tambah Form", lambda: self.kanvas.mode_gambar(self.t_gambar.isChecked()), "utama",
                                    "Lalu gambar kotaknya di atas slip")
        self.t_gambar.setCheckable(True)
        l.addLayout(tema.baris(
            self.t_gambar, tema.tombol("Gandakan", self.gandakan, tip="Ctrl+D"),
            tema.tombol("Hapus", self.hapus, "bahaya", "Delete"), tema.tombol("↶  Urungkan", self.urungkan, tip="Ctrl+Z"),
            tema.tombol("Rata Kiri", lambda: self.ratakan("x"), tip="Pilih beberapa form dulu"),
            tema.tombol("Rata Atas", lambda: self.ratakan("y"), tip="Pilih beberapa form dulu"),
            tema.tombol("Samakan Ukuran", lambda: self.ratakan("ukuran"), tip="Mengikuti form pertama yang dipilih"),
            None, tema.tombol("−", lambda: self.kanvas.perbesar(1 / 1.25), tip="Perkecil"),
            tema.tombol("+", lambda: self.kanvas.perbesar(1.25), tip="Perbesar (Ctrl + roda mouse)")))
        t = QHBoxLayout()
        t.setSpacing(12)
        self.scene = QGraphicsScene(self)
        self.scene.setSceneRect(-6, -6, slip["w"] + 12, slip["h"] + 12)
        self.kanvas = KanvasForm(self.scene)
        self.kanvas.digambar.connect(self.form_digambar)
        kiri = QVBoxLayout()
        kiri.addWidget(self.kanvas, 1)
        kiri.addWidget(tema.label("Seret untuk menggeser, tarik kotak putih di sudut untuk mengubah ukuran. "
                                  "Tombol panah menggeser 0,1 mm, Shift + panah 1 mm.", "redup", True))
        t.addLayout(kiri, 1)
        sisi = QVBoxLayout()
        sisi.addWidget(tema.label("Urutan pengisian", "subjudul"))
        sisi.addWidget(tema.label("Seret untuk mengubah urutan. Tombol Enter saat mengisi mengikuti urutan ini.", "redup", True))
        self.daftar = QListWidget()
        self.daftar.setFixedHeight(190)
        self.daftar.setDragDropMode(QListWidget.InternalMove)
        self.daftar.setDefaultDropAction(Qt.MoveAction)
        self.daftar.model().rowsMoved.connect(lambda *_: QTimer.singleShot(0, self.urut_diseret))
        self.daftar.itemClicked.connect(lambda i: self.pilih([i.data(Qt.UserRole)]))
        sisi.addWidget(self.daftar)
        sisi.addLayout(tema.baris(tema.tombol("▲", lambda: self.urut(-1), tip="Naikkan"),
                                  tema.tombol("▼", lambda: self.urut(1), tip="Turunkan"),
                                  tema.tombol("Sesuai Posisi", self.urut_posisi)))
        self.panel = gulir(QWidget())
        self.panel.setFixedWidth(400)
        self.daftar.setFixedWidth(400)
        sisi.addWidget(self.panel, 1)
        t.addLayout(sisi)
        l.addLayout(t, 1)
        l.addLayout(tema.baris(tema.tombol("Cetak Uji", self.uji), None, tema.tombol("Batal", self.reject),
                               tema.tombol("Simpan Form", self.simpan, "utama")))
        for tombol, aksi in ((QKeySequence.Delete, self.hapus), (QKeySequence.Undo, self.urungkan),
                             (QKeySequence("Ctrl+D"), self.gandakan)):
            QShortcut(tombol, self.kanvas, aksi, context=Qt.WidgetShortcut)
        for k, dx, dy in ((Qt.Key_Left, -1, 0), (Qt.Key_Right, 1, 0), (Qt.Key_Up, 0, -1), (Qt.Key_Down, 0, 1)):
            for shift, j in ((Qt.NoModifier, .1), (Qt.ShiftModifier, 1)):
                QShortcut(QKeySequence(shift.value | k.value), self.kanvas,
                          lambda a=dx * j, c=dy * j: self.dorong(a, c), context=Qt.WidgetShortcut)
        self.scene.selectionChanged.connect(self.pilihan_berubah)
        self.jejak = [json.dumps(self.slip["forms"])]
        self.susun()
        QTimer.singleShot(0, lambda: self.kanvas.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio))

    # --- kanvas
    def susun(self, pilih=()):
        self.siap = False
        self.scene.blockSignals(True)
        self.scene.clear()
        s = self.slip
        kertas = self.scene.addRect(0, 0, s["w"], s["h"], QPen(Qt.NoPen), QColor("white"))
        kertas.setZValue(-2)
        data = self.b.baca_gambar(s["gambar"])
        if data:
            pm = QPixmap()
            pm.loadFromData(data)
            i = self.scene.addPixmap(pm)
            i.setTransformationMode(Qt.SmoothTransformation)
            i.setTransform(i.transform().scale(s["w"] / pm.width(), s["h"] / pm.height()))
            i.setZValue(-1)
        self.item = {}
        for f in s["forms"]:
            self.item[f["id"]] = it = ItemForm(self, f)
            self.scene.addItem(it)
            it.setSelected(f["id"] in pilih)
        self.scene.blockSignals(False)
        self.siap = True
        self.pilihan_berubah()

    def terpilih(self):
        return [f for f in self.slip["forms"] if self.item[f["id"]].isSelected()]

    def pilih(self, ids):
        self.scene.blockSignals(True)
        for i, it in self.item.items():
            it.setSelected(i in ids)
        self.scene.blockSignals(False)
        self.pilihan_berubah()

    def pilihan_berubah(self):
        if not self.siap:
            return
        self.isi_daftar()
        # Ditunda: panel tidak boleh dibongkar saat widget-nya masih memproses kejadian
        QTimer.singleShot(0, self.isi_panel)

    def bergerak(self):
        if self.siap and self._isi_panel:
            pilih = self.terpilih()
            if len(pilih) == 1:
                for k, w in self.angka.items():
                    w.blockSignals(True)
                    w.setValue(pilih[0][k])
                    w.blockSignals(False)

    def rekam(self):
        kini = json.dumps(self.slip["forms"])
        if kini != self.jejak[-1]:
            self.jejak = self.jejak[-60:] + [kini]

    def urungkan(self):
        if len(self.jejak) > 1:
            self.jejak.pop()
            self.slip["forms"] = json.loads(self.jejak[-1])
            self.susun()

    def form_digambar(self, r):
        self.t_gambar.setChecked(False)
        self.kanvas.mode_gambar(False)
        if r.width() < 2 or r.height() < 2:   # hanya diklik: beri ukuran wajar
            r = QRectF(r.x(), r.y(), 50, 6)
        nama, n = "Isian", len(self.slip["forms"]) + 1
        while any(f["nama"] == f"{nama} {n}" for f in self.slip["forms"]):
            n += 1
        w, h = min(r.width(), self.slip["w"]), min(r.height(), self.slip["h"])
        f = model.form_baru(f"{nama} {n}", round(min(max(r.x(), 0), self.slip["w"] - w), 1),
                            round(min(max(r.y(), 0), self.slip["h"] - h), 1), round(w, 1), round(h, 1))
        self.slip["forms"].append(f)
        self.rekam()
        self.susun([f["id"]])

    def gandakan(self):
        baru = []
        for f in self.terpilih():
            g = copy.deepcopy(f)
            g.update(id=model.id_baru(), nama=f["nama"] + " (2)",
                     y=round(max(0, min(f["y"] + f["h"] + 1, self.slip["h"] - f["h"])), 2))
            baru.append(g)
        self.slip["forms"] += baru
        self.rekam()
        self.susun([g["id"] for g in baru])

    def hapus(self):
        buang = {f["id"] for f in self.terpilih()}
        if buang:
            self.slip["forms"] = [f for f in self.slip["forms"] if f["id"] not in buang]
            for f in self.slip["forms"]:
                f["sumber"] = [s for s in f["sumber"] if s not in buang]
            self.rekam()
            self.susun()

    def ratakan(self, apa):
        p = self.terpilih()
        if len(p) < 2:
            tema.info(self, "Pilih dua form atau lebih: tahan Ctrl sambil klik, atau seret kotak pilihan di area kosong.")
            return
        for f in p:
            if apa == "ukuran":
                if f["mode"] == p[0]["mode"] and (f["jenis"] == "pilihan") == (p[0]["jenis"] == "pilihan"):
                    f.update({k: p[0][k] for k in ("w", "h", "kotak_w", "kotak_h", "kotak_jarak")})
                    model.samakan_ukuran(f)
            else:
                f[apa] = min(g[apa] for g in p)
        self.rekam()
        self.susun([f["id"] for f in p])

    def dorong(self, dx, dy):
        for f in self.terpilih():
            self.item[f["id"]].moveBy(dx, dy)
        self.rekam()

    # --- urutan
    def isi_daftar(self):
        pilih = {f["id"] for f in self.terpilih()}
        self.daftar.clear()
        for f in self.slip["forms"]:
            i = QListWidgetItem(f"{self.daftar.count() + 1}.  {f['nama']}  ·  {model.JENIS[f['jenis']]}")
            i.setData(Qt.UserRole, f["id"])
            self.daftar.addItem(i)
            if f["id"] in pilih:
                self.daftar.setCurrentItem(i)

    def urut(self, arah):
        p, fs = self.terpilih(), self.slip["forms"]
        if len(p) == 1:
            i = next(n for n, f in enumerate(fs) if f["id"] == p[0]["id"])
            if 0 <= i + arah < len(fs):
                fs[i], fs[i + arah] = fs[i + arah], fs[i]
                self.rekam()
                self.isi_daftar()

    def urut_diseret(self):
        urutan = [self.daftar.item(i).data(Qt.UserRole) for i in range(self.daftar.count())]
        if sorted(urutan) == sorted(f["id"] for f in self.slip["forms"]):
            self.slip["forms"].sort(key=lambda f: urutan.index(f["id"]))
            self.rekam()
        self.isi_daftar()

    def urut_posisi(self):
        self.slip["forms"].sort(key=lambda f: (round((f["y"] + f["h"]) / 4), f["x"]))
        self.rekam()
        self.isi_daftar()

    # --- panel sifat form
    def isi_panel(self):
        self._isi_panel = False
        self.angka = {}
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 6, 10, 6)
        p = self.terpilih()
        if len(p) != 1:
            l.addWidget(tema.label(f"{len(p)} form dipilih" if p else "Pilih satu form untuk mengatur jenis dan ukurannya, "
                                   "atau tekan Tambah Form.", "redup", True))
            l.addStretch(1)
            self.panel.setWidget(w)
            return
        f = p[0]
        d = QFormLayout()
        d.setSpacing(8)
        l.addLayout(d)

        def ubah(k, v, ulang=False):
            f[k] = v
            it = self.item[f["id"]]
            it.prepareGeometryChange()
            model.samakan_ukuran(f)
            if k in "xy":
                it.setPos(f["x"], f["y"])
            it.update()
            self.rekam()
            if ulang:
                self.isi_daftar()
                QTimer.singleShot(0, self.isi_panel)

        def angka_mm(judul, k, a, b, langkah=.5, satuan=" mm"):
            s = tema.mm(f[k], a, b, langkah, satuan)
            s.valueChanged.connect(lambda v: ubah(k, round(v, 2)))
            d.addRow(judul, s)
            return s

        def bulat(judul, k, a, b):
            s = tema.Bulat()
            s.setRange(a, b)
            s.setValue(f[k])
            s.setKeyboardTracking(False)
            s.valueChanged.connect(lambda v: ubah(k, v))
            d.addRow(judul, s)

        def pilihan(judul, k, isi, ulang=False):
            c = tema.Pilihan()
            for n, t in isi:
                c.addItem(t, n)
            c.setCurrentIndex(max(0, c.findData(f[k])))
            c.activated.connect(lambda _: ubah(k, c.currentData(), ulang))
            d.addRow(judul, c)

        nama = QLineEdit(f["nama"])

        def ganti_nama():
            if nama.text().strip() and nama.text().strip() != f["nama"]:
                ubah("nama", nama.text().strip())
                self.isi_daftar()
        nama.editingFinished.connect(ganti_nama)
        d.addRow("Nama form", nama)
        jenis = tema.Pilihan()
        for k, t in model.JENIS.items():
            jenis.addItem(t, k)
        jenis.setCurrentIndex(jenis.findData(f["jenis"]))

        def ganti_jenis(_):
            j = jenis.currentData()
            if j != f["jenis"]:
                f["sumber"], f["tetap"] = [], j in ("teks", "pilihan")
                if j == "pilihan":
                    f.update(mode="spasi", kotak_w=4.0, kotak_h=4.0)
                    f["opsi"] = f["opsi"] or [model.opsi_baru("Pilihan A", 0, 0), model.opsi_baru("Pilihan B", 0, 7)]
                f["rata"] = "kanan" if j in ("nilai", "jumlah") else "kiri"
                if j in ("teks", "terbilang", "pilihan"):
                    for g in self.slip["forms"]:
                        g["sumber"] = [s for s in g["sumber"] if s != f["id"]]
                ubah("jenis", j, True)
        jenis.activated.connect(ganti_jenis)
        d.addRow("Jenis", jenis)

        if f["jenis"] in model.DIISI:
            tetap = QCheckBox("Tetap (terisi lagi saat isian dibuka)")
            tetap.setChecked(f["tetap"])
            tetap.toggled.connect(lambda v: ubah("tetap", v))
            d.addRow(tetap)
        else:
            calon = model.calon_sumber(self.slip, f)
            if not calon:
                d.addRow(tema.label("Belum ada form Nilai yang bisa dipakai. Buat dulu form berjenis Nilai.", "salah", True))
            elif f["jenis"] == "terbilang":
                c = tema.Pilihan()
                c.addItem("(pilih form)", None)
                for g in calon:
                    c.addItem(g["nama"], g["id"])
                c.setCurrentIndex(max(0, c.findData(f["sumber"][0] if f["sumber"] else None)))
                c.activated.connect(lambda _: ubah("sumber", [c.currentData()] if c.currentData() else []))
                d.addRow("Terbilang dari", c)
            else:
                d.addRow(tema.label("Jumlahkan form ini:", "redup"))
                for g in calon:
                    c = QCheckBox(g["nama"])
                    c.setChecked(g["id"] in f["sumber"])
                    c.toggled.connect(lambda v, i=g["id"]: ubah(
                        "sumber", [s for s in f["sumber"] if s != i] + ([i] if v else [])))
                    d.addRow(c)

        if f["jenis"] == "pilihan":
            self.panel_pilihan(f, d, ubah, pilihan, angka_mm)
            l.addStretch(1)
            self.panel.setWidget(w)
            self._isi_panel = True
            return
        pilihan("Cara isi", "mode", (("spasi", "Spasi (teks biasa)"), ("kotak", "Kotak (1 huruf per kotak)")), True)
        self.angka["x"] = angka_mm("Dari kiri", "x", 0, self.slip["w"])
        self.angka["y"] = angka_mm("Dari atas", "y", 0, self.slip["h"])
        if f["mode"] == "kotak":
            bulat("Jumlah kotak", "n_kotak", 1, 60)
            self.angka["kotak_w"] = angka_mm("Lebar per kotak", "kotak_w", 1, 60, .1)
            self.angka["kotak_h"] = angka_mm("Tinggi per kotak", "kotak_h", 1, 60, .1)
            angka_mm("Jarak antarkotak", "kotak_jarak", 0, 30, .1)
        else:
            self.angka["w"] = angka_mm("Panjang", "w", 2, 420)
            self.angka["h"] = angka_mm("Tinggi", "h", 2, 420)
            angka_mm("Jarak antarhuruf", "spasi", 0, 30, .1)
        bulat("Jumlah baris", "baris", 1, 10)
        ukuran = tema.Pilihan()
        for pt, t in ((12.0, "12 pt (10 huruf/inci)"), (10.0, "10 pt (12 huruf/inci)"), (8.0, "8 pt (15 huruf/inci)")):
            ukuran.addItem(t, pt)
        ukuran.addItem("Ukuran lain", None)
        i = ukuran.findData(f["huruf_pt"])
        ukuran.setCurrentIndex(i if i >= 0 else 3)
        ukuran.activated.connect(lambda _: ukuran.currentData() and ubah("huruf_pt", ukuran.currentData(), True))
        d.addRow("Huruf", ukuran)
        angka_mm("Ukuran huruf", "huruf_pt", 5, 40, .5, " pt")
        pilihan("Rata", "rata", (("kiri", "Kiri"), ("tengah", "Tengah"), ("kanan", "Kanan")))
        kap = QCheckBox("HURUF KAPITAL")
        kap.setChecked(f["kapital"])
        kap.toggled.connect(lambda v: ubah("kapital", v))
        d.addRow(kap)
        l.addStretch(1)
        self.panel.setWidget(w)
        self._isi_panel = True

    def panel_pilihan(self, f, d, ubah, pilihan, angka_mm):
        pilihan("Tanda", "tanda", (("centang", "Centang  ✓"), ("silang", "Silang  ✗")))
        ganda = QCheckBox("Boleh pilih lebih dari satu")
        ganda.setChecked(f["ganda"])
        ganda.toggled.connect(lambda v: ubah("ganda", v))
        d.addRow(ganda)
        self.angka["kotak_w"] = angka_mm("Lebar kotak", "kotak_w", 1.5, 30, .1)
        self.angka["kotak_h"] = angka_mm("Tinggi kotak", "kotak_h", 1.5, 30, .1)
        d.addRow(tema.label("Daftar pilihan. Seret kotaknya satu per satu di slip, atau seret area di antaranya "
                            "untuk menggeser semua.", "redup", True))
        it = self.item[f["id"]]

        def isi_ulang():
            self.rekam()
            QTimer.singleShot(0, self.isi_panel)

        def tukar(i, k):
            f["opsi"][i], f["opsi"][k] = f["opsi"][k], f["opsi"][i]
            isi_ulang()

        def buang(o):
            f["opsi"].remove(o)
            it.letak_opsi(f["opsi"][0], f["x"] + f["opsi"][0]["dx"], f["y"] + f["opsi"][0]["dy"])
            isi_ulang()

        def tambah():
            z = f["opsi"][-1]
            o = model.opsi_baru(f"Pilihan {chr(65 + len(f['opsi']) % 26)}", z["dx"], z["dy"])
            f["opsi"].append(o)
            it.letak_opsi(o, f["x"] + z["dx"], f["y"] + z["dy"] + f["kotak_h"] + 3)
            isi_ulang()

        for i, o in enumerate(f["opsi"]):
            n = QLineEdit(o["nama"])

            def ganti(n=n, o=o):
                if n.text().strip() and n.text().strip() != o["nama"]:
                    o["nama"] = n.text().strip()
                    self.rekam()
            n.editingFinished.connect(ganti)
            naik = tema.tombol("▲", lambda i=i: tukar(i, i - 1), tip="Naikkan urutan")
            naik.setEnabled(i > 0)
            hapus = tema.tombol("✕", lambda o=o: buang(o), "bahaya", "Hapus pilihan ini")
            hapus.setEnabled(len(f["opsi"]) > 1)
            for t in (naik, hapus):
                t.setFixedWidth(46)
            b = tema.baris(naik, hapus, regang=False)
            b.insertWidget(0, n, 1)
            d.addRow(b)
            x = tema.mm(f["x"] + o["dx"], 0, self.slip["w"])
            y = tema.mm(f["y"] + o["dy"], 0, self.slip["h"])
            for s in (x, y):
                s.valueChanged.connect(lambda _, o=o, x=x, y=y: (it.letak_opsi(o, x.value(), y.value()), self.rekam()))
            x.setPrefix("kiri ")
            y.setPrefix("atas ")
            b = tema.baris(regang=False)
            b.addWidget(x, 1)
            b.addWidget(y, 1)
            d.addRow(b)
        d.addRow(tema.tombol("+  Tambah Pilihan", tambah))

    # --- akhir
    def berubah(self):
        return self.slip["forms"] != self.asli["forms"]

    def uji(self):
        alur_cetak.kirim(self, self.b, self.slip, {}, uji=True, judul="Cetak uji")

    def simpan(self):
        belum = [f["nama"] for f in self.slip["forms"] if f["jenis"] in ("jumlah", "terbilang") and not f["sumber"]]
        if belum and tema.tanya(self, "Form ini belum punya sumber nilai, jadi hasilnya akan kosong:\n\n"
                                + "\n".join(f"• {n}" for n in belum), "Tetap Simpan", "Kembali") == 1:
            return
        self.asli["forms"] = self.slip["forms"]
        self.b.simpan()
        self.accept()

    def reject(self):
        if self.berubah() and not getattr(self, "paksa", False) and tema.tanya(
                self, "Perubahan letak form belum disimpan. Buang perubahannya?", "Buang", "Kembali") == 1:
            return
        super().reject()


class HalamanKelola(Halaman):
    def __init__(self, jendela):
        super().__init__(jendela, "Kelola Slip", "Tambah slip dari foto, lalu periksa dan atur letak formnya.")
        self.t_hapus = tema.tombol("🗑  Hapus Slip", self.hapus_pilihan, "bahaya", "Pilih satu atau beberapa slip untuk dihapus")
        self.l.addLayout(tema.baris(tema.tombol("+ Tambah Slip", self.j.tambah_slip, "utama"), self.t_hapus))
        self.wadah = gulir(QWidget())
        self.l.addWidget(self.wadah, 1)
        self.muat()

    def muat(self):
        self.t_hapus.setEnabled(bool(self.b.db["slip"]))
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(4, 4, 14, 14)
        l.setSpacing(16)
        for s in sorted(self.b.db["slip"], key=lambda s: s["nama"].casefold()):
            k, kl = tema.kartu(tegak=False)
            g = tema.label("")
            g.setFixedSize(150, 84)
            g.setAlignment(Qt.AlignCenter)
            pm = QPixmap()
            if data := self.b.baca_gambar(s["gambar"]):
                pm.loadFromData(data)
                g.setPixmap(pm.scaled(150, 84, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                g.setText("Tanpa foto")
            kl.addWidget(g)
            t = QVBoxLayout()
            t.addStretch(1)
            t.addWidget(tema.label(s["nama"], "subjudul"))
            n = sum(i["slip"] == s["id"] for i in self.b.db["isian"])
            t.addWidget(tema.label(f"{s['w']:g} × {s['h']:g} mm  ·  {len(s['forms'])} form  ·  {n} isian tersimpan", "redup"))
            t.addStretch(1)
            kl.addLayout(t, 1)
            sid = s["id"]
            kl.addWidget(tema.tombol("Atur Form", lambda i=sid: self.j.atur_form(i), "utama"))
            kl.addWidget(tema.tombol("Ubah Data", lambda i=sid: self.ubah(i)))
            kl.addWidget(tema.tombol("Salin", lambda i=sid: self.salin(i)))
            kl.addWidget(tema.tombol("Hapus", lambda i=sid: self.hapus(i), "bahaya"))
            l.addWidget(k)
        if not self.b.db["slip"]:
            l.addWidget(tema.label("Belum ada slip. Tekan Tambah Slip untuk mulai.", "redup"))
        l.addStretch(1)
        self.wadah.setWidget(w)

    def ubah(self, sid):
        d = DialogSlip(self, self.b, self.b.slip(sid))
        if d.exec():
            self.muat()

    def salin(self, sid):
        s = copy.deepcopy(self.b.slip(sid))
        dasar, n = s["nama"] + " (salinan)", 2
        s.update(id=model.id_baru(), nama=dasar)
        while any(x["nama"] == s["nama"] for x in self.b.db["slip"]):
            s["nama"], n = f"{dasar} {n}", n + 1
        self.b.db["slip"].append(s)
        self.b.simpan()
        self.muat()

    def hapus_pilihan(self):
        d = DialogHapus(self, self.b)
        if d.exec():
            self.hapus(*d.pilihan())

    def hapus(self, *ids):
        nama = [self.b.slip(i)["nama"] for i in ids]
        n = sum(i["slip"] in ids for i in self.b.db["isian"])
        if tema.tanya(self, "Hapus slip ini?\n\n" + "\n".join(f"• {x}" for x in nama)
                      + f"\n\n{n} isian tersimpannya ikut terhapus. Ini tidak bisa diurungkan.",
                      "Hapus", "Batal") == 0:
            for i in ids:
                self.b.hapus_slip(i)
            self.muat()


class DialogHapus(QDialog):
    def __init__(self, induk, b):
        super().__init__(induk)
        self.setWindowTitle("Hapus Slip")
        self.setMinimumWidth(440)
        l = QVBoxLayout(self)
        l.setContentsMargins(22, 20, 22, 20)
        l.addWidget(tema.label("Centang slip yang mau dihapus", "subjudul"))
        self.d = QListWidget()
        for s in sorted(b.db["slip"], key=lambda s: s["nama"].casefold()):
            i = QListWidgetItem(s["nama"])
            i.setData(Qt.UserRole, s["id"])
            i.setCheckState(Qt.Unchecked)
            self.d.addItem(i)
        l.addWidget(self.d)
        lanjut = tema.tombol("Hapus…", self.accept, "bahaya")
        lanjut.setEnabled(False)
        self.d.itemChanged.connect(lambda _: lanjut.setEnabled(bool(self.pilihan())))
        l.addLayout(tema.baris(None, tema.tombol("Batal", self.reject), lanjut))

    def pilihan(self):
        return [self.d.item(i).data(Qt.UserRole) for i in range(self.d.count())
                if self.d.item(i).checkState() == Qt.Checked]
