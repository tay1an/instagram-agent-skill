"""Zifir — Yolun Sonunda showreel: 1. nakarat (30,25 → 60,9 sn).
Her dizede sahne değişir; telifsiz gerçek videolar + kodla çizilen tek bir "ışık ipliği" bütün sahneleri
bağlar, vuruşta nabız gibi atar, finalde zerrelere dağılır. Sözler kelime kelime belirir. Görüntüye
renk filtresi/kumlanma yok. Sonda büyük platform kartı.
Kullanım: showreel_ys.py out.mp4 [kucuk]  |  showreel_ys.py x "1.0,5.2" sheet.jpg
"""
import math, os, subprocess, sys
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
import reels as R  # noqa: E402

W, H, FPS = 1080, 1920, 30
BURA = os.path.dirname(os.path.abspath(__file__))
SES = os.path.join(BURA, "../yolun-sonunda/yolun-sonunda.wav")
KLIP = os.environ.get("ZIFIR_KLIP", "/tmp/claude-0/-home-user/790412a6-080e-5e4a-9304-6ee960951448/scratchpad/sr")
T0, SURE = 30.25, 30.65
BEAT0, B = 25.511, 0.5863                       # vuruş ızgarası (~102 BPM)
SATIR = [(30.30, 34.79, "Yolun sonunda kendimi bile"), (34.84, 39.81, "Görmem görmem niye"),
         (39.86, 44.23, "Dönemedim bile bile"), (44.28, 49.01, "Çok özledim diye diye"),
         (49.06, 53.57, "Yolun sonunda kendimi bile"), (53.62, 58.62, "Görmem yine")]
ST = [(a - T0, b - T0, m) for a, b, m in SATIR]
KES = [0.0] + [a for a, _, _ in ST[1:]]   # sahne sınırları (dize başları)
KREM = np.array([248, 240, 228], np.float32)
ISIK = np.array([255, 214, 150], np.float32)
FB = "/usr/share/fonts/opentype/inter/InterDisplay-"


def vurus(t):                                  # 0..1, vuruş anında 1, hızla söner
    g = ((t + T0 - BEAT0) % B)
    return math.exp(-g * 7)


# ---------- klipler ----------
class Klip:
    def __init__(self, ad, bas=0.0, hiz=1.0):
        self.cap = cv2.VideoCapture(os.path.join(KLIP, f"{ad}.mp4"))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.bas, self.hiz, self.son, self.img = bas, hiz, -9, None

    def kare(self, g):                          # g: plan içi saniye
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
    """im'i w×h alana 'cover' biçiminde yerleştir; z>1 yakınlaştırır, mx/my odak."""
    ih, iw = im.shape[:2]
    s = max(w / iw, h / ih) * z
    cw, ch = w / s, h / s
    x0 = min(max(0, mx * iw - cw / 2), iw - cw); y0 = min(max(0, my * ih - ch / 2), ih - ch)
    M = np.array([[s, 0, -x0 * s], [0, s, -y0 * s]], np.float32)
    return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)


K = {k: Klip(k, b) for k, b in [("4840", 3.0), ("25145", 2.0), ("33379", 1.0), ("46707", 4.0), ("9294", 0.2),
                                 ("44474", 4.5), ("16239", 2.0), ("44370", 6.0), ("9317", 2.0), ("9782", 10.0)]}
K2 = {"33379b": Klip("33379", 4.5)}


def k(ad, g, w=W, h=H, mx=0.5, my=0.5, z=1.0):
    return kap((K2.get(ad) or K[ad]).kare(g), w, h, mx, my, z)


