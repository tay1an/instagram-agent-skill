"""Zifir — Uzak: 'Kintsugi' — masada dağılmış kırık bir tabak; parçalar her vuruşta tek tek yerine oturur,
çatlaklara altın akar. Son çatlak son güçlü vuruşta kapanır, sırın üstünden ışık geçer.
Kullanım: kintsugi.py out.mp4 [olcek] | kintsugi.py x "t1,t2" sheet.jpg
"""
import math
import numpy as np, cv2
from tatmin_ortak import olcek, sm, smm, geri_cik, vuruslar, enerji, Sozler, ana, FPS

S = olcek()
W, H = int(1080 * S) // 2 * 2, int(1920 * S) // 2 * 2
T0, SURE = 54.4, 23.4
NF = int(SURE * FPS)
VUR = [v - T0 for v in vuruslar(T0, T0 + SURE)]
KAPAN = [v for v in VUR if v <= SURE - 2.6][-1]
rng = np.random.default_rng(17)
E = enerji(T0, SURE)
SOZ = Sozler(T0, SURE, y=1660, renk=(240, 214, 150))

CX, CY, RAD = 540 * S, 830 * S, 395 * S
BOX = int(RAD * 2 + 40 * S)
OX, OY = int(CX - BOX / 2), int(CY - BOX / 2)
by, bx = np.mgrid[0:BOX, 0:BOX].astype(np.float32)
dx, dy = bx - BOX / 2, by - BOX / 2
rr = np.sqrt(dx * dx + dy * dy)
ICERDE = np.clip((RAD - rr) / 1.2 + 0.5, 0, 1)

