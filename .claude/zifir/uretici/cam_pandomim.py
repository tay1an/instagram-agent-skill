"""Zifir — Uzak: 'Cam' pandomim animasyonu (sözsüz, siluet gölge tiyatrosu).
Adam görünmez cama çarpar, öbür yandaki 'kendisine' ulaşmaya çalışır; elleri değince cam aynaya döner.
Kullanım: cam_pandomim.py out.mp4 | cam_pandomim.py x "t1,t2" sheet.jpg
"""
import math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

BURA = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
SES = os.path.join(BURA, "uzak.m4a")
T0, SURE = 35.5, 30.0
NF = int(SURE * FPS)
rng = np.random.default_rng(5)

LACI = np.array([14, 18, 34], np.float32)
KREM = np.array([238, 228, 210], np.float32)
SICAK = np.array([255, 214, 160], np.float32)
VURGU = np.array([214, 120, 70], np.float32)

CAM_X = 540.0
ZEMIN_Y = 1260.0
# vücut ölçüleri
OLC = 1.5
UST_KOL, ALT_KOL, UYLUK, BALDIR, GOVDE, BAS_R = [int(v * OLC) for v in (92, 88, 112, 112, 175, 34)]
X_DUR = CAM_X - 235


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def ik(omuz, hedef, sag=True):
    """İki parçalı kol için ters kinematik: dirseği aşağı bükük çözüm. Döner: dirsek, el."""
    ox, oy = omuz; hx, hy = hedef
    dx, dy = hx - ox, hy - oy
    d = min(math.hypot(dx, dy), UST_KOL + ALT_KOL - 1)
    a = math.atan2(dy, dx)
    c = (UST_KOL ** 2 + d ** 2 - ALT_KOL ** 2) / (2 * UST_KOL * d)
    b = math.acos(max(-1, min(1, c)))
    a1 = a + (b if sag else -b)
    dir_ = (ox + UST_KOL * math.cos(a1), oy + UST_KOL * math.sin(a1))
    el = (ox + (UST_KOL + ALT_KOL) * math.cos(a) * d / (UST_KOL + ALT_KOL), oy + (UST_KOL + ALT_KOL) * math.sin(a) * d / (UST_KOL + ALT_KOL))
    return dir_, (ox + d * math.cos(a), oy + d * math.sin(a))


def bacak(kalca, aci1, aci2):
    """Açı: aşağıdan, + saat yönünün tersi (ekranda sağa)."""
    kx, ky = kalca
    diz = (kx + UYLUK * math.sin(math.radians(aci1)), ky + UYLUK * math.cos(math.radians(aci1)))
    a = aci1 + aci2
    ayak = (diz[0] + BALDIR * math.sin(math.radians(a)), diz[1] + BALDIR * math.cos(math.radians(a)))
    return diz, ayak


def kol_aci(omuz, aci1, aci2):
    ox, oy = omuz
    d = (ox + UST_KOL * math.sin(math.radians(aci1)), oy + UST_KOL * math.cos(math.radians(aci1)))
    a = aci1 + aci2
    return d, (d[0] + ALT_KOL * math.sin(math.radians(a)), d[1] + ALT_KOL * math.cos(math.radians(a)))


