"""Zifir — Uzak: 'Kendi şekli' — sözsüz soyut animasyon. Sıcak yuvarlak küre, soğuk köşeli elmasa benzemeye
çalıştıkça solar; kendisi olmaya karar verince (nakarat) yeniden ışıldar.
Kullanım: kendi_sekli.py out.mp4 | kendi_sekli.py x "t1,t2" sheet.jpg
"""
import math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

BURA = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
SES = os.path.join(BURA, "uzak.m4a")
T0, SURE = 22.8, 30.0
NF = int(SURE * FPS)
DONUS = 21.0          # nakarat: kendisi olmaya karar
rng = np.random.default_rng(9)

ZEMIN1 = np.array([10, 11, 20], np.float32)
ZEMIN2 = np.array([22, 18, 26], np.float32)
AMBER = np.array([255, 170, 82], np.float32)
AMBER_IC = np.array([255, 236, 190], np.float32)
GRI = np.array([118, 120, 128], np.float32)
CELIK = np.array([150, 176, 214], np.float32)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T0), "-t", str(SURE), "-i", SES, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
rms = np.array([np.sqrt(np.mean(pcm[int(i / FPS * 16000):int((i + 1) / FPS * 16000)] ** 2) + 1e-9) for i in range(NF)])
rms = cv2.GaussianBlur((rms / rms.max()).reshape(-1, 1), (1, 7), 0).ravel()


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def elmas_r(th, R, uzun=1.55):
    """Dikey uzatılmış elmasın kutupsal yarıçapı (merkezden kenara)."""
    c, s = np.cos(th), np.sin(th) / uzun
    return R / (np.abs(c) + np.abs(s)) * np.sqrt(c * c + s * s * uzun * uzun) / np.sqrt(c * c + s * s * uzun * uzun) * (1 / np.sqrt((c / 1) ** 2 + (s) ** 2)) ** 0


def sekil_maske(cx, cy, R, benzer, titre, t):
    """benzer: 0 yuvarlak → 1 elmas. titre: kenar dalgalanması."""
    dx, dy = xx - cx, yy - cy
    th = np.arctan2(dy, dx); r = np.sqrt(dx * dx + dy * dy)
    yuvarlak = R * (1 + 0.035 * np.sin(th * 3 + t * 2.4) + titre * 0.05 * np.sin(th * 9 - t * 9))
    c, s = np.abs(np.cos(th)), np.abs(np.sin(th))
    uzun = 1.55
    el = R * 1.05 / (c + s / uzun)          # elmas: |x| + |y|/uzun = R
    hedef = yuvarlak * (1 - benzer) + el * benzer
    return np.clip((hedef - r) / 3.0 + 0.5, 0, 1), r / np.maximum(hedef, 1)


# hareket ve durum (zaman → konum, benzerlik, enerji)
def durum(t):
    ex, ey = 760, 900            # elmasın yeri
    if t < 2.6:                  # kıvılcımlarla giriş: soldan alttan yay çizerek
        k = ease(t / 2.6)
        cx = -200 + (300 + 200) * k; cy = 1300 - 460 * math.sin(k * math.pi * 0.9)
        return cx, cy, 0.0, 1.0, 0.0
    if t < 7.6:                  # elmasın etrafında merakla döner
        g = t - 2.6
        a = math.pi + g * 0.9
        cx = ex + 470 * math.cos(a); cy = ey + 470 * math.sin(a)
        return cx, cy, 0.0, 1.0, 0.0
    if t < 16.5:                 # ona benzemeye çalışır: dalgalar halinde dener, her seferinde solar
        g = t - 7.6
        hedef = min(1.0, g / 8.0)
        deneme = 0.75 * hedef + 0.25 * hedef * (0.5 + 0.5 * math.sin(g * 2.2))   # gerilip geri çekilir
        cx = 300 + 6 * math.sin(g * 3); cy = 900
        enerji = 1.0 - 0.82 * hedef
        return cx, cy, deneme, enerji, 0.25 * hedef
    if t < DONUS:                # neredeyse aynı, donuk; içte küçük kıvılcım
        g = t - 16.5
        return 300, 900, 0.97, 0.16 - 0.04 * math.sin(g * 4) ** 2, 0.4
    g = t - DONUS                # kendisi olur: silkelenir, yuvarlaklaşır, enerji patlar
    k = ease(g / 0.9)
    silk = math.exp(-g * 3) * math.sin(g * 40) * 18
    return 300 + silk, 900 - 30 * k, 0.97 * (1 - k), 0.16 + 1.4 * k, 0.6 * math.exp(-g * 2)


class Zerre:
    def __init__(self):
        self.p = np.zeros((0, 4), np.float32)   # x, y, vx, vy
        self.yas = np.zeros(0, np.float32)

    def adim(self, cx, cy, enerji, patla=0.0):
        n = int(16 * enerji ** 1.5) + (180 if patla else 0)
        if n:
            a = rng.uniform(0, 6.283, n); hz = rng.uniform(20, 90, n) * (1 + patla * 6)
            yeni = np.c_[cx + np.cos(a) * 120, cy + np.sin(a) * 120, np.cos(a) * hz, np.sin(a) * hz - 20]
            self.p = np.vstack([self.p, yeni]).astype(np.float32); self.yas = np.r_[self.yas, np.zeros(n, np.float32)]
        self.p[:, 0] += self.p[:, 2] / FPS; self.p[:, 1] += self.p[:, 3] / FPS
        self.p[:, 2:] *= 0.97; self.yas += 1 / FPS
        tut = self.yas < 2.2
        self.p, self.yas = self.p[tut], self.yas[tut]