# ---------- ışık ipliği ----------
def spline(pts, n=400):
    P = np.array(pts, np.float32)
    P = np.vstack([P[0], P, P[-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for u in np.linspace(0, 1, n // (len(P) - 3), endpoint=False):
            u2, u3 = u * u, u * u * u
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    out.append(P[-2])
    return np.array(out) * [W, H]


def daire(cx, cy, r, a0, a1, n=60):
    return [(cx + r * math.cos(a) * H / W, cy + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


YOL = {
    0: spline([(-0.05, 0.86), (0.2, 0.74), (0.42, 0.64)] + daire(0.5, 0.53, 0.13, math.pi * 0.85, math.pi * 2.75, 14)),
    1: spline([(1 / 3, -0.02), (1 / 3, 0.5), (1 / 3, 1.02)], 200).tolist() + spline([(2 / 3, 1.02), (2 / 3, 0.5), (2 / 3, -0.02)], 200).tolist(),
    2: spline(daire(0.5, 0.42, 0.17, -math.pi / 2, math.pi * 1.32, 24)),
    4: spline([(0.5, -0.02), (0.5, 0.2), (0.5, 0.36), (0.25, 0.41), (-0.05, 0.42)], 300).tolist(),
    5: spline([(0.15, 1.02), (0.35, 0.8), (0.6, 0.66), (0.45, 0.5), (0.6, 0.36), (0.5, 0.22)]),
}
YOL = {a: np.array(v, np.float32) for a, v in YOL.items()}


def ip_ciz(lay, pts, bas, son, kal=3.0):
    """pts[bas:son] arası çizgiyi lay'e (yarım çözünürlük, float) çiz; uca doğru parlar."""
    n = len(pts)
    i0, i1 = int(np.clip(bas, 0, 1) * (n - 1)), int(np.clip(son, 0, 1) * (n - 1))
    if i1 - i0 < 2:
        return None
    seg = (pts[i0:i1 + 1] / 2).astype(np.int32)
    L = len(seg)
    for j in range(0, L - 1, 3):
        a = 0.35 + 0.65 * (j / L) ** 2
        cv2.line(lay, tuple(seg[j]), tuple(seg[min(L - 1, j + 3)]), a, int(kal), cv2.LINE_AA)
    return pts[i1]


def ip_bindir(fr, lay, guc, uc=None):
    core = cv2.resize(lay, (W, H))
    glow = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 9), (W, H))
    halo = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 30), (W, H))
    m = np.clip(core * 1.0 + glow * 1.6 * guc + halo * 1.2 * guc, 0, 1.4)[..., None]
    fr[:] = fr * (1 - np.clip(m, 0, 1) * 0.15) + m * ISIK * (0.75 + 0.35 * guc)
    if uc is not None:                          # ipliğin ucunda parlak nokta
        x, y = int(uc[0]), int(uc[1])
        r = int(10 + 16 * guc)
        nok = np.zeros((H // 4, W // 4), np.float32)
        cv2.circle(nok, (x // 4, y // 4), max(1, r // 4), 1, -1)
        nok = cv2.resize(cv2.GaussianBlur(nok, (0, 0), 5), (W, H))[..., None]
        fr[:] = fr + nok * np.array([255, 236, 200], np.float32) * 1.4


def ease(u):
    u = min(1, max(0, u))
    return 1 - (1 - u) ** 3


# ---------- zerreler ----------
class Zerre:
    def __init__(self, pts, n=900, tohum=7):
        r = np.random.default_rng(tohum)
        idx = r.integers(0, len(pts), n)
        self.p = pts[idx].astype(np.float32) + r.normal(0, 3, (n, 2))
        self.v = r.normal(0, 1, (n, 2)).astype(np.float32) * 40 + np.array([60, -160], np.float32)
        self.ph = r.uniform(0, 6.28, n); self.par = r.uniform(0.4, 1, n)
        self.t = 0.0

    def adim(self, dt):
        self.t += dt
        tl = self.t
        self.v[:, 0] += np.sin(self.p[:, 1] * 0.01 + self.ph + tl * 2) * 30 * dt
        self.v *= (1 - 0.6 * dt)
        self.p += self.v * dt

    def ciz(self, fr, op):
        lay = np.zeros((H // 2, W // 2), np.float32)
        q = (self.p / 2).astype(np.int32)
        ok = (q[:, 0] >= 0) & (q[:, 0] < W // 2) & (q[:, 1] >= 0) & (q[:, 1] < H // 2)
        np.add.at(lay, (q[ok, 1], q[ok, 0]), self.par[ok] * (0.6 + 0.4 * np.sin(self.ph[ok] + self.t * 6)))
        g = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 1.2) * 2.2 + cv2.GaussianBlur(lay, (0, 0), 6) * 6, (W, H))
        fr[:] = fr + np.clip(g, 0, 1.3)[..., None] * ISIK * op


Z1 = None


# ---------- kelime kelime söz ----------
LF = ImageFont.truetype(FB + "Black.otf", 96)


def kelime_img(s):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(d.textlength(s, font=LF)) + 30
    im = Image.new("L", (w, 140), 0)
    ImageDraw.Draw(im).text((15, 8), s, font=LF, fill=255)
    return np.asarray(im, np.float32) / 255


def bas(fr, a, x, y, renk, op):
    x, y = int(round(x)), int(round(y)); h, w = a.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0:
        return
    al = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - al) + al * renk


SOZ = []
SOZ_Y = {2: 0.20}                       # köpük üstünde okunmuyor: bu dize yukarıda
for si, (a, b, m) in enumerate(ST):
    kel = m.split(" ")
    imgs = [kelime_img(s) for s in kel]
    soyle = max(0.9, (b - a) * 0.55)
    harf = np.cumsum([0] + [len(s) for s in kel[:-1]]) / max(1, sum(len(s) for s in kel))
    zam = [a + h * soyle for h in harf]
    satirlar, cur, cw = [], [], 0
    for i, im in enumerate(imgs):
        if cur and cw + im.shape[1] > 940:
            satirlar.append(cur); cur, cw = [], 0
        cur.append(i); cw += im.shape[1]
    satirlar.append(cur)
    yer, y = {}, int(H * SOZ_Y.get(si, 0.60)) - len(satirlar) * 58
    for s in satirlar:
        tw = sum(imgs[i].shape[1] for i in s); x = W / 2 - tw / 2
        for i in s:
            yer[i] = (x, y); x += imgs[i].shape[1]
        y += 116
    SOZ.append((a, b, imgs, zam, yer))


def soz(fr, t):
    for a, b, imgs, zam, yer in SOZ:
        bit = b + (1.2 if b > SURE - 3 else 0)
        if a - 0.05 <= t < bit - 0.1:
            cik = np.clip((bit - 0.1 - t) / 0.2, 0, 1)
            for i, im in enumerate(imgs):
                g = t - zam[i]
                if g < 0:
                    continue
                s = 1 + 0.32 * math.exp(-g * 13) * math.cos(g * 28)
                op = min(1, g * 9) * cik
                x, y = yer[i]
                im2 = cv2.resize(im, None, fx=s, fy=s) if abs(s - 1) > 0.01 else im
                dx, dy = (im2.shape[1] - im.shape[1]) / 2, (im2.shape[0] - im.shape[0]) / 2
                bas(fr, cv2.GaussianBlur(im2, (0, 0), 12), x - dx, y - dy + 6, np.zeros(3, np.float32), op * 0.75)
                bas(fr, im2, x - dx, y - dy, KREM, op)


KUNYE = R.text_layer("ZİFİR  —  YOLUN SONUNDA", R.font(R.F_SANS, 30), 960, H * 0.715)
VURGU = R.text_layer("Spotify'da, YouTube Music'te\nve diğer tüm platformlarda", R.font(R.F_SERIF, 64, 600), 1000, H * 0.30)
VURGU_SURE = 3.3
yy = np.arange(H, dtype=np.float32)
VPROF = np.exp(-((yy - H * 0.30) / (H * 0.11)) ** 2)[:, None, None]


# ---------- sahneler ----------
def sahne(i, t):
    a = KES[i]; b = KES[i + 1] if i + 1 < len(KES) else SURE
    g, u = t - a, (t - a) / (b - a)
    v = vurus(t)
    lay = np.zeros((H // 2, W // 2), np.float32); uc = None; guc = 0.5 + 0.9 * v
    if i == 0:   # çatıda gün batımı; iplik ufuktan gelip güneşin çevresine sarılır
        fr = k("4840", g, mx=0.47, my=0.55, z=1.0 + 0.10 * u + 0.025 * v)
        uc = ip_ciz(lay, YOL[0], max(0, ease(g / 4.2) - 0.55), ease(g / 4.2))
    elif i == 1:  # "görmem görmem": üç dikey şerit sırayla kayar; iplik ek yerlerinden iner-çıkar
        fr = np.zeros((H, W, 3), np.float32); sw = W // 3
        for j, (ad, mx) in enumerate([("25145", 0.36), ("33379", 0.74), ("46707", 0.5)]):
            gg = ease((g - j * 0.586) / 0.35)
            if gg <= 0:
                continue
            p = k(ad, g, sw, H, mx, 0.5, 1.0 + 0.06 * u)
            off = int((1 - gg) * H * (1 if j % 2 else -1))
            p = np.roll(p, off, 0)
            if off > 0: p[:off] = 0
            elif off < 0: p[off:] = 0
            fr[:, j * sw:(j + 1) * sw] = p
        uc = ip_ciz(lay, YOL[1], max(0, ease(g / 4.6) - 0.45), ease(g / 4.6))
    elif i == 2:  # "dönemedim": dalga geri sarılmaya çalışır, takılır, olmaz; iplik halkayı kapatamaz
        if g < 1.6:   d = g
        elif g < 2.3: d = 1.6 - (g - 1.6) * 1.8
        elif g < 2.9: d = 0.34 + (g - 2.3) * 1.2
        elif g < 3.4: d = 1.06 - (g - 2.9) * 1.4
        else:         d = 0.36 + (g - 3.4) * 0.9
        fr = k("9294", d, mx=0.42, my=0.55, z=1.06)
        hed = 0.93 * ease(g / 1.6) if g < 1.6 else 0.93 - 0.25 * math.sin(min(1, (g - 1.6) / 1.8) * math.pi) ** 2
        uc = ip_ciz(lay, YOL[2], 0.0, hed)
    elif i == 3:  # "çok özledim": 2×2 ızgara, her vuruşta biri yanar; iplik aktif karenin kenarını çizer
        fr = np.zeros((H, W, 3), np.float32); tw, th = W // 2 - 6, H // 2 - 6
        aktif = int((t + T0 - BEAT0) / B) % 4
        for j, (ad, mx) in enumerate([("44474", 0.55), ("16239", 0.66), ("33379b", 0.72), ("9782", 0.5)]):
            x0 = (j % 2) * (W // 2) + 3; y0 = (j // 2) * (H // 2) + 3
            p = k(ad, g, tw, th, mx, 0.5, 1.0 + 0.05 * u)
            fr[y0:y0 + th, x0:x0 + tw] = p * (1.0 if j == aktif else 0.42)
        x0 = (aktif % 2) * (W // 2) + 3; y0 = (aktif // 2) * (H // 2) + 3
        cv2.rectangle(lay, (x0 // 2, y0 // 2), ((x0 + tw) // 2, (y0 + th) // 2), 0.9, 3, cv2.LINE_AA)
    elif i == 4:  # "yolun sonunda": ışık noktasından açılan daire; denizin üstünde uçuş
        im = k("44370", g, mx=0.55, my=0.45, z=1.12 - 0.08 * u)
        r = ease(g / 0.9) * 1400
        m = np.zeros((H // 4, W // 4), np.float32); cv2.circle(m, (W // 8, int(H * 0.41) // 4), int(r / 4), 1, -1)
        m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 6), (W, H))[..., None]
        fr = im * m
        uc = ip_ciz(lay, YOL[4], max(0, ease(g / 3.5) - 0.6), ease(g / 3.5))
    else:        # "görmem yine": gökyüzüne bakan kadın → iplik zerrelere dağılır → gün batımında martılar
        global Z1
        if g < 2.35:
            fr = k("16239", g, mx=0.66, my=0.45, z=1.04 + 0.06 * u)
            uc = ip_ciz(lay, YOL[5], max(0, ease(g / 2.3) - 0.5), ease(g / 2.3))
        else:
            gg = g - 2.35
            fr = k("9317", gg, mx=0.5, my=0.5, z=1.0 + 0.05 * gg / 5)
            if Z1 is None:
                Z1 = Zerre(YOL[5][int(len(YOL[5]) * 0.5):])
            while Z1.t < gg:
                Z1.adim(1 / FPS)
            Z1.ciz(fr, max(0, 1 - gg / 4.5) * (0.8 + 0.5 * v))
    if lay.any():
        ip_bindir(fr, lay, guc, uc)
    return fr


def kare(f):
    t = f / FPS
    i = max(j for j, s in enumerate(KES) if s <= t)
    fr = sahne(i, t)
    g = t - KES[i]
    if i > 0 and g < 0.1:                       # dize değişiminde kısa ışık patlaması
        fl = (1 - g / 0.1) * 0.55
        fr = fr * (1 - fl) + 255 * fl
    soz(fr, t)
    R.comp_text(fr, KUNYE, 0.8, (235, 225, 215))
    if t > SURE - VURGU_SURE:
        va = min(1, (t - SURE + VURGU_SURE) / 0.45)
        fr *= (1 - 0.55 * va * VPROF)
        R.comp_text(fr, VURGU, va, (255, 244, 225), int(30 * (1 - va)))
    if t < 0.25:
        fr *= t / 0.25 * 0.6 + 0.4
    if t > SURE - 0.5:
        fr *= (SURE - t) / 0.5
    return np.clip(fr, 0, 255).astype(np.uint8)


def main():
    if ARGS[0] == "x":
        fs = sorted(int(float(v) * FPS) for v in ARGS[1].split(","))
        ims = []
        for f in range(max(fs) + 1):
            t = f / FPS
            i = max(j for j, s in enumerate(KES) if s <= t)
            if f in fs or (i == 5 and t - KES[5] > 2.3):
                fr = kare(f)
                if f in fs:
                    ims.append(cv2.resize(fr, (270, 480)))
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
