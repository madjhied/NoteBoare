"""Meluruskan foto slip dan mengusulkan posisi form. Hasilnya selalu perlu diperiksa."""
import cv2
import numpy as np

from .model import form_baru, opsi_baru


def buka(path):
    """Baca foto (jalur Windows berhuruf non-ASCII aman; rotasi EXIF diterapkan)."""
    try:
        img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    except (OSError, cv2.error):
        img = None
    if img is None:
        raise ValueError("Foto tidak bisa dibaca. Gunakan JPG, PNG, BMP, WEBP, atau TIFF.")
    skala = 3000 / max(img.shape[:2])
    return cv2.resize(img, None, fx=skala, fy=skala, interpolation=cv2.INTER_AREA) if skala < 1 else img


def urut_sudut(p):
    """Kiri-atas, kanan-atas, kanan-bawah, kiri-bawah."""
    p = np.array(p, np.float32).reshape(4, 2)
    j, s = p.sum(1), p[:, 0] - p[:, 1]
    return np.array([p[j.argmin()], p[s.argmax()], p[j.argmax()], p[s.argmin()]], np.float32)


def sudut(img):
    """Tebak keempat sudut kertas; kalau tidak ketemu, pakai seluruh foto."""
    t, l = img.shape[:2]
    k = 800 / max(t, l)
    abu = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(img, None, fx=k, fy=k), cv2.COLOR_BGR2GRAY), (5, 5), 0)
    luas_foto = abu.shape[0] * abu.shape[1]
    tepi = cv2.dilate(cv2.Canny(abu, 40, 120), np.ones((3, 3), np.uint8), iterations=2)
    _, terang = cv2.threshold(abu, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    for peta in (terang, tepi):
        kontur, _ = cv2.findContours(peta, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in sorted(kontur, key=cv2.contourArea, reverse=True)[:3]:
            c = cv2.convexHull(c)
            a = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
            if len(a) == 4 and 0.2 * luas_foto < cv2.contourArea(a) < 0.97 * luas_foto:
                return urut_sudut(a / k)
    return np.array([[0, 0], [l - 1, 0], [l - 1, t - 1], [0, t - 1]], np.float32)


def luruskan(img, titik, w_mm, h_mm):
    ppm = min(10.0, 2600 / max(w_mm, h_mm))
    w, h = round(w_mm * ppm), round(h_mm * ppm)
    m = cv2.getPerspectiveTransform(np.array(titik, np.float32),
                                    np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32))
    return cv2.warpPerspective(img, m, (w, h), flags=cv2.INTER_AREA, borderValue=(255, 255, 255))


def ke_jpg(img):
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()


def _tumpuk(a, b):
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y / max(1e-6, min(a[2] * a[3], b[2] * b[3]))


def cari_form(img, w_mm, h_mm):
    """Usulkan form dari kotak, garis, dan titik-titik."""
    t, l = img.shape[:2]
    px, py = l / w_mm, t / h_mm
    ppm = (px + py) / 2
    abu = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blok = max(15, int(5 * ppm)) | 1
    hitam = cv2.adaptiveThreshold(abu, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, blok, 12)
    tepi = int(1.2 * ppm)            # tepi kertas bukan garis form
    hitam[:tepi], hitam[-tepi:], hitam[:, :tepi], hitam[:, -tepi:] = 0, 0, 0, 0

    def inti(a, b):
        return cv2.getStructuringElement(cv2.MORPH_RECT, (max(1, int(a)), max(1, int(b))))

    datar = cv2.morphologyEx(cv2.morphologyEx(hitam, cv2.MORPH_CLOSE, inti(.6 * ppm, 1)),
                             cv2.MORPH_OPEN, inti(3.2 * ppm, 1))
    tegak = cv2.morphologyEx(cv2.morphologyEx(hitam, cv2.MORPH_CLOSE, inti(1, .6 * ppm)),
                             cv2.MORPH_OPEN, inti(1, 3.2 * ppm))
    kisi = cv2.dilate(cv2.bitwise_or(datar, tegak), inti(.4 * ppm, .4 * ppm))
    tulisan = cv2.bitwise_and(hitam, cv2.bitwise_not(cv2.dilate(kisi, np.ones((3, 3), np.uint8))))

    def ada_tulisan(x, y, w, h):
        d = int(.4 * ppm)
        bagian = tulisan[int(y + d):int(y + h - d), int(x + d):int(x + w - d)]
        return bagian.size and np.count_nonzero(bagian) / bagian.size > .025

    # 1. Sel tertutup di antara garis
    jml, _, stat, _ = cv2.connectedComponentsWithStats(cv2.bitwise_not(kisi), connectivity=4)
    sel = []
    for x, y, w, h, luas in stat[1:jml]:
        if (luas > .85 * w * h and 2.5 * ppm < h < 30 * ppm and 2.2 * ppm < w < .97 * l
                and not ada_tulisan(x, y, w, h)):
            d = .2 * ppm             # kembalikan tebal garis yang dilebarkan
            sel.append((x - d, y - d, w + 2 * d, h + 2 * d))
    sel.sort(key=lambda s: (round(s[1] / (2 * ppm)), s[0]))

    centang = []
    hasil = []                       # (x, y, w, h, tambahan) dalam piksel
    sisa = list(sel)
    while sisa:
        deret = [sisa.pop(0)]
        while True:                  # kotak kecil berderet -> satu form mode kotak
            a = deret[-1]
            b = next((s for s in sisa if a[2] < 12 * ppm and abs(s[1] - a[1]) < 1.2 * ppm
                      and abs(s[2] - a[2]) < .2 * a[2] + .3 * ppm and abs(s[3] - a[3]) < .2 * a[3] + .3 * ppm
                      and -.5 * ppm < s[0] - a[0] - a[2] < 2.5 * ppm), None)
            if not b:
                break
            deret.append(b)
            sisa.remove(b)
        x, y, w, h = deret[0]
        if len(deret) >= 3:
            n = len(deret)
            langkah = (deret[-1][0] - x) / (n - 1)
            lebar = float(np.median([d[2] for d in deret]))
            jarak = max(0, langkah - lebar)
            if jarak < .7 * ppm:     # hanya setebal garis: anggap kotak menempel
                lebar, jarak = langkah, 0
            hasil.append((x, y, n * lebar + (n - 1) * jarak, h, dict(
                mode="kotak", n_kotak=n, kotak_w=round(lebar / px, 2),
                kotak_h=round(h / py, 2), kotak_jarak=round(jarak / px, 2))))
        else:
            centang += [d for d in deret if d[2] <= 7 * ppm and .75 < d[2] / d[3] < 1.33]
            # Diberi jarak 1 mm supaya tulisan tidak menempel ke garis
            hasil += [(d[0] + ppm, d[1], d[2] - 2 * ppm, d[3], {}) for d in deret if d[2] > 7 * ppm]

    # Kotak kecil terpisah yang sebaris atau sekolom -> satu form pilihan
    while centang:
        grup = [centang.pop(0)]
        for a in grup:               # grup bertambah selama ditelusuri
            for b in centang[:]:
                dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
                if (abs(a[2] - b[2]) < .8 * ppm and
                        (dy < 1.2 * ppm and dx < 60 * ppm or dx < 1.2 * ppm and dy < 15 * ppm)):
                    grup.append(b)
                    centang.remove(b)
        if len(grup) < 2:
            continue                 # satu kotak saja terlalu sering salah tebak
        x, y = min(g[0] for g in grup), min(g[1] for g in grup)
        w, h = (float(np.median([g[k] for g in grup])) for k in (2, 3))
        hasil.append((x, y, max(g[0] for g in grup) + w - x, max(g[1] for g in grup) + h - y, dict(
            jenis="pilihan", kotak_w=round(w / px, 2), kotak_h=round(h / py, 2),
            opsi=[opsi_baru(f"Pilihan {n}", round(float(g[0] - x) / px, 2), round(float(g[1] - y) / py, 2))
                  for n, g in enumerate(grup, 1)])))

    # 2. Garis isian dan titik-titik: tempat menulis ada di atasnya
    kontur, _ = cv2.findContours(tulisan, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    titik = np.zeros_like(tulisan)
    for c in kontur:
        x, y, w, h = cv2.boundingRect(c)
        if w < 1.3 * ppm and h < 1.2 * ppm:
            titik[y:y + h, x:x + w] = 255
    titik = cv2.morphologyEx(cv2.morphologyEx(titik, cv2.MORPH_CLOSE, inti(2.2 * ppm, 1)),
                             cv2.MORPH_OPEN, inti(10 * ppm, 1))
    garis = []
    for peta in (datar, titik):
        for c in cv2.findContours(peta, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
            x, y, w, h = cv2.boundingRect(c)
            if w < 10 * ppm or h > 2 * ppm or w > .97 * l:
                continue
            sentuh = tegak[max(0, y - int(ppm)):y + h + int(ppm), x:x + w]
            if peta is datar and np.count_nonzero(sentuh.any(axis=0)) > 0:
                continue             # bagian dari tabel atau kotak
            if peta is datar:        # huruf yang berdempetan bukan garis utuh
                pita = hitam[max(0, y - 1):y + h + 1, x:x + w]
                if np.count_nonzero(pita.any(axis=0)) < .92 * w:
                    continue
            garis.append((x, y, w, h))
    for x, y, w, h in garis:
        tinggi = 6 * ppm
        atas = y - tinggi
        if atas > 0 and not ada_tulisan(x, atas, w, tinggi):
            hasil.append((x, atas, w, tinggi, {}))

    bersih = []
    for r in hasil:
        if all(_tumpuk(r, b) < .35 for b in bersih):
            bersih.append(r)
    bersih.sort(key=lambda r: (round((r[1] + r[3]) / (4 * ppm)), r[0]))
    forms = []
    for i, (x, y, w, h, extra) in enumerate(bersih[:150], 1):
        extra = {k: float(v) if k.startswith("kotak_") else v for k, v in extra.items()}
        f = form_baru(f"Isian {i}", *(round(float(v), 2) for v in (x / px, y / py, w / px, h / py)), **extra)
        tinggi = f["kotak_h"] if f["mode"] == "kotak" else f["h"]
        f["huruf_pt"] = 12.0 if tinggi >= 4.5 else 10.0 if tinggi >= 3.7 else 8.0
        forms.append(f)
    return forms
