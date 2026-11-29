"""Zifir — Uzak: 'Nakış' — keten kumaşa kırmızı iplikle sözler işlenir; kamera iğneyi izler.
Nakaratta kamera geri çekilir, işlenmiş kıta görünür; nakarat lacivert iplikle devam eder.
Kullanım: nakis.py out.mp4 [olcek] | nakis.py x "t1,t2" sheet.jpg
"""
import math, os, subprocess, sys
import numpy as np, cv2
from yazi_yol import yollar, maske

BURA = os.path.dirname(os.path.abspath(__file__))
OLCEK = float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] != "x" else 1.0
W, H, FPS = int(1080 * OLCEK) // 2 * 2, int(1920 * OLCEK) // 2 * 2, 30
SES = os.path.join(BURA, "uzak.m4a")
T0, SURE = 103.1, 35.8
NF = int(SURE * FPS)
NAK = 123.59 - T0
rng = np.random.default_rng(21)

SATIR = [
    (103.32, 107.71, ["Sevgili sevgilim", "dünüm yarınım"]),
    (107.71, 111.46, ["Üstüme titre hep", "hiç ayrılmayalım"]),
    (111.46, 115.37, ["Bir sabah var", "hep uyanmak isterim"]),
    (115.37, 120.5, ["Kalbim yerinde", "yanımda senin yerin"]),
    (123.59, 127.34, ["Ufuk daldırır beni", "senli bir hayale"]),
    (127.34, 131.17, ["Yük olur her yudum", "içe işledikçe"]),
    (131.17, 134.28, ["Ardında ne parçam", "ne de ben varım"]),
    (134.28, 138.4, ["Özüne karışmışım"]),
]
KW, KH = 1300, 4000          # kumaş tuvali
KIRMIZI = np.array([168, 28, 36], np.float32)
LACIVERT = np.array([28, 40, 92], np.float32)
ADIM = 11.0                  # dikiş boyu


