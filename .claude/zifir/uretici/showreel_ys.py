"""Zifir — Yolun Sonunda showreel (v2): 1. nakarat (30,25 → 60,9 sn).
Her dizede sahne değişir. Ana figür erkek (yalnızca siluet/arkadan; yüz yok). Albüm kapağındaki nokta dizisi
bütün sahneleri bağlar: noktalar vuruşta büyüyüp parlar; finalde kapaktaki yerlerine uçar, arka plan albüm
kapağına döner, noktalar kalır. Sözler kelime kelime, DM Serif Display Italic, canlı geçişli renk.
Görüntüye renk filtresi yok. Sonda "Spotify'da, YouTube Music'te ve tüm platformlarda".
Kullanım: showreel_ys.py out.mp4 [kucuk]  |  showreel_ys.py x "1.0,5.2" sheet.jpg
"""
import json, math, os, subprocess, sys
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
BURA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURA)
import numpy as np, cv2  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H, FPS = 1080, 1920, 30
YS = os.path.join(BURA, "../yolun-sonunda")
SES = os.path.join(YS, "yolun-sonunda.wav")
KLIP = os.environ.get("ZIFIR_KLIP", "/tmp/claude-0/-home-user/790412a6-080e-5e4a-9304-6ee960951448/scratchpad/sr2")
FONT = os.path.join(BURA, "fonts", "DMSerifDisplay-Italic.ttf")
T0, SURE = 30.25, 30.65
BEAT0, B = 25.511, 0.5863                       # vuruş ızgarası (~102 BPM)
SATIR = [(30.30, 34.79, "Yolun sonunda kendimi bile"), (34.84, 39.81, "Görmem görmem niye"),
         (39.86, 44.23, "Dönemedim bile bile"), (44.28, 49.01, "Çok özledim diye diye"),
         (49.06, 53.57, "Yolun sonunda kendimi bile"), (53.62, 58.62, "Görmem yine")]
ST = [(a - T0, b - T0, m) for a, b, m in SATIR]
KES = [0.0] + [a for a, _, _ in ST[1:]]
# her dizenin söz rengi (üst → alt geçiş) ve konumu
RENK = [((255, 214, 120), (255, 96, 110)), ((120, 255, 220), (60, 170, 255)), ((255, 170, 230), (150, 120, 255)),
        ((255, 236, 150), (255, 120, 60)), ((255, 200, 90), (255, 80, 150)), ((255, 236, 190), (255, 170, 90))]
SOZ_Y = {0: 0.62, 1: 0.60, 2: 0.17, 3: 0.50, 4: 0.62, 5: 0.12}
NOKTA_RENK = [np.array(c, np.float32) for c in [(255, 205, 130), (250, 236, 205), (255, 180, 95), (255, 246, 230)]]
KAPAK_Y0 = 380                                  # kapak karesinin dikey yeri (1080×1080)
KAPAK_GIR, KAPAK_TAM = 25.9, 27.4               # noktaların kapağa uçuşu / arka planın kapağa dönüşü
YAZI_T = 27.9                                   # platform yazısı


def vurus(t):
    return math.exp(-((t + T0 - BEAT0) % B) * 7)


def ease(u):
    u = min(1, max(0, u)); return 1 - (1 - u) ** 3


def ease_io(u):
    u = min(1, max(0, u)); return u * u * (3 - 2 * u)


# ---------- klipler ----------
class Klip:
    def __init__(self, ad, bas=0.0, hiz=1.0):
        self.cap = cv2.VideoCapture(os.path.join(KLIP, f"{ad}.mp4"))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.bas, self.hiz, self.son, self.img = bas, hiz, -9, None

    def kare(self, g):
        i = min(self.n - 1, max(0, int((self.bas + g * self.hiz) * self.fps)))
        if i != self.son:
            if i != self.son + 1:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, im = self.cap.read()
            if ok:
                self.img = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
            self.son = i
        return self.img


def kap(im, w, h, mx=0.5, my=0.5, z=1.0):
    ih, iw = im.shape[:2]
    s = max(w / iw, h / ih) * z
    cw, ch = w / s, h / s
    x0 = min(max(0, mx * iw - cw / 2), iw - cw); y0 = min(max(0, my * ih - ch / 2), ih - ch)
    M = np.array([[s, 0, -x0 * s], [0, s, -y0 * s]], np.float32)
    return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)