# ---------------- hikâye: zamana göre poz
def poz(t):
    """Soldaki adamın iskeleti. Döner: dict noktalar + ek olaylar."""
    o = {}
    # yürüyüş: 0 - 1.35 sn soldan cama doğru
    if t < 1.35:
        x = -40 + (X_DUR + 40) * (t / 1.35)
        faz = t * 2 * math.pi * 1.5
        sal = math.sin(faz)
        lean = 4
        kalca = (x, ZEMIN_Y - UYLUK - BALDIR + abs(math.sin(faz)) * -6)
        leg = ((-22 * sal, 18 * max(0, -sal)), (22 * sal, 18 * max(0, sal)))
        arm = ((22 * sal, -10), (-22 * sal, -10))
    elif t < 2.4:   # çarpma: geri sekme, kollar savrulur
        g = t - 1.35
        geri = math.sin(min(1, g / 0.25) * math.pi / 2) * 30 * math.exp(-g * 3)
        x = X_DUR - geri
        lean = -14 * math.exp(-g * 4) * math.cos(g * 18)
        kalca = (x, ZEMIN_Y - UYLUK - BALDIR)
        leg = ((-8, 4), (10, 4))
        sav = 60 * math.exp(-g * 3)
        arm = ((-40 - sav, -30), (40 + sav, 30))
    else:
        x = X_DUR; lean = 0
        kalca = (x, ZEMIN_Y - UYLUK - BALDIR)
        leg = ((-6, 2), (6, 2))
        arm = None
    omurga_ust = (kalca[0] + GOVDE * math.sin(math.radians(lean)), kalca[1] - GOVDE * math.cos(math.radians(lean)))
    o["kalca"], o["boyun"] = kalca, omurga_ust
    o["bas"] = (omurga_ust[0] + 6 * math.sin(math.radians(lean)), omurga_ust[1] - BAS_R - 14)
    oL = (omurga_ust[0] - 38, omurga_ust[1] + 20); oR = (omurga_ust[0] + 38, omurga_ust[1] + 20)
    kL = (kalca[0] - 22, kalca[1]); kR = (kalca[0] + 22, kalca[1])
    o["bacakL"] = bacak(kL, *leg[0]); o["bacakR"] = bacak(kR, *leg[1])
    o["kalcaL"], o["kalcaR"] = kL, kR
    o["omuzL"], o["omuzR"] = oL, oR
    cizgi = None
    ucak = None
    if arm is not None:
        o["kolL"] = kol_aci(oL, *arm[0]); o["kolR"] = kol_aci(oR, *arm[1])
    else:
        # cam üstündeki eller: hedef noktalar
        if t < 7.6:      # avuçlar camda, yukarı aşağı yoklar
            g = t - 2.4
            k = ease(g / 0.6)
            yR = 640 + 90 * math.sin(g * 1.7) ; yL = 760 + 80 * math.sin(g * 1.7 + 1.9)
            hR = (CAM_X - 6, yR); hL = (CAM_X - 6, yL)
            dur = ((x - 30, 960), (x + 30, 960))
            hR = (dur[1][0] * (1 - k) + hR[0] * k, dur[1][1] * (1 - k) + hR[1] * k)
            hL = (dur[0][0] * (1 - k) + hL[0] * k, dur[0][1] * (1 - k) + hL[1] * k)
        elif t < 10.6:   # cama vurur: sağ yumruk ileri geri
            g = t - 7.6
            vur = abs(math.sin(g * math.pi * 2.1))
            hR = (CAM_X - 6 - 90 * (1 - vur), 690 + 10 * math.sin(g))
            hL = (x - 30, 960)
            o["vurus"] = vur > 0.97
        elif t < 14.2:   # kâğıt uçak: geri çekip fırlatır
            g = t - 10.6
            if g < 0.9:
                k = ease(g / 0.9); hR = (x + 80 - 160 * k, 640 - 60 * k)
            elif g < 1.25:
                k = ease((g - 0.9) / 0.35); hR = (x - 80 + 260 * k, 580 + 40 * k)
            else:
                hR = (x + 180, 620 + 160 * ease((g - 1.25) / 0.8))
            hL = (x - 30, 960)
            # uçak yolu
            if g < 1.25:
                ucak = (hR[0], hR[1], 0.0)
            else:
                q = g - 1.25
                if q < 0.45:
                    ucak = (hR[0] + (CAM_X - 30 - hR[0]) * (q / 0.45), 620 - 40 * math.sin(q / 0.45 * math.pi), 0.0)
                else:
                    r = q - 0.45
                    ucak = (CAM_X - 30 - 160 * r, 620 + 620 * r * r + 60 * r, -r * 3.0)
                    if ucak[1] > ZEMIN_Y - 10:
                        ucak = (ucak[0], ZEMIN_Y - 10, -2.6)
        elif t < 18.4:   # tebeşirle kapı çizer
            g = t - 14.2
            kose = [(CAM_X - 6, 1240), (CAM_X - 6, 640), (CAM_X - 6, 640), (CAM_X - 6, 1240)]
            # camın üzerinde, kapı dikdörtgeni camın düzleminde: x sabit, y ve 'derinlik' çizgi olarak gösterilir
            yol = [(1240, 0.0), (520, 0.0), (520, 1.0), (1240, 1.0)]
            s = min(1.0, g / 3.4) * 3
            i = min(2, int(s)); f = s - i
            yy0, d0 = yol[i]; yy1, d1 = yol[i + 1]
            yc = yy0 + (yy1 - yy0) * f; dc = d0 + (d1 - d0) * f
            hR = (CAM_X - 6, max(560, yc)); hL = (x - 30, 960)
            cizgi = (s / 3.0)
        elif t < 21.0:   # kapıyı açar, geçmeye hazırlanır
            g = t - 18.4
            hR = (CAM_X - 6 - 80 * ease(g / 0.8), 820); hL = (x - 30, 960)
        elif t < 24.2:   # el uzatır: parmak uçları cama doğru
            g = t - 21.0
            k = ease(g / 2.6)
            hR = (CAM_X - 200 + 194 * k, 700 - 40 * k); hL = (x - 30, 960)
        else:            # cama yaslanıp oturur
            g = t - 24.2
            k = ease(g / 2.2)
            hR = (CAM_X - 40, 960 + 140 * k); hL = (x - 20 + 60 * k, 1000 + 140 * k)
        o["kolR"] = ik(oR, hR, sag=True); o["kolL"] = ik(oL, hL, sag=True)
    # oturma: kalça alçalır
    if t >= 24.2:   # cama sırtını verip yere oturur, dizler çekik, eller dizlerde
        k = ease((t - 24.2) / 2.2)
        dk = k * 296
        for key in ("kalca", "boyun", "bas", "omuzL", "omuzR", "kalcaL", "kalcaR"):
            o[key] = (o[key][0] + 120 * k, o[key][1] + dk)
        o["bacakL"] = bacak(o["kalcaL"], -130 * k, 120 * k)
        o["bacakR"] = bacak(o["kalcaR"], -120 * k, 112 * k)
        dizL, dizR = o["bacakL"][0], o["bacakR"][0]
        hedefR = (o["kol" + "R"][1][0] * (1 - k) + (dizR[0] + 10) * k, o["kolR"][1][1] * (1 - k) + (dizR[1] - 6) * k)
        hedefL = (o["kolL"][1][0] * (1 - k) + (dizL[0] - 4) * k, o["kolL"][1][1] * (1 - k) + (dizL[1] + 4) * k)
        o["kolR"] = ik(o["omuzR"], hedefR, sag=True); o["kolL"] = ik(o["omuzL"], hedefL, sag=True)
    o["cizgi"] = cizgi; o["ucak"] = ucak
    return o


