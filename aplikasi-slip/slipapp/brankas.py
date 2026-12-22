"""Penyimpanan terenkripsi di folder aplikasi.

Data dikunci dengan satu kunci acak (AES-256-GCM). Kunci itu dibungkus dua kali:
dengan kata sandi dan dengan kode pemulihan (scrypt).
"""
import base64
import copy
import json
import os
import re
import secrets
import socket
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from . import model

SCRYPT_N = 2**16
_ABJAD = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


class SandiSalah(Exception):
    pass


class FileRusak(Exception):
    pass


def b64(b):
    return base64.b64encode(b).decode()


def _turunkan(sandi, garam, n):
    return Scrypt(salt=garam, length=32, n=n, r=8, p=1).derive(sandi.encode())


def _bungkus(kunci, sandi):
    garam, nonce = os.urandom(16), os.urandom(12)
    return dict(garam=b64(garam), nonce=b64(nonce), n=SCRYPT_N,
                isi=b64(AESGCM(_turunkan(sandi, garam, SCRYPT_N)).encrypt(nonce, kunci, b"kunci")))


def _buka_bungkus(w, sandi):
    try:
        n = int(w["n"])
        if not 2**10 <= n <= 2**18:
            raise ValueError
        garam, nonce, isi = (base64.b64decode(w[k]) for k in ("garam", "nonce", "isi"))
    except (KeyError, ValueError, TypeError) as e:
        raise FileRusak("Berkas kunci rusak") from e
    try:
        return AESGCM(_turunkan(sandi, garam, n)).decrypt(nonce, isi, b"kunci")
    except InvalidTag as e:
        raise SandiSalah from e


def _kode(teks):
    return re.sub(r"[^A-Z0-9]", "", teks.upper())


def _tulis(path, data):
    """Tulis lewat berkas sementara, supaya listrik mati tidak merusak data lama."""
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _kosong():
    return dict(versi=1, slip=[], isian=[], riwayat=[],
                atur=dict(tema="terang", kunci_menit=10), mesin={})


