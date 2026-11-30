"""Zifir — Uzak: 'Buğu' YouTube lyric video (16:9, şarkının tamamı). Cam başta temiz, buğulanır; her satır
buğuya yazılır; müzik arasında cam silinir ve yeniden buğulanır; finalde buğu alttan açılır.
Kullanım: bugu_yt.py out.mp4 [olcek] | bugu_yt.py x "t1,t2" sheet.jpg
"""
import math, os, subprocess, sys
import numpy as np, cv2
from yazi_yol import yollar

BURA = os.path.dirname(os.path.abspath(__file__))
OLCEK = float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] != "x" else 1.0
S = OLCEK
GW, GH = 1920, 1080
W, H, FPS = int(GW * S) // 2 * 2, int(GH * S) // 2 * 2, 30
SES = os.path.join(BURA, "uzak.m4a")
T0, SURE = 0.0, 176.8
NF = int(SURE * FPS)
SIL = 79.9               # müzik arası: cam silinir
ACIL = 157.0             # final: buğu alttan açılır
rng = np.random.default_rng(11)

def srt_oku():
    import re
    bloklar = open(os.path.join(BURA, "subs.srt"), encoding="utf-8").read().strip().split("\n\n")
    out = []
    for bl in bloklar:
        sat = bl.strip().split("\n")
        if len(sat) < 3 or sat[2].startswith("["):
            continue
        z = re.findall(r"(\d+):(\d+):(\d+),(\d+)", sat[1])
        t = [int(h) * 3600 + int(m) * 60 + int(s_) + int(ms) / 1000 for h, m, s_, ms in z]
        out.append((t[0], t[1], " ".join(sat[2:]).strip()))
    return out


SIRA = [(380, 300, -2), (640, -260, 1.5), (880, 180, -1)]   # (y, x kayması, açı)
SATIRLAR = [(a_, b_, [m], SIRA[i % 3][0], SIRA[i % 3][2], SIRA[i % 3][1]) for i, (a_, b_, m) in enumerate(srt_oku())]
BOYUT = 118
KAL = 22.0     # parmak izi kalınlığı (1080 ölçeğinde)


def satir_hazirla():
    out = []
    for t0, t1, satirlar, cy, aci, xk in SATIRLAR:
        t0 -= T0; t1 -= T0
        parcalar = []
        from yazi_yol import maske
        gen = max(maske(s, 100, 500).shape[1] for s in satirlar)
        boy = int(min(150, 100 * 1150 / gen))
        cx = GW / 2 + xk * min(1.0, max(0.0, (1150 - gen * boy / 100) / 500))
        for i, s in enumerate(satirlar):
            y, w, h = yollar(s, boy, 500)
            oy = cy + (i - (len(satirlar) - 1) / 2) * boy * 1.0
            for a in y:
                b = a.copy(); b[:, 0] += cx - w / 2; b[:, 1] += oy - h / 2
                # hafif eğim
                r = math.radians(aci)
                x, yy = b[:, 0] - cx, b[:, 1] - cy
                b[:, 0] = cx + x * math.cos(r) - yy * math.sin(r); b[:, 1] = cy + x * math.sin(r) + yy * math.cos(r)
                parcalar.append(b)
        uz = [float(np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1))) + 1 for p in parcalar]
        bosluk = 0.06
        yaz = min(t1 - t0, 3.6) * 0.78 - bosluk * len(parcalar)
        hiz = sum(uz) / max(0.5, yaz)
        zam = []; t = t0 + 0.05
        for p, u in zip(parcalar, uz):
            seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            zam.append(t + seg / hiz); t += u / hiz + bosluk
        out.append((t0, parcalar, zam, boy * 0.2))
    return out


SAT = satir_hazirla()

# ---------- şehir (camın dışında, odak dışı)
GOK = np.ones((GH, GW), np.float32)