def ayna(o):
    """Camın öbür yanındaki 'kişi': tam ayna."""
    def m(p): return (2 * CAM_X - p[0], p[1])
    r = {}
    for k, v in o.items():
        if k in ("cizgi", "ucak", "vurus"):
            continue
        if isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], tuple):
            r[k] = (m(v[0]), m(v[1]))
        elif isinstance(v, tuple):
            r[k] = m(v)
    return r


def kapsul(buf, a, b, r1, r2, deger=1.0):
    """a'dan b'ye incelen uzuv: iki daire ve teğet dörtgen."""
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) + 1e-6
    nx, ny = -dy / L, dx / L
    p = np.array([(ax + nx * r1, ay + ny * r1), (bx + nx * r2, by + ny * r2), (bx - nx * r2, by - ny * r2), (ax - nx * r1, ay - ny * r1)])
    cv2.fillConvexPoly(buf, np.round(p * 4).astype(np.int32), float(deger), cv2.LINE_AA, 2)
    cv2.circle(buf, (int(round(ax * 4)), int(round(ay * 4))), int(r1 * 4), float(deger), -1, cv2.LINE_AA, 2)
    cv2.circle(buf, (int(round(bx * 4)), int(round(by * 4))), int(r2 * 4), float(deger), -1, cv2.LINE_AA, 2)