Z = Zerre()
SON_F = [-1]


def kare(f):
    t = f / FPS
    e = float(rms[min(f, NF - 1)])
    cx, cy, benzer, enerji, titre = durum(t)
    # zerreleri sırayla ilerlet (önizlemede atlanan kareler için)
    while SON_F[0] < f:
        SON_F[0] += 1
        tt = SON_F[0] / FPS
        c2 = durum(tt)
        Z.adim(c2[0], c2[1], max(0.0, min(1.4, c2[3])), patla=1.0 if abs(tt - DONUS - 0.15) < 0.5 / FPS else 0.0)
    # zemin: enerjiye göre ısınan karanlık
    gy = yy / H
    fr = ZEMIN1 * (1 - gy[..., None]) + ZEMIN2 * gy[..., None]
    sicak = np.exp(-(((xx - cx) / 600) ** 2 + ((yy - cy) / 700) ** 2))[..., None]
    fr = fr + sicak * AMBER * 0.10 * min(1.3, enerji)
    # elmas (soğuk, sabit, hafif ışıltı)
    em, er = sekil_maske(760, 900, 230, 1.0, 0.0, t)
    em_sol = em[..., None]
    parlama = np.clip(1 - er, 0, 1)[..., None]
    elmas = CELIK * (0.55 + 0.45 * parlama) + np.array([230, 240, 255], np.float32) * np.exp(-(((xx - 700) / 50) ** 2 + ((yy - 740) / 160) ** 2))[..., None] * 0.35
    hal_e = cv2.GaussianBlur(em, (0, 0), 30)[..., None]
    fr = fr * (1 - em_sol) + elmas * em_sol + hal_e * CELIK * 0.18
    # kahraman küre
    R = 150 * (1 + 0.06 * e * enerji)
    km, kr = sekil_maske(cx, cy, R, benzer, titre, t)
    soluk = max(0.0, min(1.0, 1 - enerji))
    renk = AMBER * (1 - soluk) + GRI * soluk
    ic = AMBER_IC * (1 - soluk) + GRI * 1.15 * soluk
    dolgu = renk * (0.6 + 0.4 * np.clip(1 - kr, 0, 1))[..., None] + ic * np.exp(-(kr / 0.55) ** 2)[..., None] * (0.3 + 0.7 * (1 - soluk))
    k3 = km[..., None]
    fr = fr * (1 - k3) + dolgu * k3
    hale = cv2.GaussianBlur(km, (0, 0), 40)[..., None] * enerji ** 1.5
    fr = fr + hale * AMBER * 0.55 + cv2.GaussianBlur(km, (0, 0), 120)[..., None] * AMBER * 0.25 * enerji ** 2
    # donukken içte küçük kıvılcım
    if 16.5 <= t < DONUS + 0.4:
        nab = 0.5 + 0.5 * math.sin(t * 6)
        fr = fr + np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 9 ** 2)))[..., None] * AMBER_IC * nab * min(1, (t - 16.5) / 2)
    # dönüş anı: ışık dalgası
    if t >= DONUS:
        g = t - DONUS
        r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        fr = fr + (np.exp(-((r - 1400 * g) / 70) ** 2) * math.exp(-g * 1.3) * 0.7)[..., None] * AMBER
    # zerreler
    buf = np.zeros((H, W), np.float32)
    for (px, py, _, _), a in zip(Z.p, Z.yas):
        if 0 <= px < W and 0 <= py < H:
            buf[int(py), int(px)] += float(max(0.0, 1 - a / 2.2))
    zb = cv2.GaussianBlur(buf, (0, 0), 1.3) * 3 + cv2.GaussianBlur(buf, (0, 0), 6) * 6
    zr = AMBER * (1 - soluk) + GRI * soluk
    fr = fr + np.clip(zb, 0, 1.2)[..., None] * zr
    vin = (1 - 0.5 * np.clip(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.47) / (H * 0.66)) ** 2, 0, 1))[..., None]
    fr = fr * vin
    if t > SURE - 0.6:
        fr *= max(0, (SURE - t) / 0.6)
    fr = fr + rng.normal(0, 2.5, (H, W, 1)).astype(np.float32)
    return np.clip(fr, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    if sys.argv[1] == "x":
        ims = [cv2.resize(kare(int(float(v) * FPS)), (216, 384)) for v in sys.argv[2].split(",")]
        cv2.imwrite(sys.argv[3], cv2.cvtColor(np.concatenate(ims, 1), cv2.COLOR_RGB2BGR)); sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-ss", str(T0), "-t", str(SURE), "-i", SES, "-af", f"afade=t=in:d=0.3,afade=t=out:st={SURE - 1.5}:d=1.5",
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-b:v", "7M", "-maxrate", "10M",
                           "-bufsize", "14M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                           "-shortest", sys.argv[1]], stdin=subprocess.PIPE)
    for f in range(NF):
        ff.stdin.write(kare(f).tobytes())
    ff.stdin.close(); ff.wait(); print("done")
