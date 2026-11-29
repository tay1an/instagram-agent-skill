"""Zifir — Uzak: 'Cam' v2 — çizgi figür pandomim, animasyon ilkeleriyle (hazırlık, yumuşak geçiş, gecikmeli
takip, nefes). Duygu yayı: şaşkınlık → merak → özlem → çaresizlik → umut → fark ediş → kabullenme.
Kullanım: cam2.py out.mp4 [olcek] | cam2.py x "t1,t2" sheet.jpg
"""
import math, os, subprocess, sys
import numpy as np, cv2

BURA = os.path.dirname(os.path.abspath(__file__))
OLCEK = float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] != "x" else 1.0
W, H, FPS = int(1080 * OLCEK), int(1920 * OLCEK), 30
SES = os.path.join(BURA, "uzak.m4a")
T0, SURE = 35.5, 46.3
KOK0, KOK1 = 69.87 - 35.5, 42.2   # "Köklerini versene": kökler toprağın altında birleşir
NF = int(SURE * FPS)
rng = np.random.default_rng(5)
S = OLCEK

LACI = np.array([16, 20, 36], np.float32)
KREM = np.array([240, 230, 212], np.float32)
SICAK = np.array([255, 206, 150], np.float32)
SOGUK = np.array([196, 212, 236], np.float32)

CAM_X = 540.0
ZEMIN = 1300.0
UK, AK, UY, BA, GV, BR = 100, 96, 122, 120, 210, 40   # üst kol, alt kol, uyluk, baldır, gövde, baş yarıçapı
DOKUN = 23.54
UZAT = (35.7 - DOKUN) / (30.0 - DOKUN)   # dokunuştan sonrası sözlere göre yayılır


def zt(t):
    return t if t <= DOKUN else DOKUN + (t - DOKUN) * UZAT


