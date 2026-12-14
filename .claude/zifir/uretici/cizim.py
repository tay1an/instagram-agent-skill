"""Elle çizilmiş (kodla çizilen) vitray masal reeli. Stok görüntü yok: aynadaki yüz, siluetler, yürüyen adamlar
hepsi çizim; üstüne sabit Voronoi hücreleriyle vitray dokusu. Altyazı/künye/ayna duvarı mozaik.py ile ortak.
Tarif: {"ses","t0","animasyon_fps","planlar":[{"sahne": ayna|gulus|golge|vazgec|bos, "sure", ...}],"yazilar":[...]}
Kullanım: cizim.py tarif.json çıktı.mp4 [kucuk]
"""
import json, math, os, subprocess, sys
ARGS = sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import cv2  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
import mozaik as M  # noqa: E402
R = M.R
W, H, FPS = M.W, M.H, M.FPS
CW, CH = 2 * M.AY_R[0], 2 * M.AY_R[1]          # aynanın içi (yansıma tuvali)
S = 2                                          # süper örnekleme (yumuşak kenar)
KONTUR = (30, 20, 14); TEN = (214, 170, 110); TEN_G = (178, 128, 74); SAC = (48, 30, 20)
GOMLEK = (118, 78, 46); KREM = (246, 232, 200); DUDAK = (128, 70, 48)


def yumusak(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def kf(liste, t, vars=0.0):
    """[[t, değer], ...] anahtar kareler arasında yumuşak geçiş."""
    if not liste:
        return vars
    if t <= liste[0][0]:
        return liste[0][1]
    for (a, va), (b, vb) in zip(liste, liste[1:]):
        if t <= b:
            return va + (vb - va) * yumusak((t - a) / (b - a))
    return liste[-1][1]


def kirpma(t, anlar, yavaslar=()):
    k = 0.0
    for a in anlar:                                   # hızlı göz kırpma: 0.26 sn
        u = (t - a) / 0.26
        if 0 <= u <= 1:
            k = max(k, 1 - abs(2 * u - 1))
    for a, d, kal in yavaslar:                        # yavaş kapan (kal: kapalı kalma süresi)
        if a <= t:
            if t < a + d:
                k = max(k, yumusak((t - a) / d))
            elif t < a + d + kal:
                k = 1.0
            elif t < a + 2 * d + kal:
                k = max(k, 1 - yumusak((t - a - d - kal) / d))
    return k


def elips(cx, cy, rx, ry, n=64, a0=0, a1=360):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


def dondur(pts, ox, oy, aci, olc=1.0, dx=0, dy=0):
    c, s = math.cos(math.radians(aci)), math.sin(math.radians(aci))
    return [(ox + dx + olc * ((x - ox) * c - (y - oy) * s), oy + dy + olc * ((x - ox) * s + (y - oy) * c)) for x, y in pts]


def sk(pts, k=S):
    return [(x * k, y * k) for x, y in pts]


# ----------------------------------------------------------------- aynadaki yüz (önden)
def yuz_govde():
    """(oda arka planı float RGB, gövde RGBA) — süper örnekli tuvalde."""
    yy = np.linspace(0, 1, CH * S)[:, None, None]
    xx = np.linspace(-1, 1, CW * S)[None, :, None]
    ust, alt = np.array([92, 60, 38], np.float32), np.array([58, 38, 24], np.float32)
    bg = ust * (1 - yy) + alt * yy
    parl = np.exp(-(((xx) / 0.8) ** 2 + ((yy - 0.36) / 0.32) ** 2))
    bg = np.clip(bg + parl * np.array([60, 40, 22], np.float32), 0, 255)
    img = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.polygon(sk(elips(330, 1060, 400, 330)), fill=GOMLEK, outline=KONTUR, width=7 * S)
    d.polygon(sk([(268, 560), (392, 560), (400, 800), (260, 800)]), fill=TEN_G, outline=KONTUR, width=6 * S)
    d.polygon(sk([(240, 772), (330, 872), (300, 900), (210, 800)]), fill=(96, 62, 36), outline=KONTUR, width=6 * S)
    d.polygon(sk([(420, 772), (330, 872), (360, 900), (450, 800)]), fill=(96, 62, 36), outline=KONTUR, width=6 * S)
    return bg, np.asarray(img, np.float32)


def goz(boy_w, boy_h, gx, gy, kapak, kisik):
    """Tek göz: beyazı, irisi, kapağı; elips maskesiyle döner."""
    w, h = boy_w * S, boy_h * S
    im = Image.new("RGB", (w, h), KREM); d = ImageDraw.Draw(im)
    cx, cy = w / 2 + gx * S, h / 2 + gy * S
    r = 15 * S
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(92, 58, 34))
    d.ellipse([cx - 7 * S, cy - 7 * S, cx + 7 * S, cy + 7 * S], fill=KONTUR)
    d.ellipse([cx - 9 * S, cy - 9 * S, cx - 3 * S, cy - 3 * S], fill=(255, 250, 238))
    ust = kisik * 0.32
    alt_k = min(1.0, ust + kapak * (1 - ust))
    if alt_k > 0:
        ky = h * alt_k
        d.rectangle([0, 0, w, ky], fill=TEN)
        d.line([(0, ky), (w, ky)], fill=KONTUR, width=5 * S)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).ellipse([0, 0, w - 1, h - 1], fill=255)
    return im, m


