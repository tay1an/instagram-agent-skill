"""Zifir — Uzak: 'Mozaik' — cam taşlar merkezden dışa sarmal çizerek yukarıdan düşüp yerine oturur; ne olduğu
sonda anlaşılan soyut ebru deseni tamamlanır. Son taş 2. nakaratın ilk vuruşunda oturur.
Kullanım: mozaik.py out.mp4 [olcek] | mozaik.py x "t1,t2" sheet.jpg
"""
import math
import numpy as np, cv2
from tatmin_ortak import olcek, sm, smm, geri_cik, vuruslar, enerji, Sozler, ana, FPS

S = olcek()
W, H = int(1080 * S) // 2 * 2, int(1920 * S) // 2 * 2
T0 = 102.9
KAPAN = min(vuruslar(123.0, 124.0), key=lambda v: abs(v - 123.59)) - T0
SURE = KAPAN + 2.9
NF = int(SURE * FPS)
rng = np.random.default_rng(23)
E = enerji(T0, SURE)
SOZ = Sozler(T0, SURE, y=1700, renk=(236, 226, 206))

# ızgara
TS = 30                     # taş + derz (1080 ölçeğinde)
NX, NY = 34, 46
X0 = 540 - NX * TS / 2; Y0 = 900 - NY * TS / 2 - 40
# soyut ebru deseni (alan-bükülmüş gürültü)
def ebru(n):
    yy, xx = np.mgrid[0:n[1], 0:n[0]].astype(np.float32)
    u, v = xx / n[0], yy / n[1]
    def gur(s, sd):
        r = np.random.default_rng(sd)
        g = cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (s, s)).astype(np.float32), (0, 0), 1.2), (n[0], n[1]), interpolation=cv2.INTER_CUBIC)
        return g
    a = gur(6, 1); b = gur(6, 2)
    wu = u + 0.28 * a; wv = v + 0.28 * b
    px, py = (wu - 0.5) * n[0] / n[1], wv - 0.5
    r = np.sqrt(px * px + py * py); th = np.arctan2(py, px)
    f = np.sin(3 * th + r * 16 + 1.2 * gur(5, 3)) * 0.5 + 0.5          # üç kollu sarmal
    g2 = np.clip(1 - r * 1.6, 0, 1)
    pal = [np.array(c, np.float32) for c in ([18, 36, 78], [40, 96, 140], [214, 196, 160], [196, 112, 52], [96, 34, 40])]
    x = np.clip(f * 0.75 + g2 * 0.25, 0, 0.999) * (len(pal) - 1)
    i = x.astype(int); fr = (x - i)[..., None]
    P = np.stack(pal)
    return P[i] * (1 - fr) + P[np.minimum(i + 1, len(pal) - 1)] * fr


RENK = ebru((NX, NY))
# taşların yerleşme sırası: merkezden dışa sarmal
cy_, cx_ = (NY - 1) / 2, (NX - 1) / 2
jj, ii = np.mgrid[0:NY, 0:NX]
rn = np.hypot((ii - cx_) / NX, (jj - cy_) / NY)
an = (np.arctan2(jj - cy_, ii - cx_) / (2 * math.pi)) % 1
anahtar = rn * 9 + an * 1.0 + rng.uniform(0, 0.35, rn.shape)
sira = np.argsort(anahtar.ravel())
N = NX * NY
BAS = 0.35
ZAMAN = np.zeros(N)
for k, idx in enumerate(sira):
    ZAMAN[idx] = BAS + (KAPAN - BAS) * (k / (N - 1)) ** 0.82
TASLAR = []
for idx in range(N):
    j, i = divmod(idx, NX)
    cx = X0 + (i + 0.5) * TS + rng.uniform(-1.2, 1.2); cy = Y0 + (j + 0.5) * TS + rng.uniform(-1.2, 1.2)
    TASLAR.append((ZAMAN[idx], cx, cy, rng.uniform(-3, 3), RENK[j, i] * rng.uniform(0.9, 1.1), rng.uniform(-30, 30)))
TASLAR.sort(key=lambda a: a[0])
ZSIRA = np.array([a[0] for a in TASLAR])

YY = np.arange(H, dtype=np.float32)[:, None] / S; XX = np.arange(W, dtype=np.float32)[None, :] / S
DERZ = np.array([34, 32, 30], np.float32)
zem = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 0.7), (W, H))
ZEMIN = (np.array([22, 21, 22], np.float32) * (1 + 0.1 * zem[..., None])
         * (0.6 + 0.6 * np.exp(-(((XX - 540) / 760) ** 2 + ((YY - 860) / 1000) ** 2)))[..., None])
# yuva: taşların oturacağı alan biraz daha koyu derz
yuva = ((XX > X0 - 4) & (XX < X0 + NX * TS + 4) & (YY > Y0 - 4) & (YY < Y0 + NY * TS + 4)).astype(np.float32)
ZEMIN = ZEMIN * (1 - yuva[..., None] * 0.25)