# ---- tabak dokusu: koyu lacivert sır, iç halkalar, benekler, sırsız krem kenar
def tabak():
    n = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (BOX // 6 + 1, BOX // 6 + 1)).astype(np.float32), (0, 0), 2), (BOX, BOX))
    ben = (rng.random((BOX, BOX)) < 0.0025).astype(np.float32)
    ben = cv2.GaussianBlur(ben, (0, 0), 0.8 * S + 0.3) * 6
    u = rr / RAD
    sir = np.array([22, 34, 70], np.float32) * (1 + 0.25 * n[..., None]) + np.array([40, 60, 110], np.float32) * np.exp(-((u - 0.0) / 0.55) ** 2)[..., None] * 0.6
    sir = sir + (np.sin(u * 52) * 0.5 + 0.5)[..., None] * 5 * (u < 0.62)[..., None]
    sir = sir + np.clip(ben, 0, 1)[..., None] * np.array([200, 210, 230], np.float32) * 0.35
    kenar = np.array([206, 192, 168], np.float32) * (0.92 + 0.06 * n[..., None])
    k = sm(0) * 0 + np.clip((u - 0.86) / 0.025, 0, 1)[..., None]
    img = sir * (1 - k) + kenar * k
    # ışık: sol üstten, kenarda parlak hat
    isik = 0.85 + 0.3 * np.clip((-dx - dy) / (RAD * 2.2), -0.5, 0.5)
    img = img * isik[..., None]
    img = img + np.exp(-((u - 0.86) / 0.012) ** 2)[..., None] * 40 + np.exp(-((u - 0.985) / 0.01) ** 2)[..., None] * 30
    return img


TABAK = tabak()

# ---- parçalar: gürültüyle pürüzlendirilmiş Voronoi
NP = len([v for v in VUR if 0.9 <= v <= KAPAN - 1.15])
tohum = []
while len(tohum) < NP:
    p = rng.uniform(-1, 1, 2)
    if np.hypot(*p) < 0.97:
        tohum.append(p)
tohum = np.array(tohum) * RAD
for _ in range(6):   # Lloyd
    ornek = rng.uniform(-1, 1, (20000, 2)); ornek = ornek[np.hypot(ornek[:, 0], ornek[:, 1]) < 1] * RAD
    en = np.argmin(((ornek[:, None, :] - tohum[None]) ** 2).sum(-1), 1)
    tohum = np.array([ornek[en == i].mean(0) if (en == i).any() else tohum[i] for i in range(NP)])
bozx = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (BOX // 8, BOX // 8)).astype(np.float32), (0, 0), 1.0), (BOX, BOX)) * 9 * S
bozy = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (BOX // 8, BOX // 8)).astype(np.float32), (0, 0), 1.0), (BOX, BOX)) * 9 * S
qx, qy = dx + bozx, dy + bozy
uz = np.stack([(qx - tx) ** 2 + (qy - ty) ** 2 for tx, ty in tohum], 0)
ETIKET = np.argmin(uz, 0)
ETIKET[ICERDE < 0.5] = -1

# her parça: kırpılmış RGBA, ağırlık merkezi, dağınık başlangıç pozu, yerine oturma zamanı
aci_sira = np.argsort(np.arctan2(tohum[:, 1], tohum[:, 0]) + 0.0)
ZAMAN = {}
ozel = [v for v in VUR if 0.9 <= v <= KAPAN - 1.15]
merkez_mesafe = np.hypot(tohum[:, 0], tohum[:, 1])
sira = sorted(range(NP), key=lambda i: (math.atan2(tohum[i, 1], tohum[i, 0]) + 2.2) % (2 * math.pi))
for k, i in enumerate(sira):
    ZAMAN[i] = ozel[k]
PARCA = []
for i in range(NP):
    m = (ETIKET == i).astype(np.float32)
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    pad = int(6 * S) + 2
    y0, x0 = max(0, y0 - pad), max(0, x0 - pad); y1, x1 = min(BOX, y1 + pad), min(BOX, x1 + pad)
    a = cv2.GaussianBlur(m[y0:y1, x0:x1], (0, 0), 0.7 * S + 0.2)
    a = np.clip((a - 0.5) * 2.2 + 0.5, 0, 1) * ICERDE[y0:y1, x0:x1]
    rgb = TABAK[y0:y1, x0:x1].copy()
    # kenar parlaklığı/kalınlık
    ic = cv2.erode(a, np.ones((3, 3), np.uint8), iterations=max(1, int(2 * S)))
    kenar = np.clip(a - ic, 0, 1)
    rgb = rgb * (1 - kenar[..., None] * 0.45) + kenar[..., None] * np.array([150, 140, 125], np.float32) * 0.45
    cx_, cy_ = xs.mean(), ys.mean()
    yon = np.array([cx_ - BOX / 2, cy_ - BOX / 2]); n = np.linalg.norm(yon)
    yon = yon / n if n > 20 * S else rng.normal(0, 1, 2); yon /= np.linalg.norm(yon)
    uzak = rng.uniform(45, 105) * S
    bas = (yon[0] * uzak + rng.normal(0, 10) * S, yon[1] * uzak + rng.normal(0, 10) * S, rng.uniform(-24, 24))
    PARCA.append(dict(rgb=rgb, a=a, x0=x0, y0=y0, c=(cx_ - x0, cy_ - y0), bas=bas, t=ZAMAN[i]))

# ---- çatlak çiftleri ve akış koordinatı
cift = {}
L = ETIKET
for (a, b) in ((L[:, :-1], L[:, 1:]), (L[:-1, :], L[1:, :])):
    pass
sag = (L[:, :-1] != L[:, 1:]) & (L[:, :-1] >= 0) & (L[:, 1:] >= 0)
alt = (L[:-1, :] != L[1:, :]) & (L[:-1, :] >= 0) & (L[1:, :] >= 0)
ys, xs = np.nonzero(sag)
pa, pb = L[ys, xs], L[ys, xs + 1]
ys2, xs2 = np.nonzero(alt)
pa = np.r_[pa, L[ys2, xs2]]; pb = np.r_[pb, L[ys2 + 1, xs2]]
YS = np.r_[ys, ys2]; XS = np.r_[xs, xs2]
anah = np.minimum(pa, pb) * 1000 + np.maximum(pa, pb)
CATLAK = []
for k in np.unique(anah):
    sec = anah == k
    if sec.sum() < 6:
        continue
    yy_, xx_ = YS[sec].astype(np.float32), XS[sec].astype(np.float32)
    v = np.c_[xx_ - xx_.mean(), yy_ - yy_.mean()]
    _, _, vt = np.linalg.svd(v, full_matrices=False)
    proj = v @ vt[0]
    if rng.random() < 0.5:
        proj = -proj
    proj = (proj - proj.min()) / (np.ptp(proj) + 1e-6)
    i, j = int(k // 1000), int(k % 1000)
    t_ = max(ZAMAN[i], ZAMAN[j]) + 0.12
    CATLAK.append((yy_.astype(np.int32), xx_.astype(np.int32), proj, t_, 1.05))
# son çatlak tam KAPAN'da bitsin
son = max(c[3] for c in CATLAK)
CATLAK = [(a, b, p, t_ * 1.0, (KAPAN - t_) if abs(t_ - son) < 1e-6 else d) for a, b, p, t_, d in CATLAK]

# ---- zemin
YY = np.arange(H, dtype=np.float32)[:, None] / S; XX = np.arange(W, dtype=np.float32)[None, :] / S
tah = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (H // 3 + 1, W // 3 + 1)).astype(np.float32), (0, 0), 0.8), (W, H))
lif = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 40 + 1)).astype(np.float32), (0, 0), (0.6)), (W, H))
ZEMIN = (np.array([30, 25, 22], np.float32) * (1 + 0.08 * tah[..., None] + 0.06 * lif[..., None])
         * (0.55 + 0.75 * np.exp(-(((XX - 420) / 820) ** 2 + ((YY - 640) / 1000) ** 2)))[..., None])
ALTIN = np.array([236, 178, 72], np.float32)
ALTIN_P = np.array([255, 236, 170], np.float32)


def poz(pr, t):
    if t >= pr["t"]:
        return 0.0, 0.0, 0.0, 1.0
    ucus = 0.55
    q = (t - (pr["t"] - ucus)) / ucus
    if q <= 0:
        # dağınıkken çok hafif nefes
        return pr["bas"][0], pr["bas"][1], pr["bas"][2], 0.0
    g = geri_cik(q, 1.2)
    return pr["bas"][0] * (1 - g), pr["bas"][1] * (1 - g), pr["bas"][2] * (1 - g), 0.0


def kare(f):
    t = f / FPS
    e = float(E[min(f, NF - 1)])
    fr = ZEMIN.copy()
    kat = np.zeros((BOX + 400, BOX + 400, 3), np.float32)   # tabak alanı + taşma payı
    alfa = np.zeros((BOX + 400, BOX + 400), np.float32)
    golge = np.zeros((BOX + 400, BOX + 400), np.float32)
    PAD = 200
    tik = 0.0
    for pr in PARCA:
        ddx, ddy, rot, yer = poz(pr, t)
        h_, w_ = pr["a"].shape
        cxp, cyp = pr["c"]
        M = cv2.getRotationMatrix2D((cxp, cyp), rot, 1.0)
        M[0, 2] += pr["x0"] + PAD + ddx; M[1, 2] += pr["y0"] + PAD + ddy
        a = cv2.warpAffine(pr["a"], M, (BOX + 2 * PAD, BOX + 2 * PAD), flags=cv2.INTER_LINEAR)
        c = cv2.warpAffine(pr["rgb"], M, (BOX + 2 * PAD, BOX + 2 * PAD), flags=cv2.INTER_LINEAR)
        yuk = 0.0 if yer else (1.0 if t < pr["t"] - 0.55 else 1.0 + 0.6 * math.sin(math.pi * min(1, (t - pr["t"] + 0.55) / 0.55)))
        Mg = M.copy(); Mg[0, 2] += (6 + 10 * yuk) * S; Mg[1, 2] += (10 + 16 * yuk) * S
        golge = np.maximum(golge, cv2.warpAffine(pr["a"], Mg, (BOX + 2 * PAD, BOX + 2 * PAD)) * (0.55 if yer else 0.7))
        kat = kat * (1 - a[..., None]) + c * a[..., None]
        alfa = np.maximum(alfa, a)
        dt_ = t - pr["t"]
        if 0 <= dt_ < 0.3:
            tik = max(tik, 1 - dt_ / 0.3)
    golge = cv2.GaussianBlur(golge, (0, 0), 9 * S + 0.5)
    # altın çatlaklar
    alt_ = np.zeros((BOX, BOX), np.float32)
    for ys_, xs_, pj, t0_, d_ in CATLAK:
        if t < t0_:
            continue
        ilerle = smm((t - t0_) / d_)
        sec = pj <= ilerle
        alt_[ys_[sec], xs_[sec]] = 1.0
    if alt_.any():
        k = max(3, int(5 * S) | 1)
        alt_ = cv2.dilate(alt_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        alt_ = cv2.GaussianBlur(alt_, (0, 0), 0.8 * S + 0.3) * ICERDE
    # birleştir: bölge
    y0, x0 = OY - PAD, OX - PAD
    sy0, sx0 = max(0, -y0), max(0, -x0)
    dy0, dx0 = max(0, y0), max(0, x0)
    hh = min(H - dy0, BOX + 2 * PAD - sy0); ww = min(W - dx0, BOX + 2 * PAD - sx0)
    bol = fr[dy0:dy0 + hh, dx0:dx0 + ww]
    g = golge[sy0:sy0 + hh, sx0:sx0 + ww][..., None]
    bol = bol * (1 - g * 0.75)
    a = alfa[sy0:sy0 + hh, sx0:sx0 + ww][..., None]
    bol = bol * (1 - a) + kat[sy0:sy0 + hh, sx0:sx0 + ww] * a
    fr[dy0:dy0 + hh, dx0:dx0 + ww] = bol
    # altını yerleştir
    if alt_.any():
        ga = np.zeros((H, W), np.float32)
        gy0, gx0 = max(0, OY), max(0, OX)
        ga[gy0:gy0 + BOX - (gy0 - OY), gx0:gx0 + BOX - (gx0 - OX)] = alt_[gy0 - OY:, gx0 - OX:][:H - gy0, :W - gx0]
        par = 0.85 + 0.15 * e
        parilti = 0.5 + 0.5 * np.sin(XX * 0.05 + YY * 0.04 - t * 3)
        renk = ALTIN * (0.8 + 0.25 * parilti[..., None]) * par
        fr = fr * (1 - ga[..., None]) + renk * ga[..., None]
        fr = fr + cv2.GaussianBlur(ga, (0, 0), 6 * S + 0.5)[..., None] * ALTIN * 0.35
    # oturma anı: hafif ışık
    if tik > 0:
        fr = fr * (1 + 0.03 * tik)
    # kapanış: sırın üstünden geçen ışık
    sonra = t - KAPAN
    if sonra >= 0:
        bant = (XX - CX / S) * 0.7 + (YY - CY / S) * 0.7
        konum = -700 + 1400 * smm(sonra / 1.8)
        isik = np.exp(-((bant - konum) / 90) ** 2) * 0.35 * sm(sonra / 0.2)
        maske = np.zeros((H, W), np.float32)
        r_ = np.sqrt((XX * S - CX) ** 2 + (YY * S - CY) ** 2)
        maske = (r_ < RAD).astype(np.float32)
        fr = fr + (isik * maske)[..., None] * ALTIN_P
        fr = fr + (np.exp(-((r_ / S - RAD / S - 30 - 900 * sonra) / 50) ** 2) * math.exp(-sonra * 2) * 0.25)[..., None] * ALTIN_P
    fr = SOZ.ciz(fr, t, S)
    vin = (1 - 0.5 * np.clip(((XX - 540) / 860) ** 2 + ((YY - 900) / 1250) ** 2, 0, 1))[..., None]
    fr = fr * vin
    if t < 0.25:
        fr *= t / 0.25
    if t > SURE - 1.0:
        fr *= max(0, (SURE - t) / 1.0)
    return np.clip(fr + rng.normal(0, 1.8, (H, W, 1)), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    ana(T0, SURE, kare, W, H)