def yuz_bas(p):
    """Baş katmanı (RGBA). p: kapak, gx, gy, kas (kaş kalkışı), endise, kisik, agiz."""
    img = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    kw = 7 * S
    for ex in (175, 485):                                                     # kulaklar
        d.ellipse(sk([(ex - 28, 372), (ex + 28, 488)]), fill=TEN, outline=KONTUR, width=kw)
        d.arc(sk([(ex - 14, 392), (ex + 14, 468)]), 100 if ex < 300 else -80, 260 if ex < 300 else 80,
              fill=TEN_G, width=5 * S)
    d.polygon(sk(elips(330, 430, 170, 225)), fill=TEN, outline=KONTUR, width=kw)
    d.arc(sk([(210, 470), (450, 660)]), 30, 150, fill=TEN_G, width=4 * S)          # çene gölgesi (sakalsız)
    sac = [(160, 410), (154, 320), (172, 248), (218, 202), (282, 178), (352, 176), (422, 190), (472, 226),
           (502, 290), (502, 410), (486, 332), (468, 292), (430, 266), (380, 258), (330, 268), (280, 258),
           (234, 270), (196, 300), (176, 340)]
    d.polygon(sk(sac), fill=SAC, outline=KONTUR, width=kw)
    for i in range(6):                                                         # saç tutamları
        x = 205 + i * 50
        d.line(sk([(x, 200 + abs(i - 2.5) * 10), (x + 22, 255)]), fill=(86, 54, 32), width=4 * S)
    kas, end = p.get("kas", 0), p.get("endise", 0)
    if kas > 3:
        for k in range(2):
            d.arc(sk([(262, 300 - kas + k * 18), (398, 360 - kas + k * 18)]), 200, 340, fill=TEN_G, width=4 * S)
    for x0, x1, y0, y1 in ((232, 306, 370, 362), (354, 428, 362, 370)):         # kaşlar
        ic = y1 if x0 < 300 else y0
        d.line(sk([(x0, y0 - kas + (0 if x0 < 300 else -end)), (x1, ic - kas - (end if x0 < 300 else 0))]),
               fill=SAC, width=15 * S, joint="curve")
    for ex in (272, 388):                                                       # gözler
        gw, gh = 82, 42
        im, m = goz(gw, gh, p.get("gx", 0), p.get("gy", 0), p.get("kapak", 0), p.get("kisik", 0))
        x0, y0 = (ex - gw // 2) * S, (412 - gh // 2) * S
        img.paste(im, (x0, y0), m)
        d.ellipse([x0, y0, x0 + gw * S - 1, y0 + gh * S - 1], outline=KONTUR, width=5 * S)
        d.arc(sk([(ex - 44, 384), (ex + 44, 420)]), 200, 340, fill=TEN_G, width=4 * S)   # kapak çizgisi
        d.arc(sk([(ex - 34, 416), (ex + 34, 452)]), 30, 150, fill=TEN_G, width=4 * S)    # göz altı
    d.line(sk([(334, 425), (350, 496)]), fill=TEN_G, width=6 * S)                         # burun
    d.arc(sk([(300, 488), (332, 520)]), 60, 200, fill=KONTUR, width=5 * S)
    d.arc(sk([(328, 488), (360, 520)]), -20, 120, fill=KONTUR, width=5 * S)
    ag = p.get("agiz", 0)
    d.ellipse(sk([(306, 562), (354, 584)]), fill=(176, 108, 78))
    d.line(sk([(300, 566 - ag * 4), (330, 568 + ag * 5), (360, 566 - ag * 4)]), fill=KONTUR, width=5 * S,
           joint="curve")
    return img


def el_ciz(d, t):
    """Aynaya dokunan el (t: 0 aşağıda görünmez .. 1 cama değdi)."""
    if t <= 0:
        return
    cx, cy = 470, 1150 - 430 * yumusak(t)
    for i, (fx, uz) in enumerate(((-58, 120), (-20, 145), (18, 140), (54, 115))):
        d.rounded_rectangle(sk([(cx + fx - 17, cy - 60 - uz), (cx + fx + 17, cy - 40)]), radius=17 * S,
                            fill=TEN, outline=KONTUR, width=6 * S)
    d.polygon(sk(dondur(elips(cx - 92, cy + 5, 22, 62), cx - 92, cy + 5, -35)), fill=TEN, outline=KONTUR,
              width=6 * S)
    d.polygon(sk(elips(cx, cy + 10, 88, 95)), fill=TEN, outline=KONTUR, width=6 * S)
    d.rectangle(sk([(cx - 60, cy + 70), (cx + 60, cy + 400)]), fill=GOMLEK, outline=KONTUR, width=6 * S)
    d.polygon(sk(elips(cx, cy + 10, 88, 95)), fill=TEN)
    d.arc(sk([(cx - 50, cy - 20), (cx + 50, cy + 60)]), 20, 160, fill=TEN_G, width=4 * S)


CERCEVE = (70, 42, 24)
PALET = {"gulus_bg": ((236, 208, 160), (226, 160, 96), 1150, (110, 70, 42), (70, 44, 28)), "gunes": (246, 226, 186),
         "golge_bg": ((214, 170, 110), (240, 196, 130), 860, (214, 172, 116), (190, 140, 86)), "golge": (132, 90, 56),
         "kucuk_adam": (40, 24, 16), "vazgec_bg": ((240, 214, 170), (214, 160, 100), 1360, (150, 100, 62), (96, 62, 38)),
         "parca_son": (190, 130, 70)}
GOVDE = None


def yansima(p, t):
    """Aynanın içi: (adamlı görüntü, boş oda, adam maskesi) CW x CH. Adam (gövde+baş) 'giris' ile kayabilir."""
    global GOVDE
    if GOVDE is None:
        GOVDE = yuz_govde()
    bg, govde = GOVDE
    y = {"kapak": kirpma(t, p.get("kirp", []), p.get("yavas_kirp", [])),
         "gx": kf(p.get("bakis_x"), t), "gy": kf(p.get("bakis_y"), t), "kas": kf(p.get("kas"), t),
         "endise": kf(p.get("endise"), t), "kisik": kf(p.get("kisik"), t), "agiz": kf(p.get("agiz"), t)}
    bas = np.asarray(yuz_bas(y), np.float32)
    aci = kf(p.get("egim"), t) + 1.2 * math.sin(t * 0.9)                    # nefes gibi hafif salınım
    olc = kf(p.get("yakin"), t, 1.0)
    gx, gy = kf(p.get("giris"), t) * S, kf(p.get("giris_y"), t) * S
    A = cv2.getRotationMatrix2D((330 * S, 700 * S), aci, olc)
    A[0, 2] += kf(p.get("kay"), t) * S + gx; A[1, 2] += 3 * S * math.sin(t * 1.3) + gy
    bas = cv2.warpAffine(bas, A, (CW * S, CH * S), flags=cv2.INTER_LINEAR)
    G = cv2.getRotationMatrix2D((330 * S, 700 * S), 0, olc); G[0, 2] += gx; G[1, 2] += gy
    g = cv2.warpAffine(govde, G, (CW * S, CH * S), flags=cv2.INTER_LINEAR)
    ag = g[..., 3:] / 255
    o = bg * (1 - ag) + g[..., :3] * ag
    a = bas[..., 3:] / 255
    o = o * (1 - a) + bas[..., :3] * a
    maske = np.maximum(ag, a)[..., 0]
    if p.get("el"):
        e0, e1 = p["el"]
        im = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)); el_ciz(ImageDraw.Draw(im), (t - e0) / (e1 - e0))
        o = np.asarray(im, np.float32)
    k = lambda x: cv2.resize(x, (CW, CH), interpolation=cv2.INTER_AREA)
    return k(o), k(bg), k(maske)