K = {ad: Klip(ad, b) for ad, b in [("35897", 8.3), ("100859", 1.0), ("100869", 2.0), ("2541", 3.0), ("35889", 1.0),
                                    ("101211", 1.5), ("4664", 1.0), ("100953", 0.5), ("18308", 3.0), ("34041", 2.0),
                                    ("4119", 1.0)]}


def k(ad, g, w=W, h=H, mx=0.5, my=0.5, z=1.0):
    return kap(K[ad].kare(g), w, h, mx, my, z)


# ---------- albüm kapağı ----------
_kp = cv2.cvtColor(cv2.imread(os.path.join(YS, "kapak.jpg")), cv2.COLOR_BGR2RGB)
KAPAK = np.zeros((H, W, 3), np.float32)
_arka = cv2.GaussianBlur(kap(_kp, W, H, 0.5, 0.5), (0, 0), 40) * 0.55
KAPAK[:] = _arka
KAPAK[KAPAK_Y0:KAPAK_Y0 + W] = cv2.resize(_kp, (W, W), interpolation=cv2.INTER_AREA).astype(np.float32)
_kn = json.load(open(os.path.join(YS, "kapak_noktalar.json"), encoding="utf-8"))
HEDEF = np.array([(x * W, KAPAK_Y0 + y * W) for x, y, *_ in _kn], np.float32)
NH = len(HEDEF)


# ---------- nokta dizisi ----------
def spline(pts, n=500):
    P = np.array(pts, np.float32); P = np.vstack([P[0], P, P[-1]]); out = []
    per = max(2, n // (len(P) - 3))
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for u in np.linspace(0, 1, per, endpoint=False):
            u2, u3 = u * u, u * u * u
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    out.append(P[-2])
    return np.array(out) * [W, H]


def daire(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a) * H / W, cy + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


def esit(pts, ds=30.0):
    """Yol üzerinde eşit aralıklı nokta konumları (kapaktaki gibi)."""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.arange(0, d[-1], ds)
    return np.stack([np.interp(s, d, pts[:, 0]), np.interp(s, d, pts[:, 1])], 1).astype(np.float32)


YOL = {
    0: esit(spline([(0.12, 0.24), (0.5, 0.22), (0.82, 0.27), (0.88, 0.36), (0.7, 0.44), (0.35, 0.47), (0.2, 0.53), (0.24, 0.6)])),
    1: np.vstack([esit(spline([(1 / 3, -0.01), (1 / 3, 1.01)], 50)), esit(spline([(2 / 3, 1.01), (2 / 3, -0.01)], 50))]),
    2: esit(spline(daire(0.5, 0.45, 0.2, -math.pi / 2, math.pi * 1.38, 26))),
    4: esit(spline([(0.5, -0.01), (0.5, 0.12)] + daire(0.5, 0.33, 0.15, -math.pi / 2, math.pi * 1.5, 22))),
    5: esit(spline([(0.1, 1.01), (0.3, 0.86), (0.66, 0.78), (0.8, 0.66), (0.5, 0.58), (0.3, 0.5), (0.45, 0.4)]), 22.0)[:NH],
}


def dikdortgen(x0, y0, x1, y1):
    p = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], np.float32)
    return esit(np.vstack([np.linspace(p[i], p[i + 1], 50) for i in range(4)]), 32.0)


def nokta_ciz(fr, P, op, guc, tohum=0, t=0.0, r0=5.5):
    """P: (n,2) nokta merkezleri. Yarım çözünürlükte çizip parıltı ekler."""
    if len(P) == 0 or np.max(op) <= 0:
        return
    lay = np.zeros((H // 2, W // 2, 3), np.float32)
    for j, (x, y) in enumerate(P):
        c = NOKTA_RENK[(j + tohum) % 4]
        tw = 0.75 + 0.25 * math.sin(t * 5 + j * 1.7)
        a = op[j] if np.ndim(op) else op
        r = max(1, int(round((r0 * (1 + 0.45 * guc)) / 2)))
        cv2.circle(lay, (int(x / 2), int(y / 2)), r, (c * a * tw / 255).tolist(), -1, cv2.LINE_AA)
    core = cv2.resize(lay, (W, H))
    glow = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 4), (W, H))
    halo = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 14), (W, H))
    m = core * 1.25 + glow * (1.6 + 1.6 * guc) + halo * (1.0 + 1.4 * guc)
    fr[:] = fr * (1 - np.clip(core.max(2, keepdims=True), 0, 1) * 0.6) + m * 255


