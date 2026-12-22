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
YAZI_T = 27.6                                   # platform yazısı (daktilo)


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


K = {ad: Klip(ad, b) for ad, b in [("35897", 9.0), ("44370", 6.0), ("100859", 1.0), ("100869", 2.0), ("2541", 3.0),
                                    ("25145", 2.0), ("35889", 1.0), ("9294", 0.2), ("101211", 1.5), ("100953", 0.5),
                                    ("18308", 3.0), ("44474", 4.5), ("4664", 1.0), ("34041", 2.0), ("9317", 3.0), ("4119", 1.0)]}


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


GIRIS = ["pop", "kay", "dus", "bulanik", "kucul", "yuksel"]   # her dizenin kendi giriş hareketi; tekrar yok


def soz(fr, t):
    for si, (a, b, imgs, zam, yer) in enumerate(SOZ):
        bit = b + (0.6 if si == len(SOZ) - 1 else 0)
        if a - 0.05 <= t < bit - 0.1:
            cik = np.clip((bit - 0.1 - t) / 0.25, 0, 1)
            tur = GIRIS[si]
            for i, (al, col) in enumerate(imgs):
                g = t - zam[i]
                if g < 0:
                    continue
                e = ease(g / 0.45); s, ox, oy, bl = 1.0, 0.0, 0.0, 0
                if tur == "pop":
                    s = 1 + 0.3 * math.exp(-g * 12) * math.cos(g * 26)
                elif tur == "kay":
                    ox = (1 - e) * (220 if i % 2 == 0 else -220)
                elif tur == "dus":
                    oy = -(1 - e) * 160 + math.sin(min(1, g / 0.45) * math.pi) * 12
                elif tur == "bulanik":
                    bl = int(18 * (1 - e))
                elif tur == "kucul":
                    s = 1 + 0.9 * (1 - e)
                else:
                    oy = (1 - ease(g / 0.9)) * 90
                op = min(1, g * (3 if tur in ("bulanik", "yuksel") else 8)) * cik
                x, y = yer[i]
                al2, col2 = al, col
                if abs(s - 1) > 0.01:
                    al2 = cv2.resize(al, None, fx=s, fy=s); col2 = cv2.resize(col, (al2.shape[1], al2.shape[0]))
                if bl > 0:
                    al2 = cv2.GaussianBlur(al2, (0, 0), bl)
                dx, dy = (al2.shape[1] - al.shape[1]) / 2 - ox, (al2.shape[0] - al.shape[0]) / 2 - oy
                yapistir(fr, cv2.GaussianBlur(al2, (0, 0), 14), np.zeros(3, np.float32), x - dx, y - dy + 8, op * 0.8)
                yapistir(fr, cv2.GaussianBlur(al2, (0, 0), 22), np.array(RENK[si][1], np.float32), x - dx, y - dy, op * 0.35)
                yapistir(fr, al2, col2, x - dx, y - dy, op)


# ---------- son yazı: kapaktaki daktilo yazısıyla aynı aile, harf harf yazılır ----------
DAKTILO = os.path.join(BURA, "fonts", "SpecialElite-Regular.ttf")


def daktilo_satir(metin, boy, aralik):
    f = ImageFont.truetype(DAKTILO, boy)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    ws = [d.textlength(c, font=f) for c in metin]
    toplam = sum(ws) + aralik * (len(metin) - 1)
    harfler, x = [], W / 2 - toplam / 2
    for c, w in zip(metin, ws):
        if c != " ":
            im = Image.new("L", (int(w) + 20, int(boy * 1.5)), 0)
            ImageDraw.Draw(im).text((10, int(boy * 0.15)), c, font=f, fill=255)
            harfler.append((np.asarray(im, np.float32) / 255, x - 10))
        else:
            harfler.append((None, x))
        x += w + aralik
    return harfler


SON1 = daktilo_satir("SPOTIFY'DA, YOUTUBE MUSIC'TE", 40, 9)
SON2 = daktilo_satir("VE TÜM PLATFORMLARDA", 72, 6)
SON_Y1, SON_Y2 = KAPAK_Y0 + W + 70, KAPAK_Y0 + W + 150


def son_yazi(fr, t):
    g = t - YAZI_T
    if g < 0:
        return
    hiz = 0.045
    for satir, y, renk, gec in ((SON1, SON_Y1, np.array([245, 232, 205], np.float32), 0.0),
                                (SON2, SON_Y2, np.array([255, 196, 110], np.float32), len(SON1) * hiz + 0.1)):
        for j, (al, x) in enumerate(satir):
            if al is None:
                continue
            gg = g - gec - j * hiz
            if gg < 0:
                break
            op = min(1, gg / 0.05)
            vur = int(6 * math.exp(-gg * 30))            # tuşa basılınca hafif çökme
            yapistir(fr, cv2.GaussianBlur(al, (0, 0), 10), np.zeros(3, np.float32), x, y + 6, op * 0.8)
            yapistir(fr, cv2.GaussianBlur(al, (0, 0), 16), np.array([255, 150, 60], np.float32), x, y, op * 0.5)
            yapistir(fr, al, renk, x, y + vur, op)