def sm(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def smm(x):   # daha yumuşak (smootherstep)
    x = min(1.0, max(0.0, x)); return x * x * x * (x * (6 * x - 15) + 10)


# ---------- poz: kök ve açılar (derece; uzuvlar için 0 = aşağı, + = ekranda sağa doğru)
ALAN = ["x", "y", "govde", "bas", "omL", "dirL", "omR", "dirR", "kalL", "dizL", "kalR", "dizR"]


def P(**k):
    d = dict(x=300.0, y=0.0, govde=0.0, bas=0.0, omL=-12.0, dirL=-6.0, omR=12.0, dirR=6.0, kalL=-5.0, dizL=2.0, kalR=5.0, dizR=-2.0)
    d.update(k); return d


DUR = P()
X0 = CAM_X - 165
# anahtar kareler: (zaman, poz, el hedefleri {'L':(x,y),'R':(x,y)} ya da None)
CAM_EL_Y = 700


def anahtarlar():
    k = []
    # yürüyüş prosedürel (0-1.4); çarpma ve sekme
    k.append((1.40, dict(yuruyus(1.40)), None))
    k.append((1.48, P(x=CAM_X - 62, govde=4, bas=6, omL=-30, dirL=-20, omR=70, dirR=10), None))
    k.append((1.80, P(x=X0 + 10, govde=-14, bas=-18, omL=-40, dirL=-20, omR=10, dirR=-30, kalL=-14, kalR=10, dizR=8), None))   # geri sekme
    k.append((2.10, P(x=X0 - 40, govde=-6, bas=8, omL=-16, dirL=-8, omR=150, dirR=-120, kalL=-8, kalR=8), None))           # başını ovuşturur
    k.append((2.70, P(x=X0 - 40, govde=-4, bas=-4, omL=-14, dirL=-8, omR=158, dirR=-130), None))
    k.append((3.10, P(x=X0 - 30, govde=2, bas=14, omL=-12, dirL=-6, omR=40, dirR=10), None))                               # merak: başını eğer
    k.append((4.20, P(x=X0, govde=6, bas=10), {"R": (CAM_X - 8, 760)}))                                                     # yavaşça avucunu koyar
    k.append((5.00, P(x=X0, govde=6, bas=4), {"R": (CAM_X - 8, 760), "L": (CAM_X - 8, 860)}))
    k.append((5.50, P(x=X0 - 30, govde=-10, bas=-6, omL=-20, omR=30, dirR=20), None))                                        # öbürünü fark eder, ürker
    k.append((6.30, P(x=X0 - 20, govde=2, bas=6, omL=-12, omR=150, dirR=30), None))                                          # ürkek el sallama
    k.append((6.70, P(x=X0 - 20, govde=2, bas=6, omL=-12, omR=165, dirR=-20), None))
    k.append((7.10, P(x=X0 - 20, govde=2, bas=6, omL=-12, omR=150, dirR=30), None))
    k.append((7.50, P(x=X0 - 20, govde=2, bas=6, omL=-12, omR=165, dirR=-20), None))
    k.append((8.30, P(x=X0 + 25, govde=16, bas=18), {"R": (CAM_X - 8, 640), "L": (CAM_X - 8, 640)}))                         # özlem: alnı ve avuçları camda
    k.append((11.6, P(x=X0 + 25, govde=18, bas=24, y=6), {"R": (CAM_X - 8, 660), "L": (CAM_X - 8, 660)}))
    k.append((12.1, P(x=X0 + 5, govde=4, bas=0, omR=70, dirR=80, omL=-20), None))                                            # vurmaya hazırlık
    for i in range(5):                                                                                                         # vurur: giderek güçlü
        t = 12.35 + i * 0.42
        k.append((t, P(x=X0 + 5, govde=10, bas=-4, omR=95, dirR=-10, omL=-20), {"R": (CAM_X - 10, 720 + 10 * i)}))
        k.append((t + 0.2, P(x=X0 + 5, govde=2, bas=-2, omR=60, dirR=80, omL=-20), None))
    k.append((14.8, P(x=X0 + 15, govde=14, bas=20, y=40, kalL=12, dizL=-24, kalR=6, dizR=-14), {"R": (CAM_X - 8, 900), "L": (CAM_X - 8, 940)}))                  # avuçlar kayar
    k.append((15.6, P(x=X0 + 15, govde=24, bas=34, y=150, kalL=60, dizL=-105, kalR=40, dizR=-95), {"R": (CAM_X - 8, 1040), "L": (CAM_X - 8, 1080)}))  # çöker
    k.append((16.3, P(x=X0 + 10, govde=8, bas=-14, y=120, kalL=55, dizL=-100, kalR=38, dizR=-90, omR=170, dirR=10, omL=-20), None))  # umut: başını kaldırır, parmak
    k.append((16.9, P(x=X0, govde=0, bas=-6, omR=175, dirR=0), None))
    k.append((17.4, P(x=X0, govde=4, bas=6), {"R": (CAM_X - 8, 1240)}))                                                      # kapı çizer (aşağıdan)
    k.append((18.6, P(x=X0, govde=6, bas=-6, omL=-14), {"R": (CAM_X - 8, 560)}))
    k.append((19.4, P(x=X0, govde=6, bas=0, omL=-14), {"R": (CAM_X - 8, 1240)}))
    k.append((20.2, P(x=X0 - 10, govde=-4, bas=8, omR=80, dirR=-10), None))                                                  # kapı kolu, açar
    k.append((21.0, P(x=X0 - 20, govde=-8, bas=4, omR=40, dirR=10), None))
    k.append((22.2, P(x=X0 + 10, govde=8, bas=10), {"R": (CAM_X - 130, 700)}))                                               # el uzatır, yavaş
    k.append((DOKUN, P(x=X0 + 40, govde=12, bas=6), {"R": (CAM_X - 8, 700)}))                                                # dokunuş
    k.append((24.2, P(x=X0 + 40, govde=10, bas=14), {"R": (CAM_X - 8, 640)}))                                                # dener: el yukarı-aşağı
    k.append((24.8, P(x=X0 + 40, govde=10, bas=16), {"R": (CAM_X - 8, 780)}))
    k.append((25.4, P(x=X0 + 40, govde=10, bas=12), {"R": (CAM_X - 8, 660)}))
    k.append((26.3, P(x=X0 - 10, govde=-6, bas=-10, omR=20, dirR=10), None))                                                 # anlar, geri çekilir
    k.append((27.2, P(x=X0 - 10, govde=-2, bas=18, omL=-10), {"R": (X0 + 2, 905)}))                                   # elini göğsüne koyar
    k.append((27.8, P(x=X0 - 12, govde=0, bas=22, omL=-8), {"R": (X0 + 4, 910)}))
    k.append((28.8, P(x=X0 - 60, y=226, govde=20, bas=30, omR=42, dirR=-48, omL=36, dirL=-42, kalL=135, dizL=-142, kalR=128, dizR=-136), None))  # oturur, başını dizlerine
    k.append((30.0, P(x=X0 - 60, y=228, govde=24, bas=36, omR=44, dirR=-48, omL=38, dirL=-42, kalL=135, dizL=-142, kalR=128, dizR=-136), None))
    return [(zt(t), p, e) for t, p, e in k]



def iskelet(p):
    """FK: noktalar."""
    kok = (p["x"], ZEMIN - UY - BA - 10 + p["y"])
    g = math.radians(p["govde"])
    boyun = (kok[0] + GV * math.sin(g), kok[1] - GV * math.cos(g))
    b = math.radians(p["govde"] + p["bas"])
    bas = (boyun[0] + (BR + 14) * math.sin(b), boyun[1] - (BR + 14) * math.cos(b))
    omuz = (boyun[0] - 4 * math.sin(g), boyun[1] + 16)
    def uzuv(bas_n, a1, a2, l1, l2):
        r1 = math.radians(a1); d = (bas_n[0] + l1 * math.sin(r1), bas_n[1] + l1 * math.cos(r1))
        r2 = math.radians(a1 + a2); u = (d[0] + l2 * math.sin(r2), d[1] + l2 * math.cos(r2))
        return d, u
    o = {"kok": kok, "boyun": boyun, "bas": bas, "omuz": omuz}
    o["kolL"] = uzuv(omuz, p["omL"] + p["govde"], p["dirL"], UK, AK)
    o["kolR"] = uzuv(omuz, p["omR"] + p["govde"], p["dirR"], UK, AK)
    o["bacL"] = uzuv(kok, p["kalL"], p["dizL"], UY, BA)
    o["bacR"] = uzuv(kok, p["kalR"], p["dizR"], UY, BA)
    return o


def ik(omuz, hedef):
    ox, oy = omuz; hx, hy = hedef
    dx, dy = hx - ox, hy - oy
    d = max(1.0, min(math.hypot(dx, dy), UK + AK - 2))
    a = math.atan2(dy, dx)
    c = (UK ** 2 + d ** 2 - AK ** 2) / (2 * UK * d)
    bb = math.acos(max(-1, min(1, c)))
    a1 = a + bb   # dirsek aşağı
    dir_ = (ox + UK * math.cos(a1), oy + UK * math.sin(a1))
    return dir_, (ox + d * math.cos(a), oy + d * math.sin(a))


def karistir(a, b, q):
    return {k: a[k] * (1 - q) + b[k] * q for k in ALAN}


def yuruyus(t):
    """0-1.4 sn: dizli yürüyüş döngüsü, gövde iner kalkar, kollar karşı salınır."""
    faz = t * 2 * math.pi * 1.25
    x = -60 + (CAM_X - 70 + 60) * min(1.0, t / 1.4)
    s = math.sin(faz)
    return P(x=x, y=-abs(math.cos(faz)) * 8 + 6, govde=5, bas=2,
             kalL=-26 * s, dizL=-max(0, 40 * math.sin(faz + 1.2)), kalR=26 * s, dizR=-max(0, 40 * math.sin(faz + math.pi + 1.2)),
             omL=24 * s - 8, dirL=-14, omR=-24 * s + 8, dirR=-14)


ANAH = anahtarlar()


def poz(t):
    """Anahtar kareler arası yumuşak geçiş + nefes + baş gecikmesi; IK ağırlığı geçişte harmanlanır."""
    if t < 1.40:
        p = yuruyus(t); el = None; elw = 0.0; el2 = None
    else:
        i = max(j for j, a in enumerate(ANAH) if a[0] <= t)
        t0, p0, e0 = ANAH[i]
        t1, p1, e1 = ANAH[min(i + 1, len(ANAH) - 1)]
        q = smm((t - t0) / max(1e-3, t1 - t0)) if t1 > t0 else 1.0
        p = karistir(p0, p1, q)
        # baş biraz geriden gelir (gecikmeli takip)
        qb = smm((t - t0 - 0.08) / max(1e-3, t1 - t0))
        p["bas"] = p0["bas"] * (1 - qb) + p1["bas"] * qb
        el = (e0, e1, q)
    # nefes ve ağırlık değişimi
    p["y"] += 3 * math.sin(t * 2 * math.pi / 3.2)
    p["govde"] += 1.2 * math.sin(t * 2 * math.pi / 3.2 + 0.6)
    o = iskelet(p)
    if t >= 1.40 and el is not None:
        e0, e1, q = el
        for s_ in ("L", "R"):
            a = e0.get(s_) if e0 else None; b = e1.get(s_) if e1 else None
            fk = o["kol" + s_]
            if a is None and b is None:
                continue
            hedef = a if b is None else (b if a is None else (a[0] * (1 - q) + b[0] * q, a[1] * (1 - q) + b[1] * q))
            w = 1.0 if (a is not None and b is not None) else (1 - q if b is None else q)
            ikk = ik(o["omuz"], hedef)
            o["kol" + s_] = tuple((fk[j][0] * (1 - w) + ikk[j][0] * w, fk[j][1] * (1 - w) + ikk[j][1] * w) for j in range(2))
    return o


def ayna_n(o):
    def m(p): return (2 * CAM_X - p[0], p[1])
    r = {}
    for k, v in o.items():
        r[k] = (m(v[0]), m(v[1])) if isinstance(v[0], tuple) else m(v)
    return r


SS = 2   # süper örnekleme


def ciz(buf, eld, o):
    """Zarif çizgi figür: yuvarlak uçlu eşit çizgiler, beyaz eldivenli eller (alt piksel hassas)."""
    k = S * SS * 4
    P_ = lambda p: (int(round(p[0] * k)), int(round(p[1] * k)))
    def L(a, b, w=16):
        cv2.line(buf, P_(a), P_(b), 1.0, max(1, int(w * S * SS)), cv2.LINE_AA, 2)
    L(o["kok"], o["boyun"], 18)
    for s_ in ("L", "R"):
        d, u = o["bac" + s_]; L(o["kok"], d); L(d, u)
        yon = 1 if o["bas"][0] <= CAM_X else -1
        L(u, (u[0] + 16 * yon, u[1] + 3), 14)
        d, u = o["kol" + s_]; L(o["omuz"], d); L(d, u, 14)
        cv2.circle(buf, P_(u), int(10.5 * k), 1.0, -1, cv2.LINE_AA, 2)
    cv2.circle(buf, P_(o["bas"]), int(BR * k), 1.0, -1, cv2.LINE_AA, 2)


# ---------- sahne
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
yyw, xxw = yy / S, xx / S
pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T0), "-t", str(SURE), "-i", SES, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
rms = np.array([np.sqrt(np.mean(pcm[int(i / FPS * 16000):int((i + 1) / FPS * 16000)] ** 2) + 1e-9) for i in range(NF)])
rms = cv2.GaussianBlur((rms / rms.max()).reshape(-1, 1), (1, 7), 0).ravel()