def dizi(P, bas, son):
    """Yolun bas..son (0..1) arası görünür noktaları ve opaklıkları."""
    n = len(P); i0, i1 = int(np.clip(bas, 0, 1) * n), int(np.clip(son, 0, 1) * n)
    if i1 <= i0:
        return P[:0], np.zeros(0)
    op = np.ones(i1 - i0); kuyruk = min(6, i1 - i0)
    if i0 > 0:
        op[:kuyruk] = np.linspace(0.2, 1, kuyruk)
    return P[i0:i1], op


# ---------- sözler ----------
def kelime_katman(s, boy, renk):
    f = ImageFont.truetype(FONT, boy)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(d.textlength(s, font=f)) + 40; h = int(boy * 1.45)
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((20, int(boy * 0.12)), s, font=f, fill=255)
    a = np.asarray(im, np.float32) / 255
    yy = np.linspace(0, 1, h)[:, None, None]
    c0, c1 = np.array(renk[0], np.float32), np.array(renk[1], np.float32)
    col = c0 * (1 - yy) + c1 * yy
    return a, np.broadcast_to(col, (h, w, 3)).copy()


def yapistir(fr, a, col, x, y, op):
    x, y = int(round(x)), int(round(y)); h, w = a.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0:
        return
    al = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    c = col[y0 - y:y1 - y, x0 - x:x1 - x] if col.ndim == 3 else col
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - al) + al * c


SOZ = []
for si, (a, b, m) in enumerate(ST):
    kel = m.split(" ")
    imgs = [kelime_katman(s, 112, RENK[si]) for s in kel]
    soyle = max(0.9, (b - a) * 0.55)
    harf = np.cumsum([0] + [len(s) for s in kel[:-1]]) / max(1, sum(len(s) for s in kel))
    zam = [a + h * soyle for h in harf]
    satirlar, cur, cw = [], [], 0
    for i, (al, _) in enumerate(imgs):
        if cur and cw + al.shape[1] > 960:
            satirlar.append(cur); cur, cw = [], 0
        cur.append(i); cw += al.shape[1] - 26
    satirlar.append(cur)
    yer, y = {}, int(H * SOZ_Y.get(si, 0.6)) - len(satirlar) * 70
    for s in satirlar:
        tw = sum(imgs[i][0].shape[1] - 26 for i in s); x = W / 2 - tw / 2
        for i in s:
            yer[i] = (x, y); x += imgs[i][0].shape[1] - 26
        y += 136
    SOZ.append((a, b, imgs, zam, yer))


def soz(fr, t):
    for si, (a, b, imgs, zam, yer) in enumerate(SOZ):
        bit = b + (0.6 if si == len(SOZ) - 1 else 0)
        if a - 0.05 <= t < bit - 0.1:
            cik = np.clip((bit - 0.1 - t) / 0.25, 0, 1)
            for i, (al, col) in enumerate(imgs):
                g = t - zam[i]
                if g < 0:
                    continue
                s = 1 + 0.3 * math.exp(-g * 12) * math.cos(g * 26)
                op = min(1, g * 8) * cik
                x, y = yer[i]
                if abs(s - 1) > 0.01:
                    al2 = cv2.resize(al, None, fx=s, fy=s); col2 = cv2.resize(col, (al2.shape[1], al2.shape[0]))
                else:
                    al2, col2 = al, col
                dx, dy = (al2.shape[1] - al.shape[1]) / 2, (al2.shape[0] - al.shape[0]) / 2
                yapistir(fr, cv2.GaussianBlur(al2, (0, 0), 14), np.zeros(3, np.float32), x - dx, y - dy + 8, op * 0.8)
                yapistir(fr, cv2.GaussianBlur(al2, (0, 0), 22), np.array(RENK[si][1], np.float32), x - dx, y - dy, op * 0.35)
                yapistir(fr, al2, col2, x - dx, y - dy, op)


