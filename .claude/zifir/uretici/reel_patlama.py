"""Zifir — Yolun Sonunda "patlama" reel'i: 1. kıta son dizesi → 2. nakarat (84,40 → 107,90 sn).
"Bilemedim yine yine" karanlıkta yükselen fişeklerle gerilir; 2. nakarat girişinde (88,98) renk patlaması.
Renkli mürekkep/toz/duman/fişek/alev görüntüleri (marka/reklam içeren kare yok) + üretilmiş renk patlamaları ve vuruş halkaları. Nakaratta daha sık kesme.
Kullanım: reel_patlama.py out.mp4 [kucuk]  |  reel_patlama.py x "1.0,5.2" sheet.jpg
"""
import math, os, subprocess, sys
ARGS = sys.argv[1:]
BURA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURA)
import showreel_ys as R  # noqa: E402  (yardımcılar: kap, Klip, kelime_katman, yapistir, daktilo_satir, KAPAK)
import numpy as np, cv2  # noqa: E402

W, H, FPS = R.W, R.H, R.FPS
KLIP = os.environ.get("ZIFIR_KLIP4", "/tmp/claude-0/-home-user/790412a6-080e-5e4a-9304-6ee960951448/scratchpad/pt2")
T0, SURE = 84.40, 23.50
SATIR = [(84.44, 88.93, "Bilemedim yine yine"), (88.98, 93.43, "Yolun sonunda kendimi bile"),
         (93.48, 98.45, "Görmem görmem niye"), (98.50, 102.93, "Dönemedim bile bile"),
         (102.98, 107.85, "Çok özledim diye diye")]
ST = [(a - T0, b - T0, m) for a, b, m in SATIR]
RENK = [((255, 245, 225), (255, 200, 120)), ((255, 255, 255), (255, 80, 200)), ((140, 255, 255), (60, 120, 255)),
        ((255, 250, 120), (255, 110, 40)), ((255, 170, 255), (150, 80, 255))]
SOZ_Y = [0.62, 0.62, 0.20, 0.66, 0.11]
GIRIS = ["bulanik", "kucul", "kay", "dus", "yuksel"]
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


K = {ad: Klip(ad, b, h) for ad, b, h in [("fisek_altin", 3.0, 1.0), ("fisek_kirmizi", 7.6, 1.0), ("murekkep", 1.0, 1.0),
                                         ("toz_dikey", 0.0, 0.8), ("neon_su", 4.0, 1.0),
                                         ("toz_ayna", 0.2, 0.8), ("duman", 8.0, 1.0), ("alev", 1.0, 1.0),
                                         ("mor_toz", 0.0, 1.0), ("fisek_gok", 1.0, 1.0)]}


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
KAPAK_GIR, YAZI_T = 21.0, 21.2


def son_yazi(fr, t):
    g = t - YAZI_T
    if g < 0:
        return
    hiz = 0.03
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
def yakin(x):                    # x'e en yakın vuruş
    return min((vb(k) for k in range(-2, 50)), key=lambda v: abs(v - x))


D = ST[1][0]                     # nakarat patlaması
PLAN = [(0.0, "fisek_altin"), (yakin(2.3), "fisek_kirmizi"),
        (D, "murekkep"), (yakin(D + 1.2), "toz_dikey"), (yakin(D + 2.4), "duman"),
        (ST[2][0], "neon_su"), (yakin(ST[2][0] + 2.4), "toz_ayna"),
        (ST[3][0], "alev"), (yakin(ST[3][0] + 2.3), "mor_toz"),
        (ST[4][0], "fisek_gok")]
SATIR_BAS = {a for a, _, _ in ST[1:]}

# ---------- üretilmiş renk patlamaları ----------
PALET = [np.array(c, np.float32) for c in [(255, 40, 160), (40, 230, 255), (255, 230, 40), (255, 120, 20), (170, 60, 255), (60, 255, 140)]]
PRNG = np.random.default_rng(23)


def patlama_yap(t0, x, y, n, hiz, omur, renkler):
    ang = PRNG.uniform(0, 2 * math.pi, n); sp = PRNG.uniform(0.35, 1.0, n) * hiz
    return dict(t0=t0, x=x, y=y, vx=np.cos(ang) * sp, vy=np.sin(ang) * sp, omur=omur,
                c=[renkler[j % len(renkler)] for j in range(n)], r=PRNG.uniform(3, 7, n))


PATLAMALAR = [patlama_yap(D - 0.02, W / 2, H * 0.45, 260, 1500, 1.6, PALET)]          # büyük nakarat patlaması
for a, _, _ in ST[2:]:
    PATLAMALAR.append(patlama_yap(a - 0.02, W * PRNG.uniform(0.3, 0.7), H * PRNG.uniform(0.35, 0.55), 150, 1100, 1.3,
                                  [PALET[PRNG.integers(6)], PALET[PRNG.integers(6)], PALET[PRNG.integers(6)]]))
for kk in range(60):                                                                  # nakaratta her 2 vuruşta küçük patlama
    tv = vb(kk)
    if D + 0.5 < tv < KAPAK_GIR and all(abs(tv - a) > 0.3 for a, _, _ in ST):
        if kk % 2 == 0:
            PATLAMALAR.append(patlama_yap(tv, W * PRNG.uniform(0.12, 0.88), H * PRNG.uniform(0.15, 0.85), 50, 650, 0.9,
                                          [PALET[PRNG.integers(6)], PALET[PRNG.integers(6)]]))
