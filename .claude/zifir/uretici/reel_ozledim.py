"""Zifir — Yolun Sonunda "özledim" reel'i: 1. kıta sonu → nakarat girişi (16,15 → 39,85 sn).
Yılbaşı gecesi şehir kutluyor, o yalnız. Dize başlarında ve vuruşlarda kesme; her klip bir kez.
Üst/alt bölünmüş "o / ben" kareleri, vuruşta yükselen kıvılcımlar. Sonda albüm kapağı + daktilo platform yazısı.
Kullanım: reel_ozledim.py out.mp4 [kucuk]  |  reel_ozledim.py x "1.0,5.2" sheet.jpg
"""
import math, os, subprocess, sys
ARGS = sys.argv[1:]
BURA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURA)
import showreel_ys as R  # noqa: E402  (yardımcılar: kap, Klip, kelime_katman, yapistir, daktilo_satir, KAPAK)
import numpy as np, cv2  # noqa: E402

W, H, FPS = R.W, R.H, R.FPS
KLIP = os.environ.get("ZIFIR_KLIP2", "/tmp/claude-0/-home-user/790412a6-080e-5e4a-9304-6ee960951448/scratchpad/oz")
T0, SURE = 16.15, 23.70
SATIR = [(16.22, 20.93, "Bi bilsen ah ne çok özledim seni"), (20.98, 25.63, "Diyemedim niye niye"),
         (25.68, 30.25, "Bilemedim yine yine"), (30.30, 34.79, "Yolun sonunda kendimi bile"),
         (34.84, 39.81, "Görmem görmem niye")]
ST = [(a - T0, b - T0, m) for a, b, m in SATIR]
RENK = [((255, 236, 200), (255, 150, 170)), ((190, 225, 255), (120, 150, 255)), ((255, 220, 120), (255, 90, 80)),
        ((255, 200, 240), (200, 120, 255)), ((255, 230, 160), (255, 140, 60))]
SOZ_Y = [0.60, 0.50, 0.66, 0.62, 0.11]
GIRIS = ["yuksel", "bulanik", "kay", "kucul", "dus"]
ease, ease_io = R.ease, R.ease_io


def vurus_t(t):
    return math.exp(-((t + T0 - R.BEAT0) % R.B) * 7)


def vb(k):                       # k. vuruş (0 ≈ video başı)
    return (R.BEAT0 - T0) % R.B + k * R.B


class Klip(R.Klip):
    def __init__(self, ad, bas=0.0, hiz=1.0):
        self.cap = cv2.VideoCapture(os.path.join(KLIP, f"{ad}.mp4"))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.bas, self.hiz, self.son, self.img = bas, hiz, -9, None


K = {ad: Klip(ad, b, h) for ad, b, h in [("49878", 2.0, 1.0), ("100938", 1.0, 1.0), ("33379", 1.0, 0.8), ("99834", 3.0, 1.0),
                                         ("46707", 4.0, 0.9), ("4155", 26.0, 1.0), ("45743", 0.0, 1.0), ("100947", 2.0, 1.0),
                                         ("100950", 0.5, 1.0), ("4840", 3.0, 1.0), ("9782", 10.0, 1.0)]}


def k(ad, g, w=W, h=H, mx=0.5, my=0.5, z=1.0):
    return R.kap(K[ad].kare(g), w, h, mx, my, z)


# ---------- sözler ----------
SOZ = []
for si, (a, b, m) in enumerate(ST):
    kel = m.split(" ")
    imgs = [R.kelime_katman(s, 108, RENK[si]) for s in kel]
    soyle = max(0.9, (b - a) * 0.55)
    harf = np.cumsum([0] + [len(s) for s in kel[:-1]]) / max(1, sum(len(s) for s in kel))
    zam = [a + h * soyle for h in harf]
    satirlar, cur, cw = [], [], 0
    for i, (al, _) in enumerate(imgs):
        if cur and cw + al.shape[1] > 960:
            satirlar.append(cur); cur, cw = [], 0
        cur.append(i); cw += al.shape[1] - 26
    satirlar.append(cur)
    yer, y = {}, int(H * SOZ_Y[si]) - len(satirlar) * 66
    for s in satirlar:
        tw = sum(imgs[i][0].shape[1] - 26 for i in s); x = W / 2 - tw / 2
        for i in s:
            yer[i] = (x, y); x += imgs[i][0].shape[1] - 26
        y += 130
    SOZ.append((a, b, imgs, zam, yer))