def yazi_blok(metin, boy, renk, y):
    f = ImageFont.truetype(FONT, boy)
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    satir = metin.split("\n"); lh = boy * 1.2; yy0 = y - lh * len(satir) / 2
    for i, s in enumerate(satir):
        d.text((W / 2, yy0 + lh * (i + 0.5)), s, font=f, fill=255, anchor="mm")
    a = np.asarray(im, np.float32) / 255
    g = np.linspace(0, 1, H)[:, None, None]
    c0, c1 = np.array(renk[0], np.float32), np.array(renk[1], np.float32)
    rel = np.clip((g * H - (yy0 - 10)) / (lh * len(satir) + 20), 0, 1)
    return a, c0 * (1 - rel) + c1 * rel


PLATFORM = yazi_blok("Spotify'da, YouTube Music'te\nve tüm platformlarda", 78, ((255, 226, 150), (255, 140, 90)), KAPAK_Y0 + W + 175)
_kf = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 30)
_ki = Image.new("L", (W, 60), 0); ImageDraw.Draw(_ki).text((W / 2, 30), "ZİFİR  —  YOLUN SONUNDA", font=_kf, fill=255, anchor="mm")
KUNYE = np.asarray(_ki, np.float32) / 255


# ---------- sahneler ----------
SON_P = None