PATLAMALAR.append(patlama_yap(KAPAK_GIR + 0.6, W / 2, R.KAPAK_Y0 + W * 0.45, 200, 1200, 1.6, PALET[:4]))  # kapak patlaması


def patlamalar(fr, t):
    lay = np.zeros((H // 2, W // 2, 3), np.float32); var = False
    for p in PATLAMALAR:
        g = t - p["t0"]
        if not (0 <= g < p["omur"]):
            continue
        var = True
        a = (1 - g / p["omur"]) ** 1.5
        surt = (1 - math.exp(-g * 3.2)) / 3.2                          # hava sürtünmesi
        xs = p["x"] + p["vx"] * surt; ys = p["y"] + p["vy"] * surt + 260 * g * g
        for x, y, c, r in zip(xs, ys, p["c"], p["r"]):
            cv2.circle(lay, (int(x / 2), int(y / 2)), max(1, int(r * (1 - 0.5 * g / p["omur"]) / 2)),
                       (c * a / 255).tolist(), -1, cv2.LINE_AA)
        if g < 0.35:                                                     # şok halkası
            rr = int((80 + 1400 * g) / 2)
            cv2.circle(lay, (int(p["x"] / 2), int(p["y"] / 2)), rr, (p["c"][0] * (1 - g / 0.35) * 0.8 / 255).tolist(),
                       max(1, int(6 * (1 - g / 0.35))), cv2.LINE_AA)
    if not var:
        return
    core = cv2.resize(lay, (W, H)); glow = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 6), (W, H))
    halo = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 18), (W, H))
    fr += (core * 1.3 + glow * 2.2 + halo * 1.6) * 255


def sahne(i, t):
    a = PLAN[i][0]; b = PLAN[i + 1][0] if i + 1 < len(PLAN) else SURE
    tur = PLAN[i][1]; g, u = t - a, (t - a) / (b - a); kiv = 0.0
    if tur == "fisek_altin":    # karanlıkta seyrek altın fişekler; gerilim
        fr = k("fisek_altin", g, mx=0.5, my=0.5, z=1.1 + 0.05 * u)
    elif tur == "fisek_kirmizi":  # yükselen fişek izleri, patlamadan hemen önce; kamera içeri çekilir
        fr = k("fisek_kirmizi", g, mx=0.45, my=0.45, z=1.0 + 0.25 * u ** 2)
    elif tur == "murekkep":     # NAKARAT: turuncu-mavi mürekkep patlaması
        fr = k("murekkep", g, mx=0.5, my=0.5, z=1.25 - 0.15 * ease(u))
    elif tur == "toz_dikey":    # pembe-mor toz patlaması (dikey)
        fr = k("toz_dikey", g, mx=0.5, my=0.55, z=1.0 + 0.05 * u)
    elif tur == "neon_su":      # suda patlayan neon pembe-sarı
        fr = k("neon_su", g, mx=0.5, my=0.5, z=1.1 + 0.05 * u)
    elif tur == "toz_ayna":     # aynalı toz patlaması
        fr = k("toz_ayna", g, mx=0.5, my=0.5, z=1.0 + 0.05 * u)
    elif tur == "duman":        # renkli duman bombalarıyla koşan gençler
        fr = k("duman", g, mx=0.45, my=0.5, z=1.08); kiv = 0.6
    elif tur == "alev":         # pembe-mavi alevler
        fr = k("alev", g, mx=0.5, my=0.55, z=1.1 + 0.06 * u); kiv = 0.8
    elif tur == "mor_toz":      # ağır çekim mor toz
        fr = k("mor_toz", g, mx=0.4, my=0.5, z=1.05 + 0.06 * u)
    else:                       # gökyüzünü dolduran fişekler → albüm kapağı
        fr = k("fisek_gok", g, mx=0.5, my=0.5, z=1.1)
        kg = ease_io((t - KAPAK_GIR) / 0.8)
        if kg > 0:
            fr = fr * (1 - kg) + R.KAPAK * kg
    return fr, kiv


def rgb_kay(fr, m):
    """Nakarat girişinde kısa renk kanalı kayması (efekt, filtre değil)."""
    if m <= 0:
        return fr
    d = int(18 * m)
    out = fr.copy(); out[:, d:, 0] = fr[:, :-d, 0]; out[:, :-d, 2] = fr[:, d:, 2]
    return out


def kare(f):
    t = f / FPS
    i = max(j for j, s in enumerate(PLAN) if s[0] <= t)
    fr, kiv = sahne(i, t)
    v = vurus_t(t)
    fr *= 1 + 0.06 * v                           # vuruşta hafif nefes (ışık, renk değil)
    kivilcim(fr, t, kiv)
    patlamalar(fr, t)
    if D - 0.02 <= t < D + 0.35:                 # nakarat: renkli flaş + kanal kayması
        gg = (t - D + 0.02) / 0.37
        fr = rgb_kay(fr, 1 - gg)
        fr = fr * (1 - 0.6 * (1 - gg)) + np.array([255, 120, 220], np.float32) * 0.6 * (1 - gg)
    elif t < D:                                  # öncesinde vuruşla artan nabız
        fr *= 1 + 0.12 * v * (t / D)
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