class Brankas:
    def __init__(self, folder):
        self.folder = folder
        self.f_kunci = os.path.join(folder, "kunci.json")
        self.f_data = os.path.join(folder, "data.enc")
        self.d_gambar = os.path.join(folder, "gambar")
        self.kunci = None
        self.db = None

    # --- buka / kunci
    def ada(self):
        # data.enc tanpa kunci.json = rusak, bukan pemakaian pertama
        return os.path.exists(self.f_kunci) or os.path.exists(self.f_data)

    def _enkrip(self, data, label):
        nonce = os.urandom(12)
        return nonce + AESGCM(self.kunci).encrypt(nonce, data, label.encode())

    @staticmethod
    def _dekrip(kunci, data, label):
        try:
            return AESGCM(kunci).decrypt(data[:12], data[12:], label.encode())
        except (InvalidTag, ValueError) as e:
            raise FileRusak(f"Data {label} rusak atau bukan milik aplikasi ini") from e

    def _pasang_sandi(self, sandi):
        kode = "-".join("".join(secrets.choice(_ABJAD) for _ in range(5)) for _ in range(5))
        self.bungkus = dict(sandi=_bungkus(self.kunci, sandi), pulih=_bungkus(self.kunci, _kode(kode)))
        _tulis(self.f_kunci, json.dumps(self.bungkus).encode())
        return kode

    def buat(self, sandi):
        os.makedirs(self.d_gambar, exist_ok=True)
        self.kunci, self.db = os.urandom(32), _kosong()
        kode = self._pasang_sandi(sandi)
        self.simpan()
        return kode

    def _baca_kunci(self):
        try:
            with open(self.f_kunci, "rb") as f:
                return json.load(f)
        except (OSError, ValueError) as e:
            raise FileRusak("Berkas kunci.json hilang atau rusak") from e

    def buka(self, sandi, pulih=False):
        bungkus = self._baca_kunci()
        try:
            w = bungkus["pulih" if pulih else "sandi"]
        except (KeyError, TypeError) as e:
            raise FileRusak("Berkas kunci.json rusak") from e
        kunci = _buka_bungkus(w, _kode(sandi) if pulih else sandi)
        db = None
        for path in (self.f_data, self.f_data + ".lama"):
            try:
                with open(path, "rb") as f:
                    db = json.loads(self._dekrip(kunci, f.read(), "data"))
                break
            except (OSError, FileRusak, ValueError):
                continue
        if db is None:
            raise FileRusak("Berkas data.enc hilang atau rusak")
        self.kunci, self.bungkus, self.db = kunci, bungkus, db

    def cek_sandi(self, sandi):
        try:
            return _buka_bungkus(self.bungkus["sandi"], sandi) == self.kunci
        except SandiSalah:
            return False

    def ganti_sandi(self, baru):
        return self._pasang_sandi(baru)

    def simpan(self):
        data = self._enkrip(json.dumps(self.db).encode(), "data")
        if os.path.exists(self.f_data):
            with open(self.f_data, "rb") as f:
                _tulis(self.f_data + ".lama", f.read())
        _tulis(self.f_data, data)

    # --- gambar slip
    def simpan_gambar(self, data):
        gid = model.id_baru()
        os.makedirs(self.d_gambar, exist_ok=True)
        _tulis(os.path.join(self.d_gambar, gid + ".enc"), self._enkrip(data, "gambar:" + gid))
        return gid

    def baca_gambar(self, gid):
        if not gid:
            return None
        try:
            with open(os.path.join(self.d_gambar, gid + ".enc"), "rb") as f:
                return self._dekrip(self.kunci, f.read(), "gambar:" + gid)
        except (OSError, FileRusak):
            return None

    def bersihkan_gambar(self):
        """Hapus foto yang tidak lagi dipakai slip mana pun."""
        pakai = {s["gambar"] for s in self.db["slip"]}
        for nama in os.listdir(self.d_gambar) if os.path.isdir(self.d_gambar) else []:
            if nama.endswith(".enc") and nama[:-4] not in pakai:
                os.remove(os.path.join(self.d_gambar, nama))

    # --- pencarian
    def slip(self, sid):
        return next((s for s in self.db["slip"] if s["id"] == sid), None)

    def isian(self, iid):
        return next((s for s in self.db["isian"] if s["id"] == iid), None)

    def hapus_slip(self, sid):
        self.db["slip"] = [s for s in self.db["slip"] if s["id"] != sid]
        self.db["isian"] = [i for i in self.db["isian"] if i["slip"] != sid]
        self.simpan()
        self.bersihkan_gambar()

    # --- pengaturan per komputer
    def mesin(self):
        return self.db["mesin"].setdefault(socket.gethostname() or "komputer",
                                           dict(printer="", geser={}))

    def geser(self, printer, sid):
        g = self.mesin()["geser"].get(printer, {})
        u, s = g.get("umum", [0, 0]), g.get(sid, [0, 0])
        return u[0] + s[0], u[1] + s[1]

    def atur_geser(self, printer, kunci, dx, dy):
        self.mesin()["geser"].setdefault(printer, {})[kunci] = [dx, dy]

    # --- cadangan
    def cadangkan(self, path, hanya=None):
        db = copy.deepcopy(self.db)
        db["mesin"] = {}
        if hanya is not None:
            db["slip"] = [s for s in db["slip"] if s["id"] in hanya]
            db["isian"] = [i for i in db["isian"] if i["slip"] in hanya]
            db["riwayat"] = []
        foto = {}
        for s in db["slip"]:
            data = self.baca_gambar(s["gambar"])
            if data:
                foto[s["gambar"]] = b64(data)
        isi = json.dumps(dict(db=db, gambar=foto)).encode()
        _tulis(path, json.dumps(dict(
            jenis="cadangan-cetak-slip", versi=1, bungkus=self.bungkus["sandi"],
            isi=b64(self._enkrip(isi, "cadangan")))).encode())

    def cadangan_otomatis(self):
        folder = os.path.join(self.folder, "cadangan-otomatis")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, time.strftime("sebelum-impor-%Y%m%d-%H%M%S.cadslip"))
        self.cadangkan(path)
        return path

    @staticmethod
    def baca_cadangan(path, sandi):
        try:
            with open(path, "rb") as f:
                luar = json.load(f)
            if luar["jenis"] != "cadangan-cetak-slip":
                raise ValueError
            data = base64.b64decode(luar["isi"])
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise FileRusak("Berkas ini bukan cadangan Cetak Slip, atau sudah rusak") from e
        kunci = _buka_bungkus(luar["bungkus"], sandi)
        return json.loads(Brankas._dekrip(kunci, data, "cadangan"))

    def impor(self, paket, ganti=False, bentrok=lambda nama: "keduanya"):
        """Masukkan cadangan. bentrok(nama) menjawab 'timpa', 'keduanya', atau 'lewati'."""
        # Semua keputusan diambil sebelum ada data yang berubah
        masuk = paket["db"]
        nama_ada = {s["nama"].casefold(): s for s in self.db["slip"]}
        putusan = {}
        if not ganti:
            for s in masuk["slip"]:
                if s["nama"].casefold() in nama_ada or self.slip(s["id"]):
                    putusan[s["id"]] = bentrok(s["nama"])
        cadangan = self.cadangan_otomatis()
        sebelum = self.db
        db = self.db = copy.deepcopy(self.db)
        try:
            if ganti:
                db["slip"], db["isian"], db["riwayat"] = [], [], []
            peta = {}
            for s in masuk["slip"]:
                s, asal = copy.deepcopy(s), s["id"]
                aksi = putusan.get(asal, "baru")
                if aksi == "lewati":
                    continue
                foto = paket["gambar"].get(s["gambar"] or "")
                s["gambar"] = self.simpan_gambar(base64.b64decode(foto)) if foto else None
                if aksi == "keduanya":
                    s["id"] = model.id_baru()
                    dasar, n = s["nama"], 2
                    while any(x["nama"].casefold() == s["nama"].casefold() for x in db["slip"]):
                        s["nama"], n = f"{dasar} ({n})", n + 1
                elif aksi == "timpa":
                    lama = self.slip(asal) or next(
                        x for x in db["slip"] if x["nama"].casefold() == s["nama"].casefold())
                    for i in db["isian"]:
                        if i["slip"] == lama["id"]:
                            i["isi"] = model.pindah_isi(lama, s, i["isi"])
                    s["id"] = lama["id"]
                    db["slip"].remove(lama)
                db["slip"].append(s)
                peta[asal] = s["id"]
            for i in masuk["isian"]:
                if i["slip"] not in peta:
                    continue
                i = dict(i, slip=peta[i["slip"]])
                kembar = [x for x in db["isian"]
                          if x["slip"] == i["slip"] and x["nama"].casefold() == i["nama"].casefold()]
                for x in kembar:
                    db["isian"].remove(x)
                if any(x["id"] == i["id"] for x in db["isian"]):
                    i["id"] = model.id_baru()
                db["isian"].append(i)
            ada = {r["id"] for r in db["riwayat"]}
            db["riwayat"] += [dict(r, slip=peta.get(r["slip"], r["slip"]))
                              for r in masuk["riwayat"] if r["id"] not in ada]
            db["riwayat"].sort(key=lambda r: r["waktu"])
            self.simpan()
        except Exception:
            self.db = sebelum
            raise
        self.bersihkan_gambar()
        return cadangan, len(peta)