def kumas():
    r = np.random.default_rng(4)
    yy, xx = np.mgrid[0:KH, 0:KW].astype(np.float32)
    # dokuma: yatay ve dikey iplikler, düzensiz kalınlık
    jx = cv2.resize(r.normal(0, 1, (KH // 40, 1)).astype(np.float32), (1, KH))
    jy = cv2.resize(r.normal(0, 1, (1, KW // 40)).astype(np.float32), (KW, 1))
    a = np.sin(xx * 2 * np.pi / 4.2 + jy * 0.6) * np.sin(yy * 2 * np.pi / 8.4)
    b = np.sin(yy * 2 * np.pi / 4.2 + jx * 0.6) * np.sin(xx * 2 * np.pi / 8.4 + 1.6)
    dok = 0.5 * a + 0.5 * b
    slub = cv2.GaussianBlur(r.normal(0, 1, (KH, KW // 6)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=0.6)
    slub = cv2.resize(slub, (KW, KH))
    leke = cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (KH // 60, KW // 60)).astype(np.float32), (0, 0), 2), (KW, KH), interpolation=cv2.INTER_CUBIC)
    baz = np.array([226, 214, 192], np.float32)
    k = baz[None, None, :] * (1 + 0.055 * dok[..., None] + 0.04 * slub[..., None] + 0.03 * leke[..., None])
    return k


KUMAS = kumas()
TUV = KUMAS.copy()                   # işlenmiş tuval (dikişler eklenir)


def hazirla():
    out = []
    y = 520
    for i, (a, b, ss) in enumerate(SATIR):
        a -= T0; b -= T0
        gen = max(maske(s, 100, 600).shape[1] for s in ss)
        boy = int(min(150, 100 * 900 / gen))
        par = []
        for j, s in enumerate(ss):
            yl, w, h = yollar(s, boy, 600)
            oy = y + j * boy * 0.95
            for p in yl:
                q = p.copy(); q[:, 0] += KW / 2 - w / 2 + (j * 24 - 12 if len(ss) > 1 else 0); q[:, 1] += oy - h / 2
                # dikiş noktalarına yeniden örnekle
                d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
                n = max(2, int(d[-1] / ADIM) + 1)
                u = np.linspace(0, d[-1], n)
                par.append(np.c_[np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1])].astype(np.float32))
        merkez = y + (len(ss) - 1) * boy * 0.95 / 2
        y += len(ss) * boy * 0.95 + 120
        uz = [len(p) - 1 for p in par]
        yaz = (b - a) * 0.86
        hiz = sum(uz) / yaz
        zam = []; t = a + 0.05
        for p, u in zip(par, uz):
            zam.append(t + np.arange(len(p)) / hiz); t += u / hiz + 0.04
        out.append(dict(a=a, b=b, par=par, zam=zam, merkez=merkez, renk=KIRMIZI if i < 4 else LACIVERT, bas=y))
    return out


SAT = hazirla()
TUM = [(z, p, s["renk"]) for s in SAT for p, z in zip(s["par"], s["zam"])]


def dikis(i_seg, p0, p1, renk):
    """Tek dikiş: gölge, iplik, burgu parlaması, iğne delikleri."""
    v = p1 - p0; L = float(np.linalg.norm(v)) + 1e-6; u = v / L
    a = p0 + u * 1.6; b = p1 - u * 1.6
    r = 0.92 + 0.16 * rng.random()
    def ln(img, a_, b_, c, w):
        cv2.line(img, tuple(int(x * 8) for x in a_), tuple(int(x * 8) for x in b_), c, w, cv2.LINE_AA, 3)
    # gölge
    ln(TUV, a + (1.6, 2.4), b + (1.6, 2.4), tuple(float(x) for x in KUMAS[int(a[1]), int(a[0])] * 0.62), 7)
    ln(TUV, a, b, tuple(float(x) for x in renk * r), 6)
    ln(TUV, a - (0.8, 1.1), b - (0.8, 1.1), tuple(float(x) for x in np.minimum(255, renk * r * 1.55 + 18)), 2)
    # burgu çizgileri
    for k in (0.33, 0.66):
        m = a + (b - a) * k
        n = np.array([-u[1], u[0]])
        ln(TUV, m - n * 2.4 - u * 1.2, m + n * 2.4 + u * 1.2, tuple(float(x) for x in renk * r * 0.7), 1)
    for q in (p0, p1):
        cv2.circle(TUV, (int(q[0] * 8), int(q[1] * 8)), 8, tuple(float(x) for x in KUMAS[int(q[1]), int(q[0])] * 0.55), -1, cv2.LINE_AA, 3)


SON = {"f": -1}


def ilerle(f):
    t = f / FPS; t_ = (f - 1) / FPS
    for z, p, renk in TUM:
        i0 = int(np.searchsorted(z, t_)); i1 = int(np.searchsorted(z, t))
        for i in range(max(1, i0), min(i1, len(p))):
            dikis(i, p[i - 1], p[i], renk)


def igne_ucu(t):
    """Şu an işlenen nokta ve yönü."""
    son = None
    for z, p, renk in TUM:
        if z[0] <= t:
            i = min(len(p) - 1, int(np.searchsorted(z, t)))
            son = (p[i], p[max(0, i - 1)], z[-1], renk)
    return son


pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T0), "-t", str(SURE), "-i", SES, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
rms = np.array([np.sqrt(np.mean(pcm[int(i / FPS * 16000):int((i + 1) / FPS * 16000)] ** 2) + 1e-9) for i in range(NF)])
rms = cv2.GaussianBlur((rms / rms.max()).reshape(-1, 1), (1, 7), 0).ravel()


def sm(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


# kamera: iğneyi yumuşakça izler
def kamera_yolu():
    cx, cy = KW / 2, SAT[0]["merkez"]
    yol = []
    for f in range(NF):
        t = f / FPS
        u = igne_ucu(t)
        aktif = [s for s in SAT if s["a"] - 0.6 <= t]
        hedef_y = aktif[-1]["merkez"] if aktif else SAT[0]["merkez"]
        hedef_x = KW / 2 if u is None else KW / 2 + (u[0][0] - KW / 2) * 0.55
        cx += (hedef_x - cx) * 0.045; cy += (hedef_y - cy) * 0.05
        # zum: yakın; nakarat girişinde geri çekil (işlenmiş kıta görünür), sonra yeniden yaklaş
        g1 = sm((t - (NAK - 2.6)) / 2.0); g2 = sm((t - (NAK + 0.9)) / 2.2)
        z = 1.2 - 0.48 * g1 + 0.48 * g2
        gy = cy * (1 - g1 + g2) + (SAT[1]["merkez"] + SAT[2]["merkez"]) / 2 * (g1 - g2) if g1 > g2 else cy
        if g1 > 0 and g2 < 1:
            mid = (SAT[0]["merkez"] + SAT[4]["merkez"]) / 2
            w = g1 * (1 - g2)
            gy = cy * (1 - w) + mid * w; gx = cx * (1 - w) + KW / 2 * w
        else:
            gx = cx
        yol.append((gx, gy, z))
    return yol


KAM = kamera_yolu()
YY = np.arange(1920, dtype=np.float32)[:, None]; XX = np.arange(1080, dtype=np.float32)[None, :]
ISIK = (0.82 + 0.3 * np.exp(-(((XX - 260) / 900) ** 2 + ((YY - 300) / 1100) ** 2)))[..., None]
VIN = (1 - 0.42 * np.clip(((XX - 540) / 820) ** 2 + ((YY - 960) / 1250) ** 2, 0, 1))[..., None]
ODAK = np.clip((np.abs(YY - 960) - 520) / 500, 0, 1)[..., None]


def kare(f):
    while SON["f"] < f:
        SON["f"] += 1; ilerle(SON["f"])
    t = f / FPS
    gx, gy, z = KAM[f]
    M = np.float32([[z, 0, 540 - gx * z], [0, z, 960 - gy * z]])
    fr = cv2.warpAffine(TUV, M, (1080, 1920), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # iğne ve gergin iplik
    u = igne_ucu(t)
    if u is not None and t <= u[2] + 0.25:
        p, q, _, renk = u
        d = p - q; d = d / (np.linalg.norm(d) + 1e-6)
        ang = math.atan2(d[1], d[0]) - 0.9 + 0.25 * math.sin(t * 9)
        tip = np.array([p[0] * z + M[0, 2], p[1] * z + M[1, 2]])
        dalis = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 2.6)          # iğne kumaşa girip çıkar
        L = 230 * z * (0.75 + 0.25 * dalis)
        eye = tip + np.array([math.cos(ang), math.sin(ang)]) * -L
        cv2.line(fr, (int(tip[0] + 10), int(tip[1] + 14)), (int(eye[0] + 22), int(eye[1] + 30)), tuple(float(x) for x in fr[min(1919, max(0, int(tip[1]))), min(1079, max(0, int(tip[0])))] * 0.55), max(2, int(6 * z)), cv2.LINE_AA)
        cv2.line(fr, (int(tip[0]), int(tip[1])), (int(eye[0]), int(eye[1])), (176, 182, 192), max(3, int(7 * z)), cv2.LINE_AA)
        cv2.line(fr, (int(tip[0] - 1), int(tip[1] - 2)), (int(eye[0] - 1), int(eye[1] - 2)), (250, 251, 253), max(1, int(2.2 * z)), cv2.LINE_AA)
    fr = fr * ISIK
    # sığ alan derinliği
    bl = cv2.resize(cv2.GaussianBlur(cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA), (0, 0), 2.2), (1080, 1920))
    fr = fr * (1 - ODAK) + bl * ODAK
    fr = fr * VIN
    if t < 0.3:
        fr *= t / 0.3
    if t > SURE - 0.8:
        fr *= max(0, (SURE - t) / 0.8)
    fr = fr + rng.normal(0, 2.0, (1920, 1080, 1)).astype(np.float32)
    out = np.clip(fr, 0, 255).astype(np.uint8)
    if OLCEK != 1.0:
        out = cv2.resize(out, (W, H), interpolation=cv2.INTER_AREA)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "x":
        ims = [cv2.resize(kare(int(float(v) * FPS)), (270, 480)) for v in sys.argv[2].split(",")]
        cv2.imwrite(sys.argv[3], cv2.cvtColor(np.concatenate(ims, 1), cv2.COLOR_RGB2BGR)); sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-ss", str(T0), "-t", str(SURE), "-i", SES, "-af", f"afade=t=in:d=0.3,afade=t=out:st={SURE - 1.0}:d=1.0",
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-b:v", "9M", "-maxrate", "12M",
                           "-bufsize", "18M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                           "-shortest", sys.argv[1]], stdin=subprocess.PIPE)
    for f in range(NF):
        ff.stdin.write(kare(f).tobytes())
    ff.stdin.close(); ff.wait(); print("done")