# ----------------------------------------------------------------- yardımcı: siluet, yürüyen adam
def gradyan(ust, alt, ufuk, zemin_ust, zemin_alt):
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    u = np.clip(yy / ufuk, 0, 1)
    gok = np.array(ust, np.float32) * (1 - u) + np.array(alt, np.float32) * u
    z = np.clip((yy - ufuk) / (H - ufuk), 0, 1)
    zem = np.array(zemin_ust, np.float32) * (1 - z) + np.array(zemin_alt, np.float32) * z
    return np.broadcast_to(np.where(yy < ufuk, gok, zem), (H, W, 3)).copy()


def profil(d, cx, cy, yon, olc, aci, renk, sac_uzun=False, kontur=True):
    """Yandan baş + omuz silüeti; yon=+1 sağa bakar."""
    f = lambda pts: [(cx + yon * (x - cx), y) for x, y in pts]
    bas = elips(cx, cy, 92 * olc, 112 * olc)
    burun = [(cx + 80 * olc, cy - 30 * olc), (cx + 124 * olc, cy + 22 * olc), (cx + 88 * olc, cy + 36 * olc)]
    cene = [(cx + 84 * olc, cy + 40 * olc), (cx + 98 * olc, cy + 52 * olc), (cx + 84 * olc, cy + 64 * olc),
            (cx + 92 * olc, cy + 84 * olc), (cx + 30 * olc, cy + 120 * olc), (cx - 10 * olc, cy + 100 * olc)]
    ox, oy = cx, cy + 130 * olc
    w = 0 if not kontur else 6 * S
    for parca in (bas, burun, cene):
        d.polygon(sk(dondur(f(parca), ox, oy, aci * yon)), fill=renk)
    if sac_uzun:
        sac = [(cx - 20 * olc, cy - 110 * olc), (cx - 105 * olc, cy - 40 * olc), (cx - 125 * olc, cy + 160 * olc),
               (cx - 150 * olc, cy + 330 * olc), (cx - 40 * olc, cy + 260 * olc), (cx + 20 * olc, cy)]
        d.polygon(sk(dondur(f(sac), ox, oy, aci * yon * 0.6)), fill=renk)
    d.polygon(sk(f([(cx - 45 * olc, cy + 60 * olc), (cx + 40 * olc, cy + 60 * olc), (cx + 50 * olc, cy + 190 * olc),
                    (cx - 55 * olc, cy + 190 * olc)])), fill=renk)
    d.polygon(sk(f([(cx - 60 * olc, cy + 170 * olc), (cx + 50 * olc, cy + 170 * olc), (cx + 170 * olc, cy + 260 * olc),
                    (cx + 215 * olc, cy + 380 * olc), (cx + 230 * olc, H), (cx - 260 * olc, H),
                    (cx - 245 * olc, cy + 360 * olc), (cx - 190 * olc, cy + 250 * olc)])), fill=renk)