def tas_ciz(img, cx, cy, boy, rot, renk, alfa):
    """Cam taş: gövde, sol üst parlaklık, alt sağ koyu kenar."""
    k = S * 16
    r = math.radians(rot)
    def kose(h):
        pts = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, y = sx * h, sy * h
            pts.append((cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)))
        return np.round(np.array(pts) * k).astype(np.int32)
    h = boy / 2
    c = renk * alfa
    cv2.fillConvexPoly(img, kose(h), tuple(float(v) for v in renk * 0.62), cv2.LINE_AA, 4)
    cv2.fillConvexPoly(img, kose(h * 0.84), tuple(float(v) for v in renk), cv2.LINE_AA, 4)
    # parlaklık
    pts = kose(h * 0.84)
    tri = np.array([pts[0], pts[1], pts[3]])
    hl = np.minimum(255, renk * 1.25 + 22)
    cv2.fillConvexPoly(img, np.array([pts[0], (pts[0] * 0.55 + pts[1] * 0.45).astype(np.int32), (pts[0] * 0.55 + pts[3] * 0.45).astype(np.int32)]),
                       tuple(float(v) for v in hl), cv2.LINE_AA, 4)


TUVAL = {"f": -1, "img": None}


def tuval(f):
    """Yerine oturmuş taşlar birikimli çizilir."""
    if TUVAL["img"] is None:
        TUVAL["img"] = ZEMIN.copy(); TUVAL["n"] = 0
    t = f / FPS
    n = int(np.searchsorted(ZSIRA, t, side="right"))
    if n < TUVAL["n"]:
        TUVAL["img"] = ZEMIN.copy(); TUVAL["n"] = 0
    for k in range(TUVAL["n"], n):
        z, cx, cy, rot, renk, _ = TASLAR[k]
        tas_ciz(TUVAL["img"], cx, cy, TS - 3.2, rot, renk, 1.0)
    TUVAL["n"] = n
    return TUVAL["img"]


def kare(f):
    t = f / FPS
    e = float(E[min(f, NF - 1)])
    fr = tuval(f).copy()
    # düşen taşlar (son 0.45 sn'deki)
    DUS = 0.45
    a0 = int(np.searchsorted(ZSIRA, t, side="right")); a1 = int(np.searchsorted(ZSIRA, t + DUS, side="right"))
    golge = np.zeros((H, W), np.float32)
    ust = np.zeros((H, W, 3), np.float32); ust_a = np.zeros((H, W), np.float32)
    for k in range(a0, a1):
        z, cx, cy, rot, renk, rot0 = TASLAR[k]
        q = 1 - (z - t) / DUS            # 0 → 1
        g = smm(q)
        boy = (TS - 3.2) * (1.9 - 0.9 * g)
        al = sm(q / 0.35)
        oy = -90 * (1 - g) ** 2
        r = rot + rot0 * (1 - g)
        m = np.zeros((H, W), np.float32)
        tas_ciz(ust, cx, cy + oy, boy, r, renk, 1.0)
        cv2.fillConvexPoly(m, np.round(np.array([(cx - boy / 2, cy + oy - boy / 2), (cx + boy / 2, cy + oy - boy / 2),
                                                 (cx + boy / 2, cy + oy + boy / 2), (cx - boy / 2, cy + oy + boy / 2)]) * S * 16).astype(np.int32), al, cv2.LINE_AA, 4)
        ust_a = np.maximum(ust_a, m)
        sh = (1 - g) * 26 + 3
        cv2.circle(golge, (int((cx + sh * 0.4) * S * 16), int((cy + sh) * S * 16)), int(boy * 0.6 * S * 16), 0.5 * al, -1, cv2.LINE_AA, 4)
    if a1 > a0:
        golge = cv2.GaussianBlur(golge, (0, 0), 6 * S + 0.5)
        fr = fr * (1 - golge[..., None] * 0.6)
        fr = fr * (1 - ust_a[..., None]) + ust * ust_a[..., None]
    # son anda tamamlanma: desenin üstünden ışık geçer
    sonra = t - KAPAN
    if sonra >= 0:
        bant = (XX - 540) * 0.6 + (YY - 900) * 0.8
        konum = -1000 + 2000 * smm(sonra / 1.6)
        isik = np.exp(-((bant - konum) / 120) ** 2) * 0.28 * yuva
        fr = fr + isik[..., None] * np.array([255, 244, 220], np.float32)
        fr = fr * (1 + 0.06 * math.exp(-sonra * 2.5))
    fr = SOZ.ciz(fr, t, S)
    vin = (1 - 0.45 * np.clip(((XX - 540) / 860) ** 2 + ((YY - 900) / 1250) ** 2, 0, 1))[..., None]
    fr = fr * vin
    if t < 0.25:
        fr *= t / 0.25
    if t > SURE - 1.0:
        fr *= max(0, (SURE - t) / 1.0)
    return np.clip(fr + rng.normal(0, 1.6, (H, W, 1)), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    ana(T0, SURE, kare, W, H)