def soz(fr, t):
    for si, (a, b, imgs, zam, yer) in enumerate(SOZ):
        bit = b
        if not (a - 0.05 <= t < bit - 0.08):
            continue
        cik = np.clip((bit - 0.08 - t) / 0.22, 0, 1); tur = GIRIS[si]
        for i, (al, col) in enumerate(imgs):
            g = t - zam[i]
            if g < 0:
                continue
            e = ease(g / 0.45); s, ox, oy, bl = 1.0, 0.0, 0.0, 0
            if tur == "kay":
                ox = (1 - e) * (240 if i % 2 == 0 else -240)
            elif tur == "dus":
                oy = -(1 - e) * 170
            elif tur == "bulanik":
                bl = int(18 * (1 - e))
            elif tur == "kucul":
                s = 1 + 0.9 * (1 - e)
            else:
                oy = (1 - ease(g / 0.8)) * 90
            op = min(1, g * (3 if tur in ("bulanik", "yuksel") else 8)) * cik
            x, y = yer[i]; al2, col2 = al, col
            if abs(s - 1) > 0.01:
                al2 = cv2.resize(al, None, fx=s, fy=s); col2 = cv2.resize(col, (al2.shape[1], al2.shape[0]))
            if bl > 0:
                al2 = cv2.GaussianBlur(al2, (0, 0), bl)
            dx, dy = (al2.shape[1] - al.shape[1]) / 2 - ox, (al2.shape[0] - al.shape[0]) / 2 - oy
            R.yapistir(fr, cv2.GaussianBlur(al2, (0, 0), 14), np.zeros(3, np.float32), x - dx, y - dy + 8, op * 0.85)
            R.yapistir(fr, cv2.GaussianBlur(al2, (0, 0), 22), np.array(RENK[si][1], np.float32), x - dx, y - dy, op * 0.35)
            R.yapistir(fr, al2, col2, x - dx, y - dy, op)


# ---------- kıvılcımlar: her vuruşta alttan bir avuç yükselir ----------
RNG = np.random.default_rng(7)
KIV = []
for kk in range(-1, 44):
    n = 14
    KIV.append((vb(kk), RNG.uniform(0.05, 0.95, n) * W, RNG.uniform(-60, 60, n), RNG.uniform(-520, -280, n),
                RNG.integers(0, 3, n)))
KIV_RENK = [np.array(c, np.float32) for c in [(255, 210, 140), (255, 160, 120), (255, 240, 220)]]


def kivilcim(fr, t, guc):
    if guc <= 0:
        return
    lay = np.zeros((H // 2, W // 2, 3), np.float32)
    for t0, xs, vx, vy, cs in KIV:
        g = t - t0
        if not (0 <= g < 1.6):
            continue
        a = (1 - g / 1.6) * guc
        for x, ux, uy, c in zip(xs, vx, vy, cs):
            px, py = x + ux * g, H * 1.02 + uy * g + 120 * g * g
            cv2.circle(lay, (int(px / 2), int(py / 2)), 2, (KIV_RENK[c] * a / 255).tolist(), -1, cv2.LINE_AA)
    core = cv2.resize(lay, (W, H)); glow = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 5), (W, H))
    fr += (core * 1.2 + glow * 2.2) * 255


# ---------- son ----------
SON1 = R.daktilo_satir("SPOTIFY'DA, YOUTUBE MUSIC'TE", 40, 9)
SON2 = R.daktilo_satir("VE TÜM PLATFORMLARDA", 72, 6)
KAPAK_GIR, YAZI_T = 20.6, 21.3


def son_yazi(fr, t):
    g = t - YAZI_T
    if g < 0:
        return
    hiz = 0.04
    for satir, y, renk, gec in ((SON1, R.KAPAK_Y0 + W + 70, np.array([245, 232, 205], np.float32), 0.0),
                                (SON2, R.KAPAK_Y0 + W + 150, np.array([255, 196, 110], np.float32), len(SON1) * hiz + 0.08)):
        for j, (al, x) in enumerate(satir):
            if al is None:
                continue
            gg = g - gec - j * hiz
            if gg < 0:
                break
            op = min(1, gg / 0.05); vur = int(6 * math.exp(-gg * 30))
            R.yapistir(fr, cv2.GaussianBlur(al, (0, 0), 10), np.zeros(3, np.float32), x, y + 6, op * 0.8)
            R.yapistir(fr, cv2.GaussianBlur(al, (0, 0), 16), np.array([255, 150, 60], np.float32), x, y, op * 0.5)
            R.yapistir(fr, al, renk, x, y + vur, op)


# ---------- kurgu ----------
PLAN = [(0.0, "sehir"), (vb(4), "adimlar"), (ST[1][0], "bolunmus"), (vb(12), "yagmur"), (ST[2][0], "fisek"),
        (vb(20), "cift_fisek"), (ST[3][0], "cift"), (vb(28), "golgeler"), (ST[4][0], "gunbatimi"), (vb(33), "kuslar")]
