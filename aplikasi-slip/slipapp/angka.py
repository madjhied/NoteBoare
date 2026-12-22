"""Nilai rupiah: membaca ketikan, menulis dengan titik ribuan, dan terbilang."""
import re
from decimal import Decimal

_SATUAN = ["", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh",
           "delapan", "sembilan", "sepuluh", "sebelas"]
_SKALA = [(10**15, "kuadriliun"), (10**12, "triliun"), (10**9, "miliar"),
          (10**6, "juta"), (10**3, "ribu")]


def baca(teks):
    """'1.500.000,50' -> Decimal. Kosong -> None."""
    t = str(teks or "").strip()
    # Angka tempelan bergaya komputer/Inggris: 1500000.50 atau 1,500,000.50
    if re.fullmatch(r"\d{4,}\.\d{1,2}", t):
        t = t.replace(".", ",")
    elif re.fullmatch(r"\d{1,3}(,\d{3})+\.\d{2}", t) or re.fullmatch(r"\d{1,3}(,\d{3}){2,}", t):
        t = t.replace(",", "").replace(".", ",")
    utuh, _, pecahan = t.partition(",")
    utuh = re.sub(r"[^0-9]", "", utuh)
    pecahan = re.sub(r"[^0-9]", "", pecahan)[:2]
    if not utuh and not pecahan:
        return None
    return Decimal(f"{utuh or '0'}.{pecahan or '0'}")


def tulis(nilai):
    if nilai is None:
        return ""
    sen = int((nilai * 100).to_integral_value())
    utuh, sen = divmod(sen, 100)
    hasil = f"{utuh:,}".replace(",", ".")
    return f"{hasil},{sen:02d}" if sen else hasil


def rapikan_ketikan(teks):
    """Format sambil mengetik; koma di ujung dibiarkan supaya sen bisa diketik."""
    n = baca(teks)
    if n is None:
        return ""
    t = str(teks).strip()
    if re.fullmatch(r"[\d.]*,\d{0,2}\d*", t):
        pecahan = t.split(",")[1][:2]
        return f"{int(n):,}".replace(",", ".") + "," + pecahan
    return tulis(n)


def _kata(n):
    if n < 12:
        return _SATUAN[n]
    if n < 20:
        return _kata(n - 10) + " belas"
    if n < 100:
        return (_kata(n // 10) + " puluh " + _kata(n % 10)).strip()
    if n < 200:
        return ("seratus " + _kata(n - 100)).strip()
    if n < 1000:
        return (_kata(n // 100) + " ratus " + _kata(n % 100)).strip()
    if n < 2000:
        return ("seribu " + _kata(n - 1000)).strip()
    for besar, nama in _SKALA:
        if n >= besar:
            return (_kata(n // besar) + f" {nama} " + _kata(n % besar)).strip()
    return ""


def terbilang(nilai, akhiran="rupiah"):
    if nilai is None:
        return ""
    utuh, sen = divmod(int((nilai * 100).to_integral_value()), 100)
    if utuh >= 10**18:
        raise ValueError("Nilai terlalu besar untuk terbilang")
    hasil = (_kata(utuh) or "nol") + (f" {akhiran}" if akhiran else "")
    if sen:
        hasil += f" {_kata(sen)} sen"
    return hasil