def ciz_adam(buf, o, kalin=1.0, deger=1.0, eldiven=None, yon=1):
    """Pandomimci siluet: incelen uzuvlar, palto, ayakkabı, melon şapka; eller ayrı 'eldiven' katmanına."""
    k = kalin
    kalca, boyun, bas = o["kalca"], o["boyun"], o["bas"]
    # bacaklar: uyluk ve baldır incelir, ayakkabı yöne doğru uzar
    for s_ in ("L", "R"):
        kal = o["kalca" + s_]; diz, ayak = o["bacak" + s_]
        kapsul(buf, kal, diz, 27 * k, 21 * k, deger); kapsul(buf, diz, ayak, 21 * k, 14 * k, deger)
        kapsul(buf, (ayak[0] - 10 * yon, ayak[1] + 8), (ayak[0] + 40 * yon, ayak[1] + 12), 14 * k, 11 * k, deger)
    # gövde: göğüs geniş, bel dar, palto eteği açılır
    gogus = (boyun[0] * 0.8 + kalca[0] * 0.2, boyun[1] * 0.8 + kalca[1] * 0.2)
    bel = (boyun[0] * 0.35 + kalca[0] * 0.65, boyun[1] * 0.35 + kalca[1] * 0.65)
    kapsul(buf, gogus, bel, 44 * k, 31 * k, deger)
    kapsul(buf, bel, kalca, 31 * k, 40 * k, deger)
    etek = np.array([(bel[0] - 30, bel[1]), (bel[0] + 30, bel[1]), (kalca[0] + 58, kalca[1] + 74), (kalca[0] - 58, kalca[1] + 74)])
    cv2.fillConvexPoly(buf, np.round(etek * 4).astype(np.int32), float(deger), cv2.LINE_AA, 2)
    kapsul(buf, o["omuzL"], o["omuzR"], 20 * k, 20 * k, deger)
    # kollar
    for s_ in ("L", "R"):
        om = o["omuz" + s_]; dirs, el = o["kol" + s_]
        kapsul(buf, om, dirs, 22 * k, 17 * k, deger); kapsul(buf, dirs, el, 17 * k, 12 * k, deger)
        if eldiven is not None:   # beyaz eldiven: bileğin ötesinde yuvarlak el + başparmak
            ux, uy = el[0] - dirs[0], el[1] - dirs[1]; L = math.hypot(ux, uy) + 1e-6
            ux, uy = ux / L, uy / L
            avuc = (el[0] + ux * 16, el[1] + uy * 16)
            kapsul(eldiven, el, avuc, 15 * k, 19 * k, 1.0)
            kapsul(eldiven, avuc, (avuc[0] + ux * 16 - uy * 4, avuc[1] + uy * 16 + ux * 4), 17 * k, 12 * k, 1.0)
            kapsul(eldiven, avuc, (avuc[0] - uy * 18 * yon + ux * 4, avuc[1] + ux * 18 * yon + uy * 4), 8 * k, 6 * k, 1.0)
            cv2.circle(eldiven, (int(el[0] * 4), int(el[1] * 4)), int(16 * 4), 1.0, -1, cv2.LINE_AA, 2)
    # boyun, baş (hafif oval), melon şapka
    kapsul(buf, boyun, (bas[0], bas[1] + BAS_R * 0.7), 15 * k, 14 * k, deger)
    cv2.ellipse(buf, (int(bas[0] * 4), int(bas[1] * 4)), (int(BAS_R * 0.86 * 4), int(BAS_R * 4)), 0, 0, 360, float(deger), -1, cv2.LINE_AA, 2)
    cv2.ellipse(buf, (int(bas[0] * 4), int((bas[1] - BAS_R * 0.72) * 4)), (int(62 * 4), int(10 * 4)), 0, 0, 360, float(deger), -1, cv2.LINE_AA, 2)
    cv2.ellipse(buf, (int(bas[0] * 4), int((bas[1] - BAS_R * 0.8) * 4)), (int(38 * 4), int(40 * 4)), 0, 180, 360, float(deger), -1, cv2.LINE_AA, 2)


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
SPOT = np.exp(-(((xx - 540) / 520) ** 2 + ((yy - 900) / 760) ** 2))[..., None]
ZEMIN_M = (yy > ZEMIN_Y).astype(np.float32)[..., None]
FK = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf", 28)


