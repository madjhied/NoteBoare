import json
import os
from decimal import Decimal as D

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import cv2
import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
from slipapp import angka, brankas, cetak, deteksi, gambar, model

brankas.SCRYPT_N = 2**10


@pytest.mark.parametrize("n,t", [
    (0, "nol rupiah"), (11, "sebelas rupiah"), (1500000, "satu juta lima ratus ribu rupiah"),
    (1000, "seribu rupiah"), (2111, "dua ribu seratus sebelas rupiah"),
    (1001000, "satu juta seribu rupiah"), (119, "seratus sembilan belas rupiah"),
    (3000000000, "tiga miliar rupiah"), (D("10.5"), "sepuluh rupiah lima puluh sen")])
def test_terbilang(n, t):
    assert angka.terbilang(D(n)) == t


@pytest.mark.parametrize("a,b", [("1500000", "1.500.000"), ("1.50", "150"), ("1500000.50", "1.500.000,50"),
                                 ("1,500,000.50", "1.500.000,50"), ("12,", "12,"), ("12,5", "12,5"), ("", ""),
                                 ("Rp 2.000", "2.000")])
def test_ketikan(a, b):
    assert angka.rapikan_ketikan(a) == b


def slip():
    a = model.form_baru("Pokok", jenis="nilai")
    b = model.form_baru("Biaya", jenis="nilai")
    j = model.form_baru("Total", jenis="jumlah", sumber=[a["id"], b["id"]])
    t = model.form_baru("Terbilang", jenis="terbilang", sumber=[j["id"]], w=90, h=12, baris=2)
    r = model.form_baru("Rekening", mode="kotak", n_kotak=10)
    return model.slip_baru("Setoran", 200, 90, [a, b, j, t, r]), a, b, j, t, r


def test_hitung_dan_lingkaran():
    s, a, b, j, t, r = slip()
    h = model.hitung(s, {a["id"]: "1.500.000", b["id"]: "2.500"})
    assert h[j["id"]] == "1.502.500"
    assert h[t["id"]] == "satu juta lima ratus dua ribu lima ratus rupiah"
    assert j not in model.calon_sumber(s, j)
    j["sumber"].append(j["id"])
    model.hitung(s, {})


def test_kotak_tepat_dan_kelebihan():
    r = model.form_baru("R", x=20, y=30, mode="kotak", n_kotak=5, kotak_w=5, kotak_h=6, kotak_jarak=1)
    pos, lebih = gambar.tata(r, "123")
    assert [p[1] for p in pos] == [22.5, 28.5, 34.5] and not lebih
    assert gambar.tata(r, "123456")[1]
    r["rata"] = "kanan"
    assert gambar.tata(r, "1")[0][0][1] == 46.5


def test_isi_tetap():
    s, a, b, j, t, r = slip()
    assert model.isi_awal(s, {a["id"]: "5", r["id"]: "123"}) == {r["id"]: "123"}


def test_brankas(tmp_path):
    b = brankas.Brankas(str(tmp_path / "A"))
    kode = b.buat("rahasia")
    s, a, *_, r = slip()
    s["gambar"] = b.simpan_gambar(b"foto")
    b.db["slip"].append(s)
    b.db["isian"].append(dict(id="i1", nama="Biaya A", slip=s["id"], isi={r["id"]: "9988776655"}))
    b.simpan()
    for d, _, fs in os.walk(tmp_path):
        for f in fs:
            assert b"9988776655" not in open(os.path.join(d, f), "rb").read()
    c = brankas.Brankas(str(tmp_path / "A"))
    with pytest.raises(brankas.SandiSalah):
        c.buka("salah")
    c.buka(kode.lower(), pulih=True)
    c.ganti_sandi("baru123")
    c.buka("baru123")
    assert c.baca_gambar(s["gambar"]) == b"foto"
    with pytest.raises(brankas.SandiSalah):
        c.buka("rahasia")

    f = str(tmp_path / "x.cadslip")
    c.cadangkan(f)
    d = brankas.Brankas(str(tmp_path / "B"))
    d.buat("lain123")
    with pytest.raises(brankas.SandiSalah):
        d.baca_cadangan(f, "lain123")
    p = d.baca_cadangan(f, "baru123")
    d.impor(p)
    assert d.db["isian"][0]["isi"][r["id"]] == "9988776655"
    assert d.baca_gambar(d.db["slip"][0]["gambar"]) == b"foto"
    d.impor(p, bentrok=lambda n: "keduanya")
    assert [x["nama"] for x in d.db["slip"]] == ["Setoran", "Setoran (2)"]
    assert len(d.db["isian"]) == 2 and len({i["id"] for i in d.db["isian"]}) == 2
    d.impor(p, bentrok=lambda n: "timpa")
    assert len(d.db["slip"]) == 2 and len(d.db["isian"]) == 2
    d.impor(p, bentrok=lambda n: "lewati")
    d.impor(p, ganti=True)
    assert len(d.db["slip"]) == 1
    d2 = brankas.Brankas(str(tmp_path / "B"))
    d2.buka("lain123")
    # data utama rusak -> salinan sebelumnya dipakai
    open(d2.f_data, "wb").write(b"rusak")
    d2.buka("lain123")