_kf = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 30)
_ki = Image.new("L", (W, 60), 0); ImageDraw.Draw(_ki).text((W / 2, 30), "ZİFİR  —  YOLUN SONUNDA", font=_kf, fill=255, anchor="mm")
KUNYE = np.asarray(_ki, np.float32) / 255


# ---------- kurgu: dize başlarında ve vuruşlarda kesme; her klip bir kez ----------
def vb(n):                                       # n. vuruşun video zamanı
    return BEAT0 + n * B - T0


PLAN = [(0.0, "yuruyus"), (vb(12), "deniz"), (ST[1][0], "serit"), (vb(21), "pencere"), (ST[2][0], "geri"),
        (vb(29), "dalga"), (ST[3][0], "izgara"), (vb(37), "sarilma"), (ST[4][0], "iris"), (vb(44), "kuslar"),
        (ST[5][0], "final")]
SATIR_BAS = {a for a, _, _ in ST[1:]}
RNG = np.random.default_rng(11)
PATLA = (RNG.normal(0, 1, (70, 2)) * [340, 260] + [0, -120]).astype(np.float32)
KUS = (np.c_[RNG.uniform(-0.1, 1.0, 46) * W, RNG.uniform(0.55, 1.05, 46) * H]).astype(np.float32)
KUS_V = np.c_[RNG.uniform(80, 200, 46), RNG.uniform(-260, -120, 46)].astype(np.float32)
UFUK = np.c_[np.linspace(-0.1, 1.1, 40) * W, np.full(40, 0.415 * H)].astype(np.float32)
SERIT_X = [W / 3, 2 * W / 3]


