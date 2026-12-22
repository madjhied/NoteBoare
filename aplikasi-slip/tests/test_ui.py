"""Menjalankan alur nyata lewat tampilan, dengan printer diarahkan ke PDF."""
import os

import cv2
import pytest
from PySide6.QtCore import QRectF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QInputDialog, QMessageBox, QPushButton

from test_inti import app, contoh_foto
from slipapp import cetak, model
from slipapp.ui import kelola, masuk, tema
from slipapp.ui.jendela import Jendela

POTRET = os.environ.get("POTRET")


def potret(w, nama):
    if POTRET:
        app.processEvents()
        w.grab().save(os.path.join(POTRET, nama + ".png"))


@pytest.fixture
def j(tmp_path, monkeypatch):
    monkeypatch.setattr(masuk, "tampil_kode", lambda *a: None)
    asli = cetak.siapkan
    monkeypatch.setattr(cetak, "daftar_printer", lambda: ["EPSON PLQ-30"])
    monkeypatch.setattr(cetak, "siapkan", lambda n, s: asli(n, s, pdf=str(tmp_path / "hasil.pdf")))
    def tak_terduga(m):
        raise AssertionError("dialog tak terduga: " + m.text())
    monkeypatch.setattr(QMessageBox, "exec", tak_terduga)
    app.setStyle("Fusion")
    app.setFont(tema.huruf_dasar())
    j = Jendela(str(tmp_path / "data"))
    j.show()
    potret(j, "1-masuk")
    j.masuk.s1.setText("rahasia")
    j.masuk.s2.setText("rahasia")
    j.masuk.masuk()
    yield j
    j.kunci()
    j.close()


def test_alur(j, tmp_path, monkeypatch):
    foto = str(tmp_path / "foto slip é.png")
    cv2.imencode(".png", contoh_foto())[1].tofile(foto)
    monkeypatch.setattr(kelola.DialogSudut, "exec", lambda s: (s.show(), potret(s, "2-sudut"), s.hide(), 1)[-1])
    d = kelola.DialogSlip(j, j.b)
    d.nama.setText("Slip Setoran")
    d.w.setValue(200)
    d.h.setValue(90)
    d.pakai(foto)
    d.simpan()
    assert d.ditemukan == 4
    slip = d.slip

    e = kelola.PengaturForm(j, j.b, slip)
    e.show()
    app.processEvents()
    rek, nilai, nama, berita = e.slip["forms"]
    for f, n in ((rek, "No Rekening"), (nilai, "Jumlah"), (nama, "Nama"), (berita, "Terbilang")):
        f["nama"] = n
    nilai.update(jenis="nilai", rata="kanan", tetap=False)
    berita.update(jenis="terbilang", sumber=[nilai["id"]], h=10, baris=2)
    e.form_digambar(QRectF(120, 75, 60, 7))
    baru = e.slip["forms"][-1]
    baru.update(nama="Total", jenis="jumlah", sumber=[nilai["id"]])
    e.rekam()
    app.processEvents()
    e.dorong(1, 0)
    assert baru["x"] == 121
    e.urungkan()
    assert e.slip["forms"][-1]["x"] == 120
    e.pilih([rek["id"]])
    app.processEvents()
    app.processEvents()
    potret(e, "3-atur-form")
    e.urut_posisi()
    awal = [x["id"] for x in e.slip["forms"]]
    from PySide6.QtCore import QModelIndex
    e.daftar.model().moveRow(QModelIndex(), 0, QModelIndex(), 3)
    app.processEvents()
    app.processEvents()
    assert [x["id"] for x in e.slip["forms"]] == awal[1:3] + awal[:1] + awal[3:]
    e.simpan()

    j.ke(0)
    h = j.hal[0]
    f = {x["nama"]: x["id"] for x in slip["forms"]}
    m = h.form.masukan
    QTest.keyClicks(m[f["No Rekening"]], "1234567890")
    QTest.keyClicks(m[f["Nama"]], "PT Maju Jaya")
    QTest.keyClicks(m[f["Jumlah"]], "1500000")
    assert m[f["Jumlah"]].text() == "1.500.000"
    assert h.form.teks[f["Terbilang"]] == "satu juta lima ratus ribu rupiah"
    urut = [x["id"] for x in slip["forms"] if x["id"] in m]
    j.activateWindow()
    m[urut[0]].setFocus()
    QTest.keyClick(m[urut[0]], Qt.Key_Return)
    assert j.focusWidget() is m[urut[1]]
    potret(j, "4-isi")
    h.cetak()
    assert (tmp_path / "hasil.pdf").stat().st_size > 1000
    assert j.b.db["riwayat"][0]["nilai"] == "1.500.000"
    assert j.b.db["riwayat"][0]["isi"][f["Jumlah"]] == "1.500.000"

    for n in ("Biaya A", "Biaya B"):
        monkeypatch.setattr(QInputDialog, "getText", lambda *a, _n=n, **k: (_n, True))
        h.isian = None
        h.simpan()
    j.buka_isian(j.b.db["isian"][0]["id"])
    assert h.form.isi == {f["No Rekening"]: "1234567890", f["Nama"]: "PT Maju Jaya"}
    j.ke(1)
    potret(j, "5-rutin")

    # kelebihan kotak harus ditolak
    pesan = []
    monkeypatch.setattr(tema, "gagal", lambda i, t, *a: pesan.append(t))
    j.ke(0)
    h.form.masukan[f["No Rekening"]].setText("12345678901")
    h.cetak()
    assert "tidak muat" in pesan[0] and len(j.b.db["riwayat"]) == 1

    from slipapp.ui.daftar import CetakBerurutan
    monkeypatch.setattr(tema, "tanya", lambda *a, **k: 0)
    monkeypatch.setattr(tema, "info", lambda *a, **k: None)
    c = CetakBerurutan(j, j.b, j.b.db["isian"])
    c.show()
    for _, _, k in c.kartu:
        k.masukan[f["Jumlah"]].setText("250.000")
    potret(c, "6-berurutan")
    c.mulai()
    assert [r["nama"] for r in j.b.db["riwayat"][1:]] == ["Biaya A", "Biaya B"]
    for i, n in ((2, "7-kelola"), (3, "8-riwayat"), (4, "9-pengaturan")):
        j.ke(i)
        potret(j, n)
    j.b.db["atur"]["tema"] = "gelap"
    j.pakai_tema()
    j.buka_isi(slip["id"], j.b.db["riwayat"][0]["isi"])
    potret(j, "10-gelap")