def contoh_foto():
    """Slip 200x90 mm pada 8 px/mm, difoto miring di atas meja gelap."""
    k = np.full((720, 1600, 3), 250, np.uint8)
    for i in range(10):
        cv2.rectangle(k, (480 + i * 40, 160), (520 + i * 40, 208), (40, 40, 40), 2)
    cv2.rectangle(k, (960, 300), (1500, 360), (40, 40, 40), 2)
    cv2.line(k, (480, 460), (1500, 460), (40, 40, 40), 2)
    for x in range(480, 1400, 12):
        cv2.circle(k, (x, 560), 2, (40, 40, 40), -1)
    for t, y in (("No Rekening", 195), ("Jumlah", 345), ("Nama", 460), ("Berita", 560)):
        cv2.putText(k, t, (60, y), cv2.FONT_HERSHEY_SIMPLEX, 1, (30, 30, 30), 2)
    m = cv2.getPerspectiveTransform(np.float32([[0, 0], [1600, 0], [1600, 720], [0, 720]]),
                                    np.float32([[150, 200], [1700, 130], [1760, 860], [110, 900]]))
    return cv2.warpPerspective(k, m, (1900, 1050), borderValue=(60, 50, 45))


def test_deteksi():
    foto = contoh_foto()
    lurus = deteksi.luruskan(foto, deteksi.sudut(foto), 200, 90)
    fs = deteksi.cari_form(lurus, 200, 90)
    kotak = [f for f in fs if f["mode"] == "kotak"]
    print([(f["nama"], f["mode"], f["x"], f["y"], f["w"], f["h"]) for f in fs])
    assert len(kotak) == 1 and kotak[0]["n_kotak"] == 10
    assert abs(kotak[0]["x"] - 60) < 1 and abs(kotak[0]["kotak_w"] - 5) < .2
    assert len(fs) == 4
    json.dumps(fs)


def test_cetak_pdf(tmp_path):
    s, a, *_ = slip()
    f = str(tmp_path / "s.pdf")
    p, tolak = cetak.siapkan("", s, pdf=f)
    assert tolak is None
    cetak.cetak(p, s, model.hitung(s, {a["id"]: "1500000"}))
    assert os.path.getsize(f) > 1000


def test_pilihan():
    A, B, C = (model.opsi_baru(n, x, 0) for n, x in (("Produk A", 0), ("Produk B", 30), ("Produk C", 60)))
    f = model.form_baru("Produk", 50, 20, jenis="pilihan", kotak_w=4, kotak_h=4, opsi=[A, B, C])
    assert (f["w"], f["h"], f["tetap"]) == (64, 4, True)
    s = model.slip_baru("S", 200, 90, [f])
    assert model.hitung(s, {f["id"]: f"{C['id']},{A['id']},hilang"})[f["id"]] == f"{A['id']},{C['id']}"
    assert model.ringkas(f, B["id"]) == "Produk B"
    A["dx"] = -10                            # opsi digeser ke kiri: sudut form ikut
    model.samakan_ukuran(f)
    assert (f["x"], A["dx"], B["dx"]) == (40, 0, 40)
    from PySide6.QtGui import QColor, QImage, QPainter
    hasil = []
    for tanda in ("centang", "silang"):
        f["tanda"] = tanda
        i = QImage(2000, 900, QImage.Format_RGB32)
        i.fill(QColor("white"))
        p = QPainter(i)
        p.scale(10, 10)
        gambar.gambar_slip(p, s, {f["id"]: B["id"]})
        p.end()
        hitam = [(x, y) for x in range(0, 2000, 2) for y in range(150, 300, 2) if i.pixelColor(x, y).lightness() < 90]
        assert hitam and all(800 <= x <= 840 and 200 <= y <= 240 for x, y in hitam)   # hanya kotak B
        hasil.append(hitam)
    assert hasil[0] != hasil[1]


def test_deteksi_kotak_centang():
    k = np.full((900, 2000, 3), 250, np.uint8)
    for i, x in enumerate((500, 800, 1100)):
        cv2.rectangle(k, (x, 300), (x + 45, 345), (40, 40, 40), 3)
        cv2.putText(k, "Produk " + "ABC"[i], (x + 65, 338), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (30, 30, 30), 2)
    fs = deteksi.cari_form(k, 200, 90)
    assert [f["jenis"] for f in fs] == ["pilihan"] and len(fs[0]["opsi"]) == 3
    assert abs(fs[0]["opsi"][2]["dx"] - 60) < .5
    json.dumps(fs)
