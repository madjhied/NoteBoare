"""Bentuk data slip dan form, serta perhitungannya. Semua ukuran dalam milimeter."""
import uuid
from decimal import Decimal

from . import angka

JENIS = {"teks": "Teks", "nilai": "Nilai", "jumlah": "Penjumlahan", "terbilang": "Terbilang",
         "pilihan": "Pilihan (centang/silang)"}
DIISI = ("teks", "nilai", "pilihan")   # jenis yang diisi pengguna


def id_baru():
    return uuid.uuid4().hex[:12]


def form_baru(nama, x=10.0, y=10.0, w=50.0, h=6.0, jenis="teks", **lain):
    f = dict(id=id_baru(), nama=nama, jenis=jenis, x=x, y=y, w=w, h=h,
             mode="spasi",            # spasi | kotak
             huruf_pt=12.0,           # 12pt = 10 huruf/inci, 10pt = 12, 8pt = 15
             spasi=0.0,               # jarak tambahan antarhuruf
             baris=1, rata="kiri", kapital=False,
             n_kotak=10, kotak_w=5.0, kotak_h=6.0, kotak_jarak=0.0,
             tetap=(jenis in ("teks", "pilihan")), # isian dipertahankan saat dibuka lagi
             sumber=[],               # form asal untuk jumlah / terbilang
             opsi=[], tanda="centang", ganda=False)   # khusus jenis pilihan
    f.update(lain)
    return samakan_ukuran(f)


def samakan_ukuran(f):
    """Pada mode kotak, ukuran form selalu mengikuti ukuran kotaknya."""
    if f["jenis"] == "pilihan":
        if f["opsi"]:                 # x,y form = sudut kiri atas dari semua opsi
            kiri, atas = min(o["dx"] for o in f["opsi"]), min(o["dy"] for o in f["opsi"])
            f["x"], f["y"] = round(f["x"] + kiri, 2), round(f["y"] + atas, 2)
            for o in f["opsi"]:
                o["dx"], o["dy"] = round(o["dx"] - kiri, 2), round(o["dy"] - atas, 2)
        f["w"] = max((o["dx"] for o in f["opsi"]), default=0) + f["kotak_w"]
        f["h"] = max((o["dy"] for o in f["opsi"]), default=0) + f["kotak_h"]
    elif f["mode"] == "kotak":
        n, b = f["n_kotak"], f["baris"]
        f["w"] = n * f["kotak_w"] + (n - 1) * f["kotak_jarak"]
        f["h"] = b * f["kotak_h"] + (b - 1) * f["kotak_jarak"]
    return f


def opsi_baru(nama, dx, dy):
    return dict(id=id_baru(), nama=nama, dx=dx, dy=dy)


def terpilih(f, nilai):
    """Opsi yang ditandai. Nilainya disimpan sebagai daftar id dipisah koma."""
    ids = str(nilai or "").split(",")
    return [o for o in f["opsi"] if o["id"] in ids]


def ringkas(f, nilai):
    return ", ".join(o["nama"] for o in terpilih(f, nilai)) if f["jenis"] == "pilihan" else str(nilai or "")


def slip_baru(nama, w, h, forms=None, gambar=None):
    return dict(id=id_baru(), nama=nama, w=float(w), h=float(h), gambar=gambar,
                forms=forms or [], cetak="isian")


def cari(slip, fid):
    return next((f for f in slip["forms"] if f["id"] == fid), None)


def bergantung(slip, fid, target, lihat=None):
    """Apakah form fid memakai target, langsung atau lewat form lain?"""
    lihat = lihat or set()
    if fid == target:
        return True
    if fid in lihat:
        return False
    lihat.add(fid)
    f = cari(slip, fid)
    return bool(f) and f["jenis"] in ("jumlah", "terbilang") and any(
        bergantung(slip, s, target, lihat) for s in f["sumber"])


def calon_sumber(slip, form):
    return [f for f in slip["forms"]
            if f["jenis"] in ("nilai", "jumlah") and not bergantung(slip, f["id"], form["id"])]


def angka_form(slip, f, isi, _jejak=()):
    if f is None or f["id"] in _jejak:
        return None
    if f["jenis"] == "nilai":
        return angka.baca(isi.get(f["id"], ""))
    if f["jenis"] == "jumlah":
        bagian = [angka_form(slip, cari(slip, s), isi, _jejak + (f["id"],)) for s in f["sumber"]]
        bagian = [b for b in bagian if b is not None]
        return sum(bagian, Decimal(0)) if bagian else None
    return None


def hitung(slip, isi):
    """Teks akhir yang tampil di tiap form."""
    hasil = {}
    for f in slip["forms"]:
        if f["jenis"] == "pilihan":
            hasil[f["id"]] = ",".join(o["id"] for o in terpilih(f, isi.get(f["id"])))
            continue
        if f["jenis"] == "teks":
            t = str(isi.get(f["id"], "")).strip()
        elif f["jenis"] == "terbilang":
            sumber = cari(slip, f["sumber"][0]) if f["sumber"] else None
            n = angka_form(slip, sumber, isi)
            try:
                t = angka.terbilang(n)
            except ValueError:
                t = "(nilai terlalu besar)"
        else:
            n = angka_form(slip, f, isi)
            t = angka.tulis(n)
            if f["mode"] == "kotak":
                t = t.replace(".", "")
        hasil[f["id"]] = t.upper() if f["kapital"] else t
    return hasil


def nilai_utama(slip, isi):
    """Angka untuk riwayat: penjumlahan bila ada, kalau tidak nilai pertama."""
    for jenis in ("jumlah", "nilai"):
        for f in slip["forms"]:
            if f["jenis"] == jenis:
                n = angka_form(slip, f, isi)
                if n is not None:
                    return angka.tulis(n)
    return ""


def isi_awal(slip, isi):
    """Isian tersimpan yang dibuka lagi: hanya form 'tetap' yang dipertahankan."""
    return {f["id"]: isi[f["id"]] for f in slip["forms"]
            if f["tetap"] and f["jenis"] in DIISI and isi.get(f["id"])}


def pindah_isi(lama, baru, isi):
    """Cocokkan isian ke versi slip lain, lewat id lalu lewat nama form."""
    hasil = {}
    for f in lama["forms"]:
        if f["id"] in isi:
            t = cari(baru, f["id"]) or next(
                (b for b in baru["forms"] if b["nama"] == f["nama"] and b["jenis"] == f["jenis"]), None)
            if t and f["jenis"] == t["jenis"] == "pilihan":
                nama = {o["nama"] for o in terpilih(f, isi[f["id"]])}
                hasil[t["id"]] = ",".join(o["id"] for o in t["opsi"] if o["nama"] in nama)
            elif t:
                hasil[t["id"]] = isi[f["id"]]
    return hasil