def isik_durumu(t):
    """Duyguya göre ışık: (parlaklık, sıcaklık 0-1, soğuk/ayna 0-1)."""
    keys = [(0, 0.92, 0.2, 0), (8.3, 0.95, 0.35, 0), (12.0, 0.9, 0.25, 0), (15.6, 0.62, 0.0, 0), (16.4, 0.8, 0.6, 0),
            (20.5, 0.98, 0.85, 0), (DOKUN, 1.0, 0.8, 0.2), (zt(26.0), 0.8, 0.2, 0.7), (zt(28.5), 0.85, 0.75, 0.3), (35.7, 0.85, 0.8, 0.3), (42.0, 0.97, 1.0, 0.05), (SURE, 0.97, 1.0, 0.05)]
    for i in range(len(keys) - 1):
        a, b = keys[i], keys[i + 1]
        if a[0] <= t <= b[0]:
            q = sm((t - a[0]) / (b[0] - a[0]))
            return tuple(a[j] * (1 - q) + b[j] * q for j in (1, 2, 3))
    return keys[-1][1:]


def kok_uret():
    """Sol figürün altından camın altına doğru dallanan kökler; sağdaki ayna simetriği."""
    r = np.random.default_rng(8)
    kokler = []
    def buyu(p, aci, uz, kal, t0, hedef, derin):
        pts = [p]; ts = [t0]; x, y = p; a = aci
        adim = 7.0
        for i in range(int(uz / adim)):
            if hedef is not None:
                ha = math.atan2(hedef[0] - x, hedef[1] - y)
                a += (ha - a) * 0.06
            a += r.normal(0, 0.09)
            x += adim * math.sin(a); y += adim * math.cos(a)
            y = max(y, ZEMIN + 14)
            pts.append((x, y)); ts.append(t0 + (i + 1) * adim / uz * (1 - t0) * (0.9 if derin == 0 else 0.6))
            if derin < 2 and i > 4 and r.random() < 0.07:
                buyu((x, y), a + r.choice([-1, 1]) * r.uniform(0.5, 1.1), uz * r.uniform(0.18, 0.35), kal * 0.55, ts[-1], None, derin + 1)
        kokler.append((np.array(pts, np.float32), np.array(ts, np.float32), kal))
    bx = X0 - 60
    for i, (dx, hy) in enumerate([(0, 1560), (40, 1480), (-30, 1640)]):
        buyu((bx + dx, ZEMIN + 14), 0.5 + 0.2 * i, 420 + 60 * i, 4.2 - i * 0.8, 0.02 * i, (CAM_X - 2, hy), 0)
    return kokler