SATIR_BAS = {a for a, _, _ in ST[1:]}


def bolunmus(ust, alt, ayrac_y, ayrac_op):
    fr = np.empty((H, W, 3), np.float32); y = int(ayrac_y)
    fr[:y] = ust[:y]; fr[y:] = alt[y:]
    if ayrac_op > 0:
        band = np.exp(-((np.arange(H) - y) / 6.0) ** 2)[:, None, None]
        fr += band * np.array([255, 220, 170], np.float32) * ayrac_op
    return fr


def sahne(i, t):
    a = PLAN[i][0]; b = PLAN[i + 1][0] if i + 1 < len(PLAN) else SURE
    tur = PLAN[i][1]; g, u = t - a, (t - a) / (b - a); kiv = 0.0
    if tur == "sehir":          # gece şehir, yukarıdan; yavaşça içine düşülür
        fr = k("49878", g, mx=0.5, my=0.5, z=1.0 + 0.10 * ease(u))
    elif tur == "adimlar":      # ışıklı caddede yürüyen adımlar
        fr = k("100938", g, mx=0.5, my=0.5, z=1.02 + 0.03 * u); kiv = 0.6
    elif tur == "bolunmus":     # üstte o (yağmurlu cam), altta yağmurda bulanık ışıklar; ayraç aşağı süzülür
        ust = k("33379", g, W, H, mx=0.62, my=0.45, z=1.0)
        alt = k("99834", g, W, H, mx=0.5, my=0.5, z=1.05 + 0.05 * u)
        yy = H * (0.02 + 0.54 * ease(g / 0.7))
        fr = bolunmus(ust, alt, yy, 0.9)
    elif tur == "yagmur":       # o, yağmurda üşüyor; yavaş yaklaşma
        fr = k("46707", g, mx=0.5, my=0.42, z=1.08 + 0.08 * ease(u))
    elif tur == "fisek":        # sahilde kalabalık, havai fişekler; herkes kutluyor
        fr = k("4155", g, mx=0.42, my=0.5, z=1.05 - 0.04 * u); kiv = 1.0
    elif tur == "cift_fisek":   # fişeklerin önünde iki siluet
        fr = k("45743", g, mx=0.38, my=0.5, z=1.12 - 0.08 * ease(u)); kiv = 0.8
    elif tur == "cift":         # anı: şehir ışıklarında çift silueti; ayna gibi ikiye açılır
        im = k("100947", g, mx=0.5, my=0.5, z=1.02 + 0.06 * u)
        s = ease(g / 0.6)
        fr = im.copy()
        if s < 1:
            m = np.zeros((H, W, 1), np.float32); half = int(W / 2 * s)
            m[:, W // 2 - half:W // 2 + half] = 1
            fr = im * m
    elif tur == "golgeler":     # gece ışıkları önünde gölgeler
        fr = k("100950", g, mx=0.5, my=0.5, z=1.0 + 0.08 * u)
    elif tur == "gunbatimi":    # anı: gün batımında kollarını açan o
        fr = k("4840", g, mx=0.5, my=0.5, z=1.1 - 0.06 * u)
    else:                       # kuşlar gider; arka plan albüm kapağına döner
        fr = k("9782", g, mx=0.5, my=0.4, z=1.15)
        kg = ease_io((t - KAPAK_GIR) / 0.9)
        if kg > 0:
            fr = fr * (1 - kg) + R.KAPAK * kg
    return fr, kiv


def kare(f):
    t = f / FPS
    i = max(j for j, s in enumerate(PLAN) if s[0] <= t)
    fr, kiv = sahne(i, t)
    v = vurus_t(t)
    fr *= 1 + 0.06 * v                           # vuruşta hafif nefes (ışık, renk değil)
    kivilcim(fr, t, kiv)
    g = t - PLAN[i][0]
    if i > 0 and g < 0.1:
        fl = (1 - g / 0.1) * (0.5 if PLAN[i][0] in SATIR_BAS else 0.18)
        fr = fr * (1 - fl) + 255 * fl
    soz(fr, t)
    ko = 0.8 * (1 - ease_io((t - (KAPAK_GIR - 0.6)) / 0.6))
    if ko > 0:
        R.yapistir(fr, R.KUNYE, np.array([235, 225, 215], np.float32), 0, int(H * 0.80) - 30, ko)
    son_yazi(fr, t)
    if t < 0.15:
        fr *= t / 0.15 * 0.5 + 0.5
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
                           "-i", "-", "-ss", str(T0), "-t", str(SURE), "-i", R.SES,
                           "-af", f"afade=t=in:d=0.03,afade=t=out:st={SURE - 0.7}:d=0.7",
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