def sehir():
    g = np.zeros((GH, GW, 3), np.float32)
    yy = np.linspace(0, 1, GH)[:, None, None]
    g[:] = np.array([10, 14, 26]) * (1 - yy) + np.array([22, 26, 40]) * yy
    r = np.random.default_rng(3)
    x = 0
    while x < GW:
        bw = int(r.integers(90, 230)); top = int(r.integers(470, 760))
        cv2.rectangle(g, (x, top), (x + bw, GH), (14, 16, 24), -1)
        cv2.rectangle(GOK, (x, top), (x + bw, GH), 0, -1)
        for wy in range(top + 24, 900, 32):
            for wx in range(x + 12, x + bw - 14, 24):
                if r.random() < 0.28:
                    c = (255, 196, 120) if r.random() < 0.75 else (170, 210, 255)
                    cv2.rectangle(g, (wx, wy), (wx + 9, wy + 13), tuple(v * r.uniform(0.4, 1.0) for v in c), -1)
        x += bw + int(r.integers(-10, 20))
    for _ in range(40):
        cx, cy = int(r.integers(0, GW)), int(r.integers(800, 1040))
        cv2.circle(g, (cx, cy), int(r.integers(6, 12)), (255, 180, 90), -1)
    return g


SEHIR = sehir()
SEHIR_B = cv2.GaussianBlur(SEHIR, (0, 0), 9)
SEHIR_N = cv2.GaussianBlur(SEHIR, (0, 0), 4)

ARABA = [(rng.uniform(-200, GW + 200), rng.uniform(930, 1060), rng.choice([-1, 1]) * rng.uniform(40, 110),
          rng.choice([0, 1], p=[0.6, 0.4]), rng.uniform(16, 34)) for _ in range(22)]


