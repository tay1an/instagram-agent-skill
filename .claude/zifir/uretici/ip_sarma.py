"""Zifir — Uzak: 'İp sarma' — ceviz tahtada çember çivi; ip çividen çiviye gerilir, eğriler kendiliğinden belirir,
son ip son güçlü vuruşta yerine oturur.
Kullanım: ip_sarma.py out.mp4 [olcek] | ip_sarma.py x "t1,t2" sheet.jpg
"""
import math
import numpy as np, cv2
from tatmin_ortak import olcek, sm, smm, vuruslar, enerji, Sozler, ana, FPS

S = olcek()
W, H = int(1080 * S) // 2 * 2, int(1920 * S) // 2 * 2
T0, SURE = 127.1, 25.0
NF = int(SURE * FPS)
KAPAN = [v for v in vuruslar(T0, T0 + SURE) if v <= T0 + SURE - 2.6][-1] - T0
BAS = 0.5
rng = np.random.default_rng(31)
E = enerji(T0, SURE)
SOZ = Sozler(T0, SURE, y=1680, renk=(240, 230, 214))

N = 150
CX, CY, R = 540, 860, 420
CIVI = [(CX + R * math.cos(2 * math.pi * i / N - math.pi / 2), CY + R * math.sin(2 * math.pi * i / N - math.pi / 2)) for i in range(N)]
KAT = 3                                   # nefroid
IPLER = [(i, (KAT * i) % N) for i in range(N)]
IPLER = [(a, b) for a, b in IPLER if a != b]
NI = len(IPLER)

YY = np.arange(H, dtype=np.float32)[:, None] / S; XX = np.arange(W, dtype=np.float32)[None, :] / S


def tahta():
    r = np.random.default_rng(2)
    n = cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (H // 40 + 2, W // 3 + 2)).astype(np.float32), (0, 0), 1.0), (W, H))
    damar = np.sin(XX * 0.045 + 3.2 * n + 0.8 * np.sin(YY * 0.004)) * 0.5 + 0.5
    ince = cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (H // 2, W // 12 + 1)).astype(np.float32), (0, 0), 0.6), (W, H))
    renk = np.array([58, 36, 24], np.float32) * (0.82 + 0.22 * damar[..., None] + 0.06 * ince[..., None])
    isik = 0.55 + 0.7 * np.exp(-(((XX - 420) / 800) ** 2 + ((YY - 700) / 1000) ** 2))
    return renk * isik[..., None]


ZEMIN = tahta()
IP = np.array([238, 226, 206], np.float32)
IP_SON = np.array([255, 214, 150], np.float32)


def ilerleme(t):
    if t <= BAS:
        return 0.0
    if t >= KAPAN:
        return float(NI)
    u = (t - BAS) / (KAPAN - BAS)
    return NI * (0.7 * u + 0.3 * smm(u))


def civi_ciz(fr):
    m = np.zeros((H, W), np.float32); g = np.zeros((H, W), np.float32); p = np.zeros((H, W), np.float32)
    k = S * 16
    for x, y in CIVI:
        cv2.circle(g, (int((x + 3) * k), int((y + 5) * k)), int(5.5 * k), 1.0, -1, cv2.LINE_AA, 4)
        cv2.circle(m, (int(x * k), int(y * k)), int(4.6 * k), 1.0, -1, cv2.LINE_AA, 4)
        cv2.circle(p, (int((x - 1.4) * k), int((y - 1.6) * k)), int(1.6 * k), 1.0, -1, cv2.LINE_AA, 4)
    g = cv2.GaussianBlur(g, (0, 0), 2.5 * S + 0.3)
    return g, m, p


CG, CM, CP = civi_ciz(None)
TUV = {"n": 0, "img": np.zeros((H, W), np.float32)}


def ip_tuval(n_tam):
    if n_tam < TUV["n"]:
        TUV["n"] = 0; TUV["img"][:] = 0
    for k in range(TUV["n"], n_tam):
        a, b = IPLER[k]
        tmp = np.zeros((H, W), np.float32)
        cv2.line(tmp, tuple(int(v * S * 16) for v in CIVI[a]), tuple(int(v * S * 16) for v in CIVI[b]), 1.0, max(1, int(2.0 * S)), cv2.LINE_AA, 4)
        TUV["img"] += tmp * 0.72
    TUV["n"] = n_tam
    return TUV["img"]


def kare(f):
    t = f / FPS
    e = float(E[min(f, NF - 1)])
    p = ilerleme(t)
    n_tam = int(p)
    ipm = ip_tuval(n_tam).copy()
    # şu an gerilen ip
    bas_nokta = None
    if n_tam < NI:
        a, b = IPLER[n_tam]
        q = smm(p - n_tam)
        ax, ay = CIVI[a]; bx, by = CIVI[b]
        ex, ey = ax + (bx - ax) * q, ay + (by - ay) * q
        tmp = np.zeros((H, W), np.float32)
        cv2.line(tmp, (int(ax * S * 16), int(ay * S * 16)), (int(ex * S * 16), int(ey * S * 16)), 1.0, max(1, int(1.9 * S)), cv2.LINE_AA, 4)
        ipm += tmp * 0.9
        bas_nokta = (ex, ey)
    ipm = np.clip(ipm, 0, 1.6)
    sonra = t - KAPAN
    kap = sm(sonra / 0.4) if sonra >= 0 else 0.0
    fr = ZEMIN.copy()
    # ip gölgesi
    gol = cv2.GaussianBlur(np.roll(np.roll(ipm, int(3 * S), 0), int(2 * S), 1), (0, 0), 1.6 * S + 0.3)
    fr = fr * (1 - np.clip(gol, 0, 1)[..., None] * 0.5)
    # çiviler
    fr = fr * (1 - CG[..., None] * 0.55)
    fr = fr * (1 - CM[..., None]) + CM[..., None] * np.array([120, 116, 112], np.float32) + CP[..., None] * 120
    renk = IP * (1 - kap) + IP_SON * kap
    a_ = np.clip(ipm, 0, 1)[..., None]
    fr = fr * (1 - a_ * 0.85) + a_ * 0.85 * renk * (0.9 + 0.25 * np.clip(ipm - 1, 0, 1)[..., None])
    fr = fr + cv2.GaussianBlur(ipm, (0, 0), 6 * S + 0.5)[..., None] * renk * (0.06 + 0.35 * kap * math.exp(-max(0, sonra) * 0.8))
    if bas_nokta is not None:
        hx, hy = bas_nokta
        r2 = (XX - hx) ** 2 + (YY - hy) ** 2
        fr = fr + (np.exp(-r2 / (2 * 4.0 ** 2)) * 0.9 + np.exp(-r2 / (2 * 18.0 ** 2)) * 0.2)[..., None] * IP_SON
    if 0 <= sonra < 2.5:
        r = np.sqrt((XX - CX) ** 2 + (YY - CY) ** 2)
        fr = fr + (np.exp(-((r - R - 1000 * sonra) / 45) ** 2) * math.exp(-sonra * 1.6) * 0.35)[..., None] * IP_SON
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