def yuruyen(d, x, ayak, boy, faz, adim, renk):
    """Yandan yürüyen insan silüeti (sağa yürür)."""
    lw = max(4, int(0.085 * boy)) * S
    kalca, omuz = (x, ayak - 0.47 * boy), (x + 0.02 * boy, ayak - 0.80 * boy)
    for s in (1, -1):
        a = math.radians(adim * s * math.sin(faz))
        diz = (kalca[0] + math.sin(a) * 0.26 * boy, kalca[1] + math.cos(a) * 0.26 * boy)
        b = a - math.radians(max(0, -s * math.sin(faz)) * adim * 0.8)
        tab = (diz[0] + math.sin(b) * 0.25 * boy, diz[1] + math.cos(b) * 0.25 * boy)
        d.line(sk([kalca, diz, tab]), fill=renk, width=lw, joint="curve")
        d.line(sk([tab, (tab[0] + 0.07 * boy, tab[1])]), fill=renk, width=lw)
        k = math.radians(-adim * 0.8 * s * math.sin(faz))
        dir_ = (omuz[0] + math.sin(k) * 0.2 * boy, omuz[1] + math.cos(k) * 0.2 * boy)
        el = (dir_[0] + math.sin(k * 1.3) * 0.18 * boy, dir_[1] + math.cos(k * 1.3) * 0.18 * boy)
        d.line(sk([omuz, dir_, el]), fill=renk, width=int(lw * 0.8), joint="curve")
    d.line(sk([kalca, omuz]), fill=renk, width=int(lw * 1.9))
    r = 0.075 * boy
    hx, hy = omuz[0] + 0.02 * boy, omuz[1] - 0.085 * boy
    d.ellipse(sk([(hx - r, hy - r), (hx + r, hy + r)]), fill=renk)


