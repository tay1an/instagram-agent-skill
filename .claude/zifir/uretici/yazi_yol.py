"""El yazısı metni, kalemin izleyeceği sıralı çizgilere çevirir (iskelet + yol izleme).
yollar(metin, boyut) -> [(N,2) float dizileri], soldan sağa yazım sırasında; genişlik, yükseklik.
"""
import os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

BURA = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(BURA, "fonts", "Caveat[wght].ttf")


def _font(boyut, agirlik=600):
    f = ImageFont.truetype(FONT, boyut)
    try:
        f.set_variation_by_axes([agirlik])
    except Exception:
        pass
    return f


def maske(metin, boyut, agirlik=600):
    f = _font(boyut, agirlik)
    x0, y0, x1, y1 = f.getbbox(metin)
    w, h = x1 - x0 + 40, y1 - y0 + 40
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((20 - x0, 20 - y0), metin, font=f, fill=255)
    return (np.array(im) > 127).astype(np.uint8)


def incelt(m):
    """Zhang-Suen inceltme."""
    m = m.copy().astype(np.uint8)
    while True:
        degisti = False
        for adim in (0, 1):
            p = np.pad(m, 1)
            P2, P3, P4 = p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:]
            P5, P6, P7 = p[2:, 2:], p[2:, 1:-1], p[2:, :-2]
            P8, P9 = p[1:-1, :-2], p[:-2, :-2]
            n = [P2, P3, P4, P5, P6, P7, P8, P9]
            B = sum(x.astype(np.int32) for x in n)
            A = sum(((n[i] == 0) & (n[(i + 1) % 8] == 1)).astype(np.int32) for i in range(8))
            if adim == 0:
                c = (P2 * P4 * P6 == 0) & (P4 * P6 * P8 == 0)
            else:
                c = (P2 * P4 * P8 == 0) & (P2 * P6 * P8 == 0)
            sil = (m == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if sil.any():
                m[sil] = 0; degisti = True
        if not degisti:
            return m


KOMSU = [(-1, 0), (0, 1), (1, 0), (0, -1), (-1, 1), (1, 1), (1, -1), (-1, -1)]


def yollar(metin, boyut=150, agirlik=600, min_uz=1):
    m = maske(metin, boyut, agirlik)
    sk = incelt(m)
    pts = set(zip(*np.nonzero(sk)))
    _, etiket, ist, _ = cv2.connectedComponentsWithStats(sk, connectivity=8)
    def komsular(p):
        return [(p[0] + a, p[1] + b) for a, b in KOMSU if (p[0] + a, p[1] + b) in pts]
    sonuc = []
    while pts:
        # en soldaki uç noktadan başla (uç yoksa en soldaki nokta)
        uclar = [p for p in pts if len(komsular(p)) <= 1]
        aday = uclar if uclar else list(pts)
        bas = min(aday, key=lambda p: (p[1], p[0]))
        yol = [bas]; pts.discard(bas); cur = bas
        while True:
            k = komsular(cur)
            if not k:
                break
            # düz devam etmeyi tercih et
            if len(yol) >= 3:
                dy, dx = cur[0] - yol[-3][0], cur[1] - yol[-3][1]
                k.sort(key=lambda q: -((q[0] - cur[0]) * dy + (q[1] - cur[1]) * dx))
            cur = k[0]; yol.append(cur); pts.discard(cur)
        if len(yol) < 6:
            if ist[etiket[bas], cv2.CC_STAT_AREA] > 12:
                continue           # gövdeye bağlı kısa çıkıntı: at
            c = np.mean(yol, axis=0); r = max(2.0, boyut * 0.025)   # ayrı nokta (i, ü, ş)
            yol = [(c[0] - r * 0.3, c[1] - r), (c[0], c[1]), (c[0] + r * 0.3, c[1] + r)]
        if len(yol) >= min_uz and (len(yol) == 3 or len(yol) >= 6):
            sonuc.append(np.array([(x, y) for y, x in yol], np.float32))
    # yazım sırası: başlangıç x'ine göre, ama yakın olanlar ardışık
    sonuc.sort(key=lambda a: a[:, 0].min())
    # yumuşat
    yum = []
    for a in sonuc:
        if len(a) > 5:
            k = np.ones(5) / 5
            a = np.c_[np.convolve(np.pad(a[:, 0], 2, mode="edge"), k, "valid"), np.convolve(np.pad(a[:, 1], 2, mode="edge"), k, "valid")]
        yum.append(a.astype(np.float32))
    return yum, m.shape[1], m.shape[0]


def kalinlik(boyut=150, agirlik=600):
    m = maske("o", boyut, agirlik)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    return float(d.max() * 2)


if __name__ == "__main__":
    import sys
    y, w, h = yollar(sys.argv[1] if len(sys.argv) > 1 else "Elindeki kalbi yerine koysana")
    im = np.zeros((h, w, 3), np.uint8)
    for i, a in enumerate(y):
        c = tuple(int(v) for v in np.random.default_rng(i).integers(80, 255, 3))
        cv2.polylines(im, [a.astype(np.int32)], False, c, 2)
    cv2.imwrite(sys.argv[2] if len(sys.argv) > 2 else "/tmp/yol.png", im)
    print(len(y), w, h, kalinlik())
