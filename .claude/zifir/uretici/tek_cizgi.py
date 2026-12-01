"""Zifir — Uzak: 'Tek çizgi' — bir ışık çizgisi hiç kalkmadan döner; uçları son güçlü vuruşta birleşir, desen kapanır.
Kullanım: tek_cizgi.py out.mp4 [olcek] | tek_cizgi.py x "t1,t2" sheet.jpg
"""
import math
import numpy as np, cv2
from tatmin_ortak import olcek, sm, smm, vuruslar, enerji, Sozler, ana, FPS

S = olcek()
W, H = int(1080 * S) // 2 * 2, int(1920 * S) // 2 * 2
T0, SURE = 20.2, 23.6
NF = int(SURE * FPS)
KAPAN = [v for v in vuruslar(T0, T0 + SURE) if v <= T0 + SURE - 2.4][-1] - T0   # desen bu vuruşta kapanır
BAS = 0.25
rng = np.random.default_rng(3)
E = enerji(T0, SURE)
SOZ = Sozler(T0, SURE, y=1650)

# hipotrokoid: R=11, r=4 → 11 yapraklı, 8π'de kapanır
R_, r_, d_ = 11.0, 4.0, 6.2
TS = np.linspace(0, 8 * math.pi, 9000)
X = (R_ - r_) * np.cos(TS) + d_ * np.cos((R_ - r_) / r_ * TS)
Y = (R_ - r_) * np.sin(TS) - d_ * np.sin((R_ - r_) / r_ * TS)
K = 410 / np.max(np.hypot(X, Y))
CX, CY = 540, 840
PX, PY = CX + X * K, CY + Y * K
# yay uzunluğuna göre eşit hız
L = np.r_[0, np.cumsum(np.hypot(np.diff(PX), np.diff(PY)))]
L /= L[-1]

YY = np.arange(H, dtype=np.float32)[:, None] / S; XX = np.arange(W, dtype=np.float32)[None, :] / S
ZEMIN = (np.array([9, 10, 16], np.float32) + (np.exp(-(((XX - CX) / 700) ** 2 + ((YY - CY) / 800) ** 2)))[..., None] * np.array([16, 15, 20], np.float32))
DOKU = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8)[..., None] * 2.2
ALTIN = np.array([255, 196, 118], np.float32)
SICAK_B = np.array([255, 238, 210], np.float32)
DERIN = np.array([92, 120, 210], np.float32)


def ilerleme(t):
    """0→1: başta yavaş başlar, sabit akar, son 1,6 sn'de yavaşlayarak tam kapanır."""
    if t <= BAS:
        return 0.0
    if t >= KAPAN:
        return 1.0
    u = (t - BAS) / (KAPAN - BAS)
    son = 0.88
    if u < 0.06:
        return 0.03 * (u / 0.06) ** 2
    if u < son:
        return 0.03 + (u - 0.06) / (son - 0.06) * (0.955 - 0.03)
    q = (u - son) / (1 - son)
    return 0.955 + 0.045 * (1 - (1 - q) ** 3)


def kare(f):
    t = f / FPS
    e = float(E[min(f, NF - 1)])
    p = ilerleme(t)
    n = max(2, int(np.searchsorted(L, p)))
    sonra = t - KAPAN
    don = 0.0 if sonra < 0 else 6 * sm(sonra / 4) * math.pi / 180   # kapanınca yavaşça döner
    cx, cy = CX, CY
    px = (PX[:n] - cx) * math.cos(don) - (PY[:n] - cy) * math.sin(don) + cx
    py = (PX[:n] - cx) * math.sin(don) + (PY[:n] - cy) * math.cos(don) + cy
    m = np.zeros((H, W), np.float32); yeni = np.zeros((H, W), np.float32)
    # eski çizgi sönük, son kısım parlak; parçalara bölüp yoğunluk ver
    parca = 80
    for i in range(0, n - 1, max(1, n // parca)):
        j = min(n, i + max(1, n // parca) + 1)
        yas = (n - j) / 9000
        a = 0.42 + 0.58 * math.exp(-yas * 14)
        hedef = yeni if (n - j) < 700 else m
        cv2.polylines(hedef, [np.round(np.c_[px[i:j], py[i:j]] * S * 4).astype(np.int32)], False, a, max(1, int(2.6 * S)), cv2.LINE_AA, 2)
    kap = sm(sonra / 0.5) if sonra >= 0 else 0.0
    toplam = np.maximum(m, yeni)
    hale = cv2.GaussianBlur(toplam, (0, 0), 5 * S + 0.5) * 0.9 + cv2.GaussianBlur(toplam, (0, 0), 22 * S + 1) * 0.5
    renk = DERIN * (1 - p) + ALTIN * p
    renk = renk * (1 - kap) + SICAK_B * kap
    fr = ZEMIN + DOKU
    fr = fr + hale[..., None] * renk * (0.55 + 0.25 * e + 0.6 * kap * math.exp(-max(0, sonra) * 0.7))
    fr = fr * (1 - toplam[..., None] * 0.9) + toplam[..., None] * (renk * 0.6 + SICAK_B * 0.4)
    fr = fr + yeni[..., None] * ALTIN * 0.4 * (1 - kap)
    # kalem ucu
    if p < 1:
        hx, hy = px[-1] * S, py[-1] * S
        r2 = (XX * S - hx) ** 2 + (YY * S - hy) ** 2
        fr = fr + (np.exp(-r2 / (2 * (5 * S + 0.5) ** 2)) * 1.6 + np.exp(-r2 / (2 * (26 * S + 1) ** 2)) * 0.35)[..., None] * SICAK_B
    # kapanış anı: ışık halkası
    if 0 <= sonra < 2.5:
        r = np.sqrt((XX - PX[0]) ** 2 + (YY - PY[0]) ** 2)
        fr = fr + (np.exp(-((r - 1100 * sonra) / 40) ** 2) * math.exp(-sonra * 1.6) * 0.5)[..., None] * SICAK_B
        fr = fr + (np.exp(-(r / 18) ** 2) * math.exp(-sonra * 3) * 2.0)[..., None] * SICAK_B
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