def tuval_cik(img):
    return cv2.resize(np.asarray(img, np.float32), (W, H), interpolation=cv2.INTER_AREA)


# ----------------------------------------------------------------- sahneler
def sahne_gulus(p, t):
    T = p["sure"]
    bg = gradyan(*PALET['gulus_bg'])
    cv2.circle(bg, (540, 1090), 190, PALET['gunes'], -1, cv2.LINE_AA)
    img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).resize((W * S, H * S)); d = ImageDraw.Draw(img)
    gul = math.sin(t * 7) * 3 + 8                                          # kadının gülerken başı geriye
    profil(d, 300, 880, +1, 1.0, -gul, PALET.get('kadin', SAC), sac_uzun=True)
    for i in range(3):                                                     # kahkaha çizgileri
        a = math.radians(-60 + i * 30); r0 = 150 + 12 * math.sin(t * 7 + i)
        d.line(sk([(300 + 40 + r0 * math.cos(a), 840 + r0 * math.sin(a)),
                   (300 + 40 + (r0 + 45) * math.cos(a), 840 + (r0 + 45) * math.sin(a))]), fill=KREM, width=7 * S)
    sus = yumusak(t / (T * 0.75))
    profil(d, 780, 900, -1, 1.0, 10 * sus, PALET.get('adam', SAC))                            # adam başını eğer
    for i in range(3):                                                     # sesi: dalgalar küçülür, söner
        r = (40 + 34 * i) * (1 - sus)
        if r > 6 and i < 3 - int(sus * 3.2):
            d.arc(sk([(668 - r, 930 - r), (668 + r, 930 + r)]), 140, 220, fill=KREM, width=7 * S)
    return tuval_cik(img)


def sahne_golge(p, t):
    T = p["sure"]
    bg = gradyan(*PALET['golge_bg'])
    cv2.circle(bg, (930, 820), 95, PALET['gunes'], -1, cv2.LINE_AA)
    img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).resize((W * S, H * S)); d = ImageDraw.Draw(img)
    fx = 640 + 22 * t
    d.polygon(sk([(fx - 50, 1060), (fx + 40, 1060), (fx - 620, 1560), (fx - 980, 1500)]), fill=PALET['golge'])
    yuruyen(d, fx, 1060, 820, t * 3.0, 24, SAC)
    oran = yumusak(t / T)
    boy = 330 - 110 * oran
    x = fx - 520 + 40 * t - 30 * oran
    yuruyen(d, x, 1330 - 40 * oran, boy, t * 3.0, 24 - 16 * oran, PALET['kucuk_adam'])
    return tuval_cik(img)


VAZ = None