def test_hapus_slip(j, monkeypatch):
    a, b, c = (model.slip_baru(n, 200, 90) for n in "ABC")
    j.b.db["slip"] += [a, b, c]
    j.b.db["isian"].append(dict(id="i", slip=a["id"], nama="x", isi={}))
    j.ke(2)

    def centang(d):
        for n in (0, 2):
            d.d.item(n).setCheckState(Qt.Checked)
        return 1
    monkeypatch.setattr(kelola.DialogHapus, "exec", centang)
    monkeypatch.setattr(tema, "tanya", lambda *a: 1)
    j.hal[2].hapus_pilihan()
    assert len(j.b.db["slip"]) == 3         # batal = tidak ada yang hilang
    monkeypatch.setattr(tema, "tanya", lambda *a: 0)
    j.hal[2].hapus_pilihan()
    assert [s["nama"] for s in j.b.db["slip"]] == ["B"] and not j.b.db["isian"]


def test_kunci_menutup_dialog(j):
    s = model.slip_baru("A", 200, 90, [model.form_baru("x")])
    j.b.db["slip"].append(s)
    from PySide6.QtCore import QTimer
    e = kelola.PengaturForm(j, j.b, s)
    e.slip["forms"].clear()
    QTimer.singleShot(50, j.kunci)
    e.exec()                               # harus kembali sendiri
    assert j.terkunci()
    j.masuk.s1.setText("salah")
    j.masuk.masuk()
    assert j.terkunci()
    j.masuk.s1.setText("rahasia")
    j.masuk.masuk()
    assert not j.terkunci()


def test_pilihan_di_layar(j, monkeypatch):
    n = model.form_baru("Nama", 20, 10)
    p = model.form_baru("Jenis Produk", 60, 30)
    s = model.slip_baru("Produk", 200, 90, [p, n])
    j.b.db["slip"].append(s)
    e = kelola.PengaturForm(j, j.b, s)
    e.show()

    def proses():
        for _ in range(4):
            app.processEvents()
    e.pilih([p["id"]])
    proses()
    jenis = e.panel.widget().findChildren(tema.Pilihan)[0]
    jenis.setCurrentIndex(jenis.findData("pilihan"))
    jenis.activated.emit(jenis.currentIndex())
    proses()
    tambah = [b for b in e.panel.widget().findChildren(QPushButton) if "Tambah Pilihan" in b.text()][0]
    tambah.click()
    proses()
    f = e.slip["forms"][0]
    assert len(f["opsi"]) == 3
    # seret kotak kedua saja dengan mouse
    awal = f["opsi"][0]["dx"] + f["x"]
    v = e.kanvas.viewport()
    dari = e.kanvas.mapFromScene(f["x"] + 2, f["y"] + f["opsi"][1]["dy"] + 2)
    ke = e.kanvas.mapFromScene(f["x"] + 32, f["y"] + f["opsi"][1]["dy"] + 2)
    QTest.mousePress(v, Qt.LeftButton, Qt.NoModifier, dari)
    QTest.mouseMove(v, ke)
    QTest.mouseRelease(v, Qt.LeftButton, Qt.NoModifier, ke)
    proses()
    assert abs(f["opsi"][1]["dx"] - 30) < .6 and f["x"] + f["opsi"][0]["dx"] == awal
    potret(e, "11-atur-pilihan")
    e.simpan()

    j.buka_isi(s["id"], {})
    form = j.hal[0].form
    w = form.masukan[p["id"]]
    a, b, c = w.kotak.values()
    a.click()
    b.click()
    assert form.isi[p["id"]] == f["opsi"][1]["id"]         # hanya satu
    b.click()
    assert form.isi[p["id"]] == ""                         # boleh dibatalkan
    b.click()
    potret(j, "12-isi-pilihan")
    QTest.keyClick(b, Qt.Key_Return)
    assert j.focusWidget() is form.masukan[n["id"]]
    s["forms"][0].update(ganda=True, tanda="silang")
    j.buka_isi(s["id"], {})
    w = j.hal[0].form.masukan[p["id"]]
    for k in list(w.kotak.values())[:2]:
        k.click()
    assert len(w.text().split(",")) == 2
    potret(j, "13-silang")