KOKLER = kok_uret()


def kok_ciz(t):
    g = sm((t - KOK0) / (KOK1 - KOK0))
    if g <= 0:
        return None
    m = np.zeros((H, W), np.float32)
    for pts, ts, kal in KOKLER:
        n = int(np.searchsorted(ts, g))
        if n < 2:
            continue
        for p in (pts[:n], np.c_[2 * CAM_X - pts[:n, 0], pts[:n, 1]]):
            cv2.polylines(m, [np.round(p * S * 4).astype(np.int32)], False, 1.0, max(1, int(kal * S)), cv2.LINE_AA, 2)
    bul = sm((t - (KOK0 + (KOK1 - KOK0) * 0.82)) / 1.8)
    return m, bul


def kare(f):
    t = f / FPS
    e = float(rms[min(f, NF - 1)])
    par, sic, sog = isik_durumu(t)
    renk = KREM * (1 - sic) + SICAK * sic
    renk = renk * (1 - sog * 0.5) + SOGUK * sog * 0.5
    spot = np.exp(-(((xxw - 540) / 520) ** 2 + ((yyw - 900) / 780) ** 2))[..., None]
    fr = LACI * 0.55 + spot * (renk * par * (0.95 + 0.05 * e) - LACI * 0.55)
    fr = fr * (1 - (yyw > ZEMIN + 12).astype(np.float32)[..., None] * 0.42)
    o = poz(t)
    big = (H * SS, W * SS)
    bL = np.zeros(big, np.float32); eL = np.zeros(big, np.float32); ciz(bL, eL, o)
    gor = sm((t - 4.6) / 1.0)
    bR = np.zeros(big, np.float32); eR = np.zeros(big, np.float32)
    if gor > 0:
        ciz(bR, eR, ayna_n(o))
    kucult = lambda m: cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA)
    bL, eL, bR, eR = kucult(bL), kucult(eL), kucult(bR), kucult(eR)
    # zemin gölgesi
    gl = cv2.GaussianBlur(cv2.resize(bL + bR * gor, (W // 4, H // 4)), (0, 0), 3)
    gl = cv2.resize(gl, (W, H)); gl = np.roll(gl, int(20 * S), 0) * (yyw > ZEMIN - 40) * 0.3
    fr = fr * (1 - gl[..., None])
    yans = 1.0 if t < DOKUN else 1.0 - 0.45 * sm((t - DOKUN) / 1.5)
    for b_, e_, a_ in ((bL, eL, 1.0), (bR, eR, gor * yans)):
        if a_ <= 0:
            continue
        fr = fr * (1 - b_[..., None] * a_) + LACI * b_[..., None] * a_
        fr = fr * (1 - e_[..., None] * a_) + KREM * 1.03 * e_[..., None] * a_
    # cam çizgisi
    cam = np.exp(-((xxw - CAM_X) / 1.8) ** 2) * (yyw > 480) * (yyw < ZEMIN) * 0.16
    fr = fr + cam[..., None] * KREM * 0.7
    # çarpma halkası
    if 1.46 <= t < 2.3:
        g = t - 1.46
        r = np.sqrt((xxw - CAM_X) ** 2 + (yyw - 770) ** 2)
        fr = fr + (np.exp(-((r - 20 - 360 * g) / 7) ** 2) * math.exp(-g * 3.5) * 0.6)[..., None] * SICAK
    # vuruş halkaları
    for i in range(5):
        tv = 12.35 + i * 0.42
        if tv <= t < tv + 0.4:
            g = t - tv; r = np.sqrt((xxw - CAM_X) ** 2 + (yyw - 720 - 10 * i) ** 2)
            fr = fr + (np.exp(-((r - 10 - 260 * g) / 6) ** 2) * math.exp(-g * 6) * (0.3 + 0.08 * i))[..., None] * SICAK
    # tebeşir kapı
    if t >= 17.4:
        s = min(1.0, (t - 17.4) / 2.0)
        ac = sm((t - 20.2) / 1.0)
        gen = 150 * (1 - 0.85 * ac)
        nok = [(CAM_X - 3, 1290), (CAM_X - 3, 560), (CAM_X - 3 + gen, 530), (CAM_X - 3 + gen, 1270)]
        kap = np.zeros((H, W), np.float32)
        for i in range(3):
            u = min(1.0, max(0.0, s * 3 - i))
            if u > 0:
                pa, pb = nok[i], nok[i + 1]
                pe = (pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u)
                cv2.line(kap, (int(pa[0] * S), int(pa[1] * S)), (int(pe[0] * S), int(pe[1] * S)), 1.0, max(2, int(4 * S)), cv2.LINE_AA)
        kap = np.clip(cv2.GaussianBlur(kap, (0, 0), 1.0 * S + 0.3) + cv2.GaussianBlur(kap, (0, 0), 7 * S) * 0.7, 0, 1)
        sol = 1.0 if t < DOKUN else max(0.0, 1 - (t - DOKUN) / 1.2)
        fr = fr * (1 - kap[..., None] * 0.3 * sol) + kap[..., None] * KREM * 0.95 * sol
        if ac > 0:
            ara = np.exp(-((xxw - CAM_X - 30) / (55 * ac + 1)) ** 2) * (yyw > 560) * (yyw < 1290) * ac * 0.5 * sol
            fr = fr + ara[..., None] * SICAK
    # dokunuş: ışık, ayna yüzeyi
    if t >= DOKUN:
        g = t - DOKUN
        r = np.sqrt((xxw - CAM_X) ** 2 + ((yyw - 700) * 0.9) ** 2)
        fr = fr + (np.exp(-((r - 1300 * g) / 50) ** 2) * math.exp(-g * 1.4) * 0.7)[..., None] * SICAK
        fr = fr + (np.exp(-(r / 28) ** 2) * math.exp(-g * 2.5) * 1.4)[..., None] * SICAK
        sag = (xxw > CAM_X).astype(np.float32)[..., None] * sm(g / 1.2)
        fr = fr * (1 - sag * 0.12) + sag * 0.12 * SOGUK
    kk = kok_ciz(t)
    if kk is not None:
        m, bul = kk
        par_ = 0.55 + 0.45 * e
        kok_isik = np.clip(m + cv2.GaussianBlur(m, (0, 0), 6 * S + 1) * 1.6, 0, 1.4)
        fr = fr + kok_isik[..., None] * SICAK * 0.75 * par_
        if bul > 0:
            r_ = np.sqrt((xxw - CAM_X) ** 2 + ((yyw - 1560) * 1.3) ** 2)
            fr = fr + (np.exp(-(r_ / 26) ** 2) * 1.3 + np.exp(-(r_ / 150) ** 2) * 0.35)[..., None] * SICAK * bul * par_
    vin = (1 - 0.45 * np.clip(((xxw - 540) / 860) ** 2 + ((yyw - 900) / 1260) ** 2, 0, 1))[..., None]
    fr = fr * vin
    if t > SURE - 1.8:
        fr *= max(0, (SURE - t) / 1.8)
    fr = fr + rng.normal(0, 2.5, (H, W, 1)).astype(np.float32)
    return np.clip(fr, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    if sys.argv[1] == "x":
        ims = [cv2.resize(kare(int(float(v) * FPS)), (216, 384)) for v in sys.argv[2].split(",")]
        cv2.imwrite(sys.argv[3], cv2.cvtColor(np.concatenate(ims, 1), cv2.COLOR_RGB2BGR)); sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-ss", str(T0), "-t", str(SURE), "-i", SES, "-af", f"afade=t=in:d=0.3,afade=t=out:st={SURE - 2.0}:d=2.0",
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-b:v", "7M", "-maxrate", "10M",
                           "-bufsize", "14M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                           "-shortest", sys.argv[1]], stdin=subprocess.PIPE)
    for f in range(NF):
        ff.stdin.write(kare(f).tobytes())
    ff.stdin.close(); ff.wait(); print("done")
