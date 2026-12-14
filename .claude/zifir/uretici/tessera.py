"""Cam mozaik (tessera) dönüştürücü: çizilmiş bir kareyi, hatları takip eden sıralar halinde dizilmiş
küçük cam taşlara çevirir (andamento). Taşların arası koyu derz; her taşın rengi, parlaklığı biraz farklı.
tesseralize(rgb_float, ts) -> rgb_float
"""
import math
import numpy as np
import cv2

DERZ = np.array([62, 58, 54], np.float32)


def _kenar(src):
    u8 = np.clip(src, 0, 255).astype(np.uint8)
    k = np.zeros(u8.shape[:2], np.uint8)
    for c in range(3):
        k |= cv2.Canny(cv2.GaussianBlur(u8[..., c], (5, 5), 0), 30, 80)
    return k


def _h(x, y, i):
    """Konuma bağlı sabit rastgele sayı [0,1): aynı yerdeki taş her karede aynı kalır (titreme olmaz)."""
    v = math.sin(round(x) * 12.9898 + round(y) * 78.233 + i * 37.719) * 43758.5453
    return v - math.floor(v)


def _n(x, y, i):
    return (_h(x, y, i) + _h(x, y, i + 17) + _h(x, y, i + 31) - 1.5) * 1.4


def _tas(cx, cy, ang, uz, gen, rng=None):
    c, s = math.cos(ang), math.sin(ang)
    pts = []
    for j, (a, b) in enumerate(((-uz, -gen), (uz, -gen), (uz, gen), (-uz, gen))):
        a += _n(cx, cy, j) * 0.9; b += _n(cx, cy, j + 5) * 0.9
        pts.append((cx + a * c - b * s, cy + a * s + b * c))
    return np.array(pts, np.int32)


def tesseralize(src, ts=15, tohum=11, parlak=None):
    H, W = src.shape[:2]
    rng = np.random.default_rng(tohum)
    kenar = _kenar(src)
    D = cv2.distanceTransform(255 - kenar, cv2.DIST_L2, 5)
    renk_kaynak = cv2.GaussianBlur(src, (0, 0), 1.6)
    taslar = []                                                     # (poly, renk)
    kaplama = np.zeros((H, W), np.uint8)
    nband = int(D.max() / ts) + 1
    for k in range(nband):
        esik = ((D > (k + 0.5) * ts) * 255).astype(np.uint8)
        kont, _ = cv2.findContours(esik, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        for c in kont:
            c = c[:, 0, :].astype(np.float32)
            if len(c) < ts:
                continue
            seg = np.sqrt(((np.roll(c, -1, 0) - c) ** 2).sum(1))
            L = np.concatenate([[0], np.cumsum(seg)])
            adim = ts * (0.95 + 0.15 * _h(k, len(c), 3))
            for s0 in np.arange(_h(k, c[0][0] + c[0][1], 4) * adim, L[-1] - adim * 0.3, adim):
                i = int(np.searchsorted(L, s0)) % len(c)
                a, b = c[(i - 3) % len(c)], c[(i + 3) % len(c)]
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                uz = adim / 2 - 1.3 - 1.2 * _h(c[i][0], c[i][1], 6)
                gen = ts / 2 - 1.3 - 1.0 * _h(c[i][0], c[i][1], 7)
                taslar.append(_tas(c[i][0], c[i][1], ang, uz, gen))
    for p in taslar:
        cv2.fillConvexPoly(kaplama, p, 255)
    # boş kalan yerler (ince çizgiler, köşeler): küçük düz taşlar
    dolgu = []
    k2 = ts * 0.7
    bos = cv2.erode(255 - kaplama, np.ones((3, 3), np.uint8))
    for y in np.arange(k2 / 2, H, k2):
        for x in np.arange(k2 / 2 + (int(y / k2) % 2) * k2 / 2, W, k2):
            if bos[int(y), int(min(x, W - 1))]:
                dolgu.append(_tas(x, y, _n(x, y, 8) * 0.15, k2 / 2 - 1.2, k2 / 2 - 1.2))
    o = np.empty_like(src); o[:] = DERZ
    for p in dolgu + taslar:
        cx, cy = p.mean(0)
        cx, cy = int(min(max(cx, 0), W - 1)), int(min(max(cy, 0), H - 1))
        ax, ay = round(cx / 4), round(cy / 4)
        r = renk_kaynak[cy, cx] * (1 + _n(ax, ay, 9) * 0.075) + np.array([_n(ax, ay, 10 + q) * 6 for q in range(3)])
        if _h(ax, ay, 14) < 0.035:                                     # ara ara parlak / sırlı taş
            r = r * 1.18 + 12
        cv2.fillConvexPoly(o, p, tuple(float(v) for v in np.clip(r, 0, 255)), lineType=cv2.LINE_AA)
    # cam parıltısı: taş içinde hafif aydınlık leke
    g = cv2.GaussianBlur((o != DERZ).any(2).astype(np.float32), (0, 0), 2.5)
    o = o * (0.9 + 0.1 * g[..., None])
    return o