def dis_dunya(t, netlik):
    """Camın arkası: sabit şehir + hareketli araba ışığı bokehleri. netlik 0-1 (silinince keskinleşir)."""
    buf = np.zeros((GH // 4, GW // 4, 3), np.float32)
    for x0, y0, v, tip, r in ARABA:
        x = (x0 + v * t) % (GW + 400) - 200
        c = (255, 70, 50) if tip else (255, 230, 190)
        cv2.circle(buf, (int(x / 4), int(y0 / 4)), max(2, int(r / 4)), c, -1, cv2.LINE_AA)
    buf = cv2.GaussianBlur(buf, (0, 0), 1.6)
    bok = cv2.resize(buf, (GW, GH), interpolation=cv2.INTER_LINEAR) * 1.1
    base = SEHIR_B * (1 - netlik) + SEHIR_N * netlik
    return base + bok


# ---------- buğu dokusu (mikro damlacık)
def doku():
    n = rng.normal(0, 1, (GH // 2, GW // 2)).astype(np.float32)
    n = cv2.GaussianBlur(n, (0, 0), 1.0)
    n = cv2.resize(n, (GW, GH))
    k = cv2.GaussianBlur(rng.normal(0, 1, (GH // 24, GW // 24)).astype(np.float32), (0, 0), 1.5)
    k = cv2.resize(k, (GW, GH), interpolation=cv2.INTER_CUBIC)
    return n * 0.5, k


DOKU, LEKE = doku()
BUGU_RENK = np.array([168, 178, 194], np.float32)


class Damla:
    def __init__(s, x, y, t):
        s.x, s.y, s.t0 = x, y, t
        s.v = 0.0; s.kut = rng.uniform(0.6, 1.0); s.dur = rng.uniform(0.2, 1.4)


class Durum:
    def __init__(s):
        s.C = np.ones((GH, GW), np.float32)          # açıklık: başta cam temiz, buğulanır
        s.damlalar = []; s.f = -1
        s.yas = np.full((GH, GW), 10.0, np.float32)  # yeniden buğulanma için yaş


D = Durum()


def ilerle(f):
    t = f / FPS; dt = 1 / FPS
    yeni = np.zeros((GH // 2, GW // 2), np.float32)
    # parmak
    for (ts, parcalar, zam, kal) in SAT:
        if t < ts or t > ts + 4.5:
            continue
        for p, z in zip(parcalar, zam):
            i0 = np.searchsorted(z, t - dt); i1 = np.searchsorted(z, t)
            if i1 > i0:
                seg = p[max(0, i0 - 1):i1 + 1] / 2
                cv2.polylines(yeni, [np.round(seg * 4).astype(np.int32)], False, 1.0, int(kal / 2), cv2.LINE_AA, 2)
                # bazen harften damla doğar
                if rng.random() < 0.0025 * (i1 - i0) and len(D.damlalar) < 14:
                    q = p[min(i1, len(p) - 1)]
                    D.damlalar.append(Damla(q[0], q[1] + kal * 0.4, t + rng.uniform(0.6, 2.5)))
    yy = np.arange(0, GH, 2, dtype=np.float32)[:, None]; xx = np.arange(0, GW, 2, dtype=np.float32)[None, :]
    # müzik arası: avuçla tek hamlede silme
    if SIL <= t < SIL + 1.6:
        g = sm((t - SIL) / 1.4)
        kenar = -300 + (GW + 700) * g
        egri = kenar - 0.0004 * (yy - GH / 2) ** 2
        bant = np.clip((1 - np.abs(yy - GH / 2) / (GH * 0.46)) * 4, 0, 1)
        yeni = np.maximum(yeni, np.clip((egri - xx) / 70, 0, 1) * bant)
        if f % 2 == 0 and g > 0.15 and len(D.damlalar) < 60:
            D.damlalar.append(Damla(min(GW - 20, max(20, kenar - rng.uniform(0, 400))), GH / 2 + rng.choice([-1, 1]) * rng.uniform(GH * 0.4, GH * 0.47), t + rng.uniform(0.2, 1.5)))
    # final: buğu alttan yukarı kendiliğinden açılır
    if t >= ACIL:
        g = sm((t - ACIL) / 9.0)
        sinir = GH * (1.05 - 1.2 * g) + 40 * np.sin(xx / 170 + t * 0.4)
        yeni = np.maximum(yeni, np.clip((yy - sinir) / 120, 0, 1))
    # ortam: ara sıra kendiliğinden süzülen damla
    if rng.random() < 0.02 and len(D.damlalar) < 60:
        D.damlalar.append(Damla(rng.uniform(40, GW - 40), rng.uniform(20, GH * 0.5), t))
    yeni = cv2.GaussianBlur(yeni, (0, 0), 1.2)
    yeni = cv2.resize(yeni, (GW, GH))
    D.yas[yeni > 0.3] = 0
    D.C = np.maximum(D.C, yeni)
    # yeniden buğulanma: eski izler yavaşça kapanır (silinen alan daha yavaş)
    D.yas += dt
    if t < 9.0:                       # giriş: temiz cam buğulanır
        D.C *= math.exp(-dt / 2.2) if t > 1.0 else 1.0
    elif t >= ACIL:
        pass
    else:
        ara = SIL + 1.6 <= t < 102.5
        tau = 5.5 if ara else 3.2
        D.C *= np.where(D.yas > (2.0 if ara else 3.0), math.exp(-dt / tau), 1.0).astype(np.float32)
    # damlalar: takıl-kay hareketi, arkasında ince açık iz
    iz = np.zeros((GH // 2, GW // 2), np.float32)
    for d in D.damlalar:
        if t < d.t0:
            continue
        if rng.random() < 0.04:
            d.dur = rng.uniform(0.1, 0.8)
        if d.dur > 0:
            d.dur -= dt; d.v *= 0.7
        else:
            d.v = min(260, d.v + 900 * dt)
        y0 = d.y; d.y += d.v * dt; d.x += rng.normal(0, 0.4)
        cv2.line(iz, (int(d.x / 2 * 4), int(y0 / 2 * 4)), (int(d.x / 2 * 4), int(d.y / 2 * 4)), 0.9 * d.kut, max(1, int(5 * d.kut)), cv2.LINE_AA, 2)
    D.damlalar = [d for d in D.damlalar if d.y < GH + 60]
    iz = cv2.resize(cv2.GaussianBlur(iz, (0, 0), 0.7), (GW, GH))
    D.yas[iz > 0.3] = 0
    D.C = np.maximum(D.C, iz)


def sm(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T0), "-t", str(SURE), "-i", SES, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
rms = np.array([np.sqrt(np.mean(pcm[int(i / FPS * 16000):int((i + 1) / FPS * 16000)] ** 2) + 1e-9) for i in range(NF)])
rms = cv2.GaussianBlur((rms / rms.max()).reshape(-1, 1), (1, 7), 0).ravel()
YY = np.arange(GH, dtype=np.float32)[:, None]; XX = np.arange(GW, dtype=np.float32)[None, :]
VIN = (1 - 0.5 * np.clip(((XX - GW / 2) / (GW * 0.85)) ** 2 + ((YY - GH / 2) / (GH * 0.75)) ** 2, 0, 1))[..., None]


def kare(f):
    while D.f < f:
        D.f += 1; ilerle(D.f)
    t = f / FPS
    e = float(rms[min(f, NF - 1)])
    net = max(sm((t - SIL - 0.3) / 1.5) * (1 - sm((t - 92) / 8)), sm((t - ACIL) / 8), 1 - sm((t - 0.5) / 4))
    dis = dis_dunya(t, net)
    kucuk = cv2.resize(dis, (GW // 8, GH // 8), interpolation=cv2.INTER_AREA)
    bugu = cv2.resize(cv2.GaussianBlur(kucuk, (0, 0), 5), (GW, GH), interpolation=cv2.INTER_CUBIC)
    sis = 0.52 + 0.06 * LEKE
    bugu = bugu * (1 - sis[..., None] * 0.5) + BUGU_RENK * sis[..., None] * 0.55 + DOKU[..., None] * 9
    C = np.clip(D.C, 0, 1)
    Ck = C[..., None]
    # su kenarı: yazının kenarında ince parlak hat ve koyu iç gölge
    gb = cv2.GaussianBlur(C, (0, 0), 2.2)
    kenar = np.clip(gb - C, 0, 1) * 3.0
    ic = dis * 0.95 + np.array([10, 12, 18], np.float32) + DOKU[..., None] * 2 + (1 - YY / GH)[..., None] * 8
    fr = bugu * (1 - Ck) + ic * Ck
    fr = fr + kenar[..., None] * np.array([200, 210, 225], np.float32) * 0.5
    fr = fr * VIN
    if t < 0.35:
        fr *= t / 0.35
    if t > SURE - 3.0:
        fr *= max(0, (SURE - t) / 3.0)
    fr = fr + rng.normal(0, 2.2, (GH, GW, 1)).astype(np.float32)
    out = np.clip(fr, 0, 255).astype(np.uint8)
    if S != 1.0:
        out = cv2.resize(out, (W, H), interpolation=cv2.INTER_AREA)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "x":
        ims = [cv2.resize(kare(int(float(v) * FPS)), (480, 270)) for v in sys.argv[2].split(",")]
        cv2.imwrite(sys.argv[3], cv2.cvtColor(np.concatenate(ims, 1), cv2.COLOR_RGB2BGR)); sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-ss", str(T0), "-t", str(SURE), "-i", SES, "-af", f"afade=t=in:d=0.3,afade=t=out:st={SURE - 3.0}:d=3.0",
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                           "-shortest", sys.argv[1]], stdin=subprocess.PIPE)
    for f in range(NF):
        ff.stdin.write(kare(f).tobytes())
    ff.stdin.close(); ff.wait(); print("done")