def sahne_vazgec(p, t, lbl):
    global VAZ
    T = p["sure"]
    if VAZ is None:
        bg = gradyan(*PALET['vazgec_bg'])
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        bg += (np.exp(-(((xx - 1000) / 380) ** 2 + ((yy - 700) / 520) ** 2)) * 30)[..., None] * np.array([1, 0.9, 0.6])
        im = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(im)
        cx = 460
        d.polygon(sk(elips(cx, 560, 78, 96)), fill=255)
        d.rectangle(sk([(cx - 30, 640), (cx + 30, 700)]), fill=255)
        d.polygon(sk([(cx - 150, 700), (cx + 150, 700), (cx + 120, 1050), (cx - 120, 1050)]), fill=255)
        d.line(sk([(cx - 150, 712), (cx - 175, 900), (cx - 160, 1060)]), fill=255, width=58 * S, joint="curve")
        d.line(sk([(cx + 150, 712), (cx + 250, 860), (cx + 380, 880)]), fill=255, width=58 * S, joint="curve")
        d.line(sk([(cx - 60, 1040), (cx - 70, 1360)]), fill=255, width=80 * S)
        d.line(sk([(cx + 60, 1040), (cx + 70, 1360)]), fill=255, width=80 * S)
        maske = cv2.resize(np.asarray(im, np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA)
        hs = np.unique(lbl[maske > 0.5])
        mer = np.zeros((lbl.max() + 1, 2), np.float32); say = np.bincount(lbl.ravel(), minlength=lbl.max() + 1)
        mer[:, 0] = np.bincount(lbl.ravel(), xx.ravel(), lbl.max() + 1) / np.maximum(say, 1)
        mer[:, 1] = np.bincount(lbl.ravel(), yy.ravel(), lbl.max() + 1) / np.maximum(say, 1)
        rng = np.random.default_rng(5)
        anahtar = mer[hs, 0] * 1.0 - mer[hs, 1] * 0.25 + rng.normal(0, 90, len(hs))   # sağ üstten başlar
        hs = hs[np.argsort(-anahtar)]
        sira = np.full(lbl.max() + 1, 10 ** 9); sira[hs] = np.arange(len(hs))
        hiz = rng.uniform(60, 160, (len(hs), 2)) * [1.4, -0.6]
        VAZ = (bg, maske, hs, sira, mer, hiz, rng.uniform(0, 6.3, len(hs)))
    bg, maske, hs, sira, mer, hiz, faz = VAZ
    oran = 0.55 * yumusak(t / (T * 0.95))
    n = int(oran * len(hs))
    m = maske * (sira[lbl] >= n)
    o = bg * (1 - m[..., None]) + np.array(PALET.get('vazgec_adam', SAC), np.float32) * m[..., None]
    im = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for i in range(n):                                                     # kopan parçalar ışığa uçar
        td = (i / max(1, len(hs))) / 0.55 * T * 0.95
        u = max(0.0, t - td)
        x, y = mer[hs[i]] + hiz[i] * u + [0, -40 * u * u]
        if x > W + 20 or y < -20:
            continue
        r = 9 - min(6, u * 3); a = faz[i] + u * 3
        tri = [(x + r * math.cos(a + k * 2.1), y + r * math.sin(a + k * 2.1)) for k in range(3)]
        sol = min(1.0, u / 2.5)
        renk = tuple(int(c * (1 - sol) + kc * sol) for c, kc in zip(SAC, PALET['parca_son']))
        d.polygon(tri, fill=renk)
    return np.asarray(im, np.float32)


AYNA = None
MER = None


def sahne_ayna(p, t, pj, lbl, sira):
    """Ayna + yansıma. Eksilen parçalar adamdan kopar (arkadaki oda görünür), cam sağlam kalır."""
    global AYNA, MER
    if AYNA is None:
        AYNA = M.ayna_sahnesi()
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); n = lbl.max() + 1
        say = np.maximum(np.bincount(lbl.ravel(), minlength=n), 1)
        MER = np.stack([np.bincount(lbl.ravel(), xx.ravel(), n) / say, np.bincount(lbl.ravel(), yy.ravel(), n) / say], 1)
    duvar, cam, ic, cer = AYNA
    o = duvar.copy()
    x0, y0 = int(M.AY_C[0] - M.AY_R[0]), int(M.AY_C[1] - M.AY_R[1])
    tam = np.zeros_like(o); oda = np.zeros_like(o); adam = np.zeros((H, W), np.float32)
    if not p.get("bos"):
        r, b, m = yansima(p, t)
    else:
        _, b, m = yansima({}, 0); r = b; m = m * 0
    tam[y0:y0 + CH, x0:x0 + CW] = r; oda[y0:y0 + CH, x0:x0 + CW] = b; adam[y0:y0 + CH, x0:x0 + CW] = m

    def oran_(u):
        v = 0.0
        if p.get("kayip"):
            f0, f1 = p["kayip"]; v = f0 + (f1 - f0) * max(0, u) / p["sure"]
        if p.get("kaybol"):
            a0, a1 = p["kaybol"]; v = max(v, float(np.clip((u - a0) / (a1 - a0), 0, 1)))
        return v
    oran = oran_(t)
    if oran > 0:
        eks = (sira[lbl] < oran * len(sira)) & (adam > 0.5)
        tam[eks] = oda[eks]
    img = tam
    if oran > 0:                                                           # kopan parçalar düşer
        N = len(sira)
        once = max(oran_(t - 1.4), oran_(0))
        hiz = max(1e-6, (oran - oran_(t - 0.2)) / 0.2)
        ids = np.nonzero((sira < oran * N) & (sira >= once * N))[0]
        if len(ids):
            mx, my = MER[ids, 0].astype(int).clip(0, W - 1), MER[ids, 1].astype(int).clip(0, H - 1)
            ids = ids[adam[my, mx] > 0.5]
            im = Image.fromarray(np.clip(tam, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
            for c in ids:
                yas = min(1.4, (oran - sira[c] / N) / hiz)
                x, yv = MER[c]; rr = 8 - 3 * yas
                x += 25 * yas * math.sin(c); yv += 60 * yas + 220 * yas * yas
                a = c % 7 + yas * 4
                d.polygon([(x + rr * math.cos(a + q * 2.1), yv + rr * math.sin(a + q * 2.1)) for q in range(3)],
                          fill=TEN if c % 3 else SAC)
            img = np.asarray(im, np.float32)
    o[ic] = img[ic] * 0.88 + cam[ic] * 0.12
    o[cer] = CERCEVE
    z = kf(p.get("zoom"), t, 1.0)
    if z != 1.0:
        A = cv2.getRotationMatrix2D(M.AY_C, 0, z)
        o = cv2.warpAffine(o, A, (W, H), borderMode=cv2.BORDER_REFLECT)
    return o


def main(tarif, cikti, kucuk):
    if tarif.get("renkli"):
        import renkli
        renkli.uygula(sys.modules[__name__])
    bura = os.path.dirname(os.path.abspath(__file__))
    t0 = tarif["t0"]; sure = sum(p["sure"] for p in tarif["planlar"])
    lbl, sinir, sap = M.hucreler(tarif.get("hucre", 8500))
    doku = (1 + sap[lbl] * 0.55) * np.where(sinir, 0.8, 1.0)                 # vitray dokusu
    doku = doku.astype(np.float32)[..., None]
    yazilar = [(b, e, M.altyazi(s, w, tarif.get("yazi_boy", 84))) for b, e, s, w in tarif["yazilar"]]
    kunye = R.text_layer(tarif.get("kunye", "ZİFİR  —  YOLUN SONUNDA"), R.font(R.F_SANS, 30), 960, H * 0.93)
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{t0}", "-t", f"{sure}", "-i", os.path.join(bura, tarif["ses"]), "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.02,afade=t=out:st={sure - tarif.get('ses_sonu', 0.35)}:d={tarif.get('ses_sonu', 0.35)}",
        "-c:v", "libx264", "-preset", "slow", "-crf", "21" if kucuk else "17", "-maxrate", "9000k" if kucuk else "14000k",
        "-bufsize", "16000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    sira = np.random.default_rng(7).permutation(lbl.max() + 1)
    adim = max(1, round(FPS / tarif.get("animasyon_fps", 12)))
    j = 0
    for p in tarif["planlar"]:
        n = round(p["sure"] * FPS); taban = None
        for pj in range(n):
            u = j / FPS; t = pj / FPS
            if pj % adim == 0 or taban is None:
                tt = (pj // adim) * adim / FPS
                s = p["sahne"]
                if s == "ayna":
                    fr = sahne_ayna(p, tt, pj, lbl, sira)
                elif s == "gulus":
                    fr = sahne_gulus(p, tt)
                elif s == "golge":
                    fr = sahne_golge(p, tt)
                elif s == "vazgec":
                    fr = sahne_vazgec(p, tt, lbl)
                if tarif.get("tessera"):
                    import tessera
                    kaba = tessera.tesseralize(fr, tarif["tessera"], tohum=11)
                    if s == "ayna":
                        if not hasattr(main, "ince_m"):
                            ic = AYNA[2]
                            main.ince_m = cv2.GaussianBlur(cv2.erode(ic.astype(np.uint8), np.ones((15, 15))) * 1.0,
                                                           (0, 0), 2)[..., None]
                        ince = tessera.tesseralize(fr, tarif.get("tessera_ince", 10), tohum=13)
                        kaba = kaba * (1 - main.ince_m) + ince * main.ince_m
                    taban = kaba
                else:
                    taban = fr * doku
            out = taban.copy()
            if pj < 12:
                out *= 0.25 + 0.75 * (pj + 1) / 12
            for b, e, L in yazilar:
                if b <= u < e:
                    M.yaz(out, L, max(0, min(1, (u - b) / 0.45, (e - u) / 0.35)), 1.0)
            if u > sure - 3:
                R.comp_text(out, kunye, min(1, (u - sure + 3) / 0.4) * 0.9, (250, 240, 225))
            ff.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
            j += 1
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main(json.load(open(ARGS[0], encoding="utf-8")), ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