def kunye_im():
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); s = "Z İ F İ R   —   U Z A K"
    w = int(d0.textlength(s, font=FK)) + 10
    im = Image.new("L", (w, 44), 0); ImageDraw.Draw(im).text((5, 5), s, font=FK, fill=255)
    return np.asarray(im, np.float32) / 255


KUNYE = kunye_im()
pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T0), "-t", str(SURE), "-i", SES, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
rms = np.array([np.sqrt(np.mean(pcm[int(i / FPS * 16000):int((i + 1) / FPS * 16000)] ** 2) + 1e-9) for i in range(NF)])
rms = cv2.GaussianBlur((rms / rms.max()).reshape(-1, 1), (1, 7), 0).ravel()
DOKUN = 23.55   # parmak uçlarının değdiği an ("Oysa seni sana anlatan ben idim")


def kare(f):
    t = f / FPS
    e = float(rms[min(f, NF - 1)])
    # sahne: krem duvar, spot ışığı, zemin çizgisi, ince toz
    fr = LACI * 0.6 + SPOT * (KREM * 0.92 - LACI * 0.6) * (0.92 + 0.08 * e)
    fr = fr * (1 - ZEMIN_M * 0.12)
    o = poz(t)
    # karakterler (yumuşak kenarlı siluet + yere düşen gölge)
    bufL = np.zeros((H, W), np.float32); eldL = np.zeros((H, W), np.float32); ciz_adam(bufL, o, eldiven=eldL, yon=1)
    ayna_gor = min(1.0, max(0.0, (t - 3.6) / 1.2))
    if t > DOKUN:   # ayna anı: öbür taraf yansımaya dönüşür
        ayna_gor = 1.0
    bufR = np.zeros((H, W), np.float32); eldR = np.zeros((H, W), np.float32)
    if ayna_gor > 0:
        ciz_adam(bufR, ayna(o), eldiven=eldR, yon=-1)
    golge = cv2.GaussianBlur(cv2.resize(cv2.resize(bufL + bufR + eldL + eldR, (W // 4, H // 4)), (W, H)), (0, 0), 14)
    golge = np.roll(golge, 26, 0) * (yy > ZEMIN_Y - 30) * 0.35
    fr = fr * (1 - golge[..., None])
    bL = cv2.GaussianBlur(bufL, (0, 0), 0.7)[..., None]
    fr = fr * (1 - bL) + LACI * bL
    eL = cv2.GaussianBlur(eldL, (0, 0), 0.7)[..., None]
    fr = fr * (1 - eL) + KREM * 1.02 * eL
    if ayna_gor > 0:
        yans = 1.0 if t < DOKUN else 0.55 + 0.1 * math.sin(t * 2)   # dokunuştan sonra yarı saydam yansıma
        bR = cv2.GaussianBlur(bufR, (0, 0), 0.7)[..., None] * ayna_gor * yans
        fr = fr * (1 - bR) + LACI * bR
        eR = cv2.GaussianBlur(eldR, (0, 0), 0.7)[..., None] * ayna_gor * yans
        fr = fr * (1 - eR) + KREM * 1.02 * eR
    # cam: ince dikey ışık çizgisi + hafif parıltı
    cam = np.exp(-((xx - CAM_X) / 2.2) ** 2) * (yy > 520) * (yy < ZEMIN_Y) * 0.18
    fr = fr + cam[..., None] * KREM * 0.6
    if o.get("vurus"):
        r = np.sqrt((xx - CAM_X) ** 2 + (yy - 690) ** 2)
        fr = fr + (np.exp(-((r - 40) / 8) ** 2) * 0.35)[..., None] * SICAK
    # çarpma anı: camda halka ve çatlak gibi parlama
    if 1.35 <= t < 2.1:
        g = t - 1.35
        r = np.sqrt((xx - CAM_X) ** 2 + (yy - 600) ** 2)
        fr = fr + (np.exp(-((r - 30 - 420 * g) / 10) ** 2) * math.exp(-g * 3) * 0.6)[..., None] * SICAK
    # tebeşir kapı
    if o.get("cizgi") is not None or t >= 18.4:
        s = 1.0 if t >= 18.4 else o["cizgi"]
        kap = np.zeros((H, W), np.float32)
        acik = ease((t - 18.4) / 1.6) if t >= 18.4 else 0.0
        gen = 150 * (1 - acik * 0.85)
        noktalar = [(CAM_X - 4, 1250), (CAM_X - 4, 520), (CAM_X - 4 + gen, 480), (CAM_X - 4 + gen, 1230)]
        for i in range(3):
            pa, pb = noktalar[i], noktalar[i + 1]
            u = min(1.0, max(0.0, s * 3 - i))
            if u > 0:
                pe = (pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u)
                cv2.line(kap, (int(pa[0]), int(pa[1])), (int(pe[0]), int(pe[1])), 1.0, 4, cv2.LINE_AA)
        kap = cv2.GaussianBlur(kap, (0, 0), 1.2) + cv2.GaussianBlur(kap, (0, 0), 8) * 0.8
        fr = fr * (1 - np.clip(kap, 0, 1)[..., None] * 0.3) + np.clip(kap, 0, 1)[..., None] * KREM * 0.9
        if acik > 0:  # kapı aralığından ışık
            ara = np.exp(-((xx - CAM_X - 30) / (60 * acik + 1)) ** 2) * (yy > 520) * (yy < 1250) * acik * 0.5
            fr = fr + ara[..., None] * SICAK
    # kâğıt uçak
    if o.get("ucak"):
        ux, uy, ua = o["ucak"]
        pts = np.array([(0, 0), (-60, -12), (-44, 0), (-60, 14)], np.float32)
        R = np.array([[math.cos(ua), -math.sin(ua)], [math.sin(ua), math.cos(ua)]], np.float32)
        p = (pts @ R.T + np.array([ux, uy], np.float32)).astype(np.int32)
        cv2.fillPoly(fr, [p], tuple(KREM.tolist()), cv2.LINE_AA)
        cv2.polylines(fr, [p], True, tuple((LACI * 1.4).tolist()), 2, cv2.LINE_AA)
    # dokunuş: camdan ışık dalgası, cam aynaya döner
    if t >= DOKUN:
        g = t - DOKUN
        r = np.sqrt((xx - CAM_X) ** 2 + ((yy - 660) * 0.9) ** 2)
        dal = np.exp(-((r - 1500 * g) / 60) ** 2) * math.exp(-g * 1.2) * 0.8
        fr = fr + dal[..., None] * SICAK
        isik = np.exp(-(((xx - CAM_X) / 30) ** 2 + ((yy - 660) / 30) ** 2)) * math.exp(-g * 2) * 1.5
        fr = fr + isik[..., None] * SICAK
        # ayna yüzeyi: sağ yarı hafif soğuk ve parlak
        sag = (xx > CAM_X).astype(np.float32)[..., None] * min(1.0, g / 1.0)
        fr = fr * (1 - sag * 0.1) + sag * 0.1 * np.array([200, 214, 232], np.float32)
    # künye (son 4 sn)
    if t > SURE - 4:
        a = KUNYE[..., None] * min(1, (t - (SURE - 4)) / 0.8) * 0.75
        x0 = W // 2 - KUNYE.shape[1] // 2; y0 = 1520
        fr[y0:y0 + KUNYE.shape[0], x0:x0 + KUNYE.shape[1]] = fr[y0:y0 + KUNYE.shape[0], x0:x0 + KUNYE.shape[1]] * (1 - a) + LACI * a
    vin = (1 - 0.45 * np.clip(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.47) / (H * 0.66)) ** 2, 0, 1))[..., None]
    fr = fr * vin
    if t > SURE - 0.6:
        fr *= max(0, (SURE - t) / 0.6)
    fr = fr + rng.normal(0, 3, (H, W, 1)).astype(np.float32)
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