def sahne(i, t):
    global SON_P
    a = KES[i]; b = KES[i + 1] if i + 1 < len(KES) else SURE
    g, u = t - a, (t - a) / (b - a)
    v = vurus(t); P, op = None, 1.0
    if i == 0:   # gün batımında kıyıda yürüyen adam (siluet); kapaktaki S kıvrımı çizilir
        fr = k("35897", g, mx=0.42, my=0.5, z=1.05 + 0.08 * u + 0.02 * v)
        P, op = dizi(YOL[0], 0, ease(g / 3.6))
    elif i == 1:  # telefon kulübesi: o zaman ikisi / şimdi boş kulübe yağmurda / içinde şehir taşıyan adam
        fr = np.zeros((H, W, 3), np.float32); sw = W // 3
        for j, (ad, mx) in enumerate([("100859", 0.5), ("100869", 0.47), ("2541", 0.52)]):
            gg = ease((g - j * 0.586) / 0.35)
            if gg <= 0:
                continue
            p = k(ad, g, sw, H, mx, 0.5, 1.0 + 0.06 * u)
            off = int((1 - gg) * H * (1 if j % 2 else -1))
            p = np.roll(p, off, 0)
            if off > 0: p[:off] = 0
            elif off < 0: p[off:] = 0
            fr[:, j * sw:(j + 1) * sw] = p
        P, op = dizi(YOL[1], max(0, ease(g / 4.6) - 0.5), ease(g / 4.6))
    elif i == 2:  # "dönemedim": kıyıdaki adamın önünde dalgalar geri sarılmaya çalışır, olmaz; nokta halkası kapanmaz
        if g < 1.5:   d = g
        elif g < 2.2: d = 1.5 - (g - 1.5) * 1.7
        elif g < 2.8: d = 0.31 + (g - 2.2) * 1.2
        elif g < 3.3: d = 1.03 - (g - 2.8) * 1.4
        else:         d = 0.33 + (g - 3.3) * 0.9
        fr = k("35889", d, mx=0.66, my=0.5, z=1.04)
        hed = 0.93 * ease(g / 1.5) if g < 1.5 else 0.93 - 0.25 * math.sin(min(1, (g - 1.5) / 1.8) * math.pi) ** 2
        P, op = dizi(YOL[2], 0, hed)
    elif i == 3:  # "çok özledim": 2×2 anılar, her vuruşta biri yanar; noktalar yanan karenin çevresinde
        fr = np.zeros((H, W, 3), np.float32); tw, th = W // 2 - 6, H // 2 - 6
        aktif = int((t + T0 - BEAT0) / B) % 4
        for j, (ad, mx) in enumerate([("101211", 0.55), ("4664", 0.3), ("100953", 0.5), ("18308", 0.42)]):
            x0 = (j % 2) * (W // 2) + 3; y0 = (j // 2) * (H // 2) + 3
            p = k(ad, g, tw, th, mx, 0.5, 1.0 + 0.05 * u)
            fr[y0:y0 + th, x0:x0 + tw] = p * (1.0 if j == aktif else 0.42)
        x0 = (aktif % 2) * (W // 2) + 3; y0 = (aktif // 2) * (H // 2) + 3
        P = dikdortgen(x0 + 14, y0 + 14, x0 + tw - 14, y0 + th - 14)
        gg = ((t + T0 - BEAT0) % B) / B
        P, op = dizi(P, 0, ease(gg / 0.6))
    elif i == 4:  # dağın tepesinde gün batımını izleyen adam: karanlıktan açılan daire
        im = k("34041", g, mx=0.5, my=0.4, z=1.15 - 0.1 * u)
        r = ease(g / 0.9) * 1400
        m = np.zeros((H // 4, W // 4), np.float32); cv2.circle(m, (W // 8, int(H * 0.33) // 4), int(r / 4), 1, -1)
        fr = im * cv2.resize(cv2.GaussianBlur(m, (0, 0), 6), (W, H))[..., None]
        P, op = dizi(YOL[4], max(0, ease(g / 3.6) - 0.65), ease(g / 3.6))
    else:        # "görmem yine": gün batımı → noktalar kapaktaki yerlerine uçar, arka plan albüm kapağına döner
        fr = k("4119", g, mx=0.5, my=0.5, z=1.04 + 0.05 * u)
        tt = t
        kg = ease_io((tt - (KAPAK_TAM - 1.1)) / 1.1)
        if kg > 0:
            fr = fr * (1 - kg) + KAPAK * kg
        P0 = YOL[5]
        if tt < KAPAK_GIR:
            P, op = dizi(P0, 0, ease(g / 2.3))
        else:
            n = min(len(P0), NH)
            hed = HEDEF[:n]; bas_ = P0[:n]
            gec = np.array([ease_io((tt - KAPAK_GIR - 0.012 * j) / 1.3) for j in range(n)])[:, None]
            yay = np.sin(gec * math.pi) * np.array([[0, -90]], np.float32)
            P = bas_ * (1 - gec) + hed * gec + yay
            op = np.ones(n)
            if tt > KAPAK_TAM:
                v *= 0.5
    if P is not None:
        nokta_ciz(fr, P, op, v, tohum=i, t=t)
    return fr


def kare(f):
    t = f / FPS
    i = max(j for j, s in enumerate(KES) if s <= t)
    fr = sahne(i, t)
    g = t - KES[i]
    if i > 0 and g < 0.1:
        fl = (1 - g / 0.1) * 0.5
        fr = fr * (1 - fl) + 255 * fl
    soz(fr, t)
    ko = 0.8 * (1 - ease_io((t - (KAPAK_TAM - 1.2)) / 0.8))
    if ko > 0:
        yapistir(fr, KUNYE, np.array([235, 225, 215], np.float32), 0, int(H * 0.715) - 30, ko)
    if t > YAZI_T:
        pa = ease((t - YAZI_T) / 0.6)
        yapistir(fr, cv2.GaussianBlur(PLATFORM[0], (0, 0), 14), np.zeros(3, np.float32), 0, 8, pa * 0.8)
        yapistir(fr, PLATFORM[0], PLATFORM[1], 0, int(26 * (1 - pa)), pa)
    if t < 0.2:
        fr *= t / 0.2 * 0.6 + 0.4
    if t > SURE - 0.4:
        fr *= (SURE - t) / 0.4 * 0.4 + 0.6
    return np.clip(fr, 0, 255).astype(np.uint8)


def main():
    if ARGS[0] == "x":
        fs = sorted(int(float(v) * FPS) for v in ARGS[1].split(","))
        ims = [cv2.resize(kare(f), (270, 480)) for f in fs]
        cv2.imwrite(ARGS[2], cv2.cvtColor(np.concatenate(ims, 1), cv2.COLOR_RGB2BGR))
        return
    kucuk = len(ARGS) > 1 and ARGS[1] == "kucuk"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-ss", str(T0), "-t", str(SURE), "-i", SES,
                           "-af", f"afade=t=in:d=0.03,afade=t=out:st={SURE - 0.6}:d=0.6",
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "23" if kucuk else "17", "-profile:v", "high", "-level", "4.1",
                           "-maxrate", "4M" if kucuk else "8M", "-bufsize", "16M", "-g", "60", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", "-shortest", ARGS[0]],
                          stdin=subprocess.PIPE)
    for f in range(int(SURE * FPS)):
        ff.stdin.write(kare(f).tobytes())
    ff.stdin.close(); ff.wait()
    print("done", ARGS[0])


if __name__ == "__main__":
    main()