def sahne(i, t):
    a = PLAN[i][0]; b = PLAN[i + 1][0] if i + 1 < len(PLAN) else SURE
    tur = PLAN[i][1]; g, u = t - a, (t - a) / (b - a)
    v = vurus(t); P, op = None, 1.0
    if tur == "yuruyus":      # kıyıda yürüyen adam; kapaktaki S kıvrımı noktalarla çizilir
        fr = k("35897", g, mx=0.42, my=0.5, z=1.05 + 0.06 * u)
        P, op = dizi(YOL[0], 0, ease(g / 2.2))
    elif tur == "deniz":      # gün batımında denizin üstünde alçak uçuş; ufukta noktalar akar
        fr = k("44370", g, mx=0.55, my=0.45, z=1.1 - 0.06 * u)
        kay = (g * 260) % (W * 1.2 / 39)
        P = UFUK + [-kay, 0]; P = P[(P[:, 0] > -20) & (P[:, 0] < W + 20)]
        op = np.clip(1 - np.abs(P[:, 0] - W / 2) / (W * 0.6), 0, 1) * ease(g / 0.5)
    elif tur == "serit":      # telefon kulübesi üçlemesi; ek yerlerinden noktalar yağar
        fr = np.zeros((H, W, 3), np.float32); sw = W // 3
        for j, (ad, mx) in enumerate([("100859", 0.5), ("100869", 0.47), ("2541", 0.52)]):
            gg = ease((g - j * B) / 0.35)
            if gg <= 0:
                continue
            p = k(ad, g, sw, H, mx, 0.5, 1.0 + 0.06 * u)
            off = int((1 - gg) * H * (1 if j % 2 else -1))
            p = np.roll(p, off, 0)
            if off > 0: p[:off] = 0
            elif off < 0: p[off:] = 0
            fr[:, j * sw:(j + 1) * sw] = p
        ys = (np.arange(24) * 90 + g * 520) % (H + 200) - 100
        P = np.vstack([np.c_[np.full(24, x), ys + j * 45] for j, x in enumerate(SERIT_X)]).astype(np.float32)
        op = ease(g / 0.6) * np.clip(1 - np.abs(P[:, 1] - H / 2) / (H * 0.55), 0, 1)
    elif tur == "pencere":    # pencerede gün batımı; nokta yok, yalnız yavaş yaklaşma
        fr = k("25145", g, mx=0.36, my=0.5, z=1.05 + 0.12 * ease(u))
    elif tur == "geri":       # "dönemedim": dalgalar bir kez geri sarılmaya çalışır, takılır, geri dönemez
        if g < 1.3:   d = g
        elif g < 1.9: d = 1.3 - (g - 1.3) * 1.6
        elif g < 2.2: d = 0.34
        else:         d = 0.34 + (g - 2.2) * 0.5
        fr = k("35889", d, mx=0.66, my=0.5, z=1.04)
        hed = 0.93 * ease(g / 1.3) if g < 1.3 else 0.93 - 0.3 * ease((g - 1.3) / 0.6)
        P, op = dizi(YOL[2], 0, hed)
    elif tur == "dalga":      # dalga kayaya çarpar; noktalar çarpma anında dağılır
        fr = k("9294", g, mx=0.42, my=0.55, z=1.06)
        gg = ease(g / 1.2)
        P = np.array([W * 0.5, H * 0.6], np.float32) + PATLA * gg + [0, 300 * g * g]
        op = np.clip(1 - g / 1.7, 0, 1) * np.ones(len(P))
    elif tur == "izgara":     # anılar vuruşlarda tek tek yerine oturur; noktalar ek yerlerini bir kez çizer
        fr = np.zeros((H, W, 3), np.float32); tw, th = W // 2 - 6, H // 2 - 6
        for j, (ad, mx) in enumerate([("101211", 0.55), ("100953", 0.5), ("18308", 0.42), ("44474", 0.55)]):
            gg = ease((g - j * B) / 0.3)
            if gg <= 0:
                continue
            x0 = (j % 2) * (W // 2) + 3; y0 = (j // 2) * (H // 2) + 3
            p = k(ad, g, tw, th, mx, 0.5, 1.0 + 0.05 * u)
            s = 0.85 + 0.15 * gg
            ph, pw = int(th * s), int(tw * s)
            p = cv2.resize(p, (pw, ph))
            yy0, xx0 = y0 + (th - ph) // 2, x0 + (tw - pw) // 2
            fr[yy0:yy0 + ph, xx0:xx0 + pw] = p * gg
        haci = np.vstack([np.linspace((W / 2, 20), (W / 2, H - 20), 34), np.linspace((20, H / 2), (W - 20, H / 2), 20)])
        P, op = dizi(haci.astype(np.float32), 0, ease((g - 4 * B) / 0.8))
    elif tur == "sarilma":    # altın gün batımında sarılan çift; nokta yok
        fr = k("4664", g, mx=0.3, my=0.5, z=1.12 - 0.08 * ease(u))
    elif tur == "iris":       # dağın tepesindeki adam; daire noktalardan bir halka olarak açılır
        im = k("34041", g, mx=0.5, my=0.4, z=1.15 - 0.08 * u)
        r = ease(g / 0.9) * 1400
        m = np.zeros((H // 4, W // 4), np.float32); cv2.circle(m, (W // 8, int(H * 0.33) // 4), int(r / 4), 1, -1)
        fr = im * cv2.resize(cv2.GaussianBlur(m, (0, 0), 6), (W, H))[..., None]
        if r < 1300:
            n = 44; aci = np.linspace(0, 2 * math.pi, n, endpoint=False) + g
            P = np.c_[W / 2 + r * np.cos(aci), H * 0.33 + r * np.sin(aci)].astype(np.float32)
            op = np.clip(1 - r / 1300, 0, 1) * np.ones(n)
    elif tur == "kuslar":     # gün batımında martılar; noktalar onlarla birlikte havalanır
        fr = k("9317", g, mx=0.5, my=0.5, z=1.0 + 0.04 * u)
        P = KUS + KUS_V * g
        op = np.clip(g / 0.4, 0, 1) * np.clip(1 - g / 2.4, 0, 1) * np.ones(len(P))
    else:                     # "görmem yine": noktalar kapaktaki yerlerine uçar, arka plan albüm kapağına döner
        fr = k("4119", g, mx=0.5, my=0.5, z=1.04 + 0.05 * u)
        kg = ease_io((t - (KAPAK_TAM - 1.1)) / 1.1)
        if kg > 0:
            fr = fr * (1 - kg) + KAPAK * kg
        P0 = YOL[5]
        if t < KAPAK_GIR:
            P, op = dizi(P0, 0, ease(g / 2.3))
        else:
            n = min(len(P0), NH)
            gec = np.array([ease_io((t - KAPAK_GIR - 0.012 * j) / 1.3) for j in range(n)])[:, None]
            P = P0[:n] * (1 - gec) + HEDEF[:n] * gec + np.sin(gec * math.pi) * np.array([[0, -90]], np.float32)
            op = np.ones(n)
            if t > KAPAK_TAM:
                v *= 0.5
    if P is not None and len(P):
        nokta_ciz(fr, P, op, v, tohum=i, t=t)
    return fr


def kare(f):
    t = f / FPS
    i = max(j for j, s in enumerate(PLAN) if s[0] <= t)
    fr = sahne(i, t)
    g = t - PLAN[i][0]
    if i > 0 and g < 0.1:                        # dize başında güçlü, vuruş kesmesinde hafif ışık
        fl = (1 - g / 0.1) * (0.5 if PLAN[i][0] in SATIR_BAS else 0.18)
        fr = fr * (1 - fl) + 255 * fl
    soz(fr, t)
    ko = 0.8 * (1 - ease_io((t - (KAPAK_TAM - 1.2)) / 0.8))
    if ko > 0:
        yapistir(fr, KUNYE, np.array([235, 225, 215], np.float32), 0, int(H * 0.715) - 30, ko)
    son_yazi(fr, t)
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
