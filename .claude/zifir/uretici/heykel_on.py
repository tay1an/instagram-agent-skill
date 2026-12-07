"""Karşıdan bakan antik heykel başı, noktalardan (3B nokta bulutu). Baş yavaş ve ağır, çapraz bir
sekiz çizerek döner; noktalar vuruşlarla dağılıp yüz kaybolur, belli anlarda toparlanınca yüz belirir.

Kaynak görsel: gorsel/heykel-on.jpg = Wikimedia Commons "British Museum Roman Empire 18022019 Marble bust of
Antinous 5863.jpg" (CC0). Derinlik: baş elipsoidi + burun/göz/çene biçimleri + yüzey ayrıntısı (parlaklıktan).

Kullanım: heykel_on.py <tarif.json> <çıktı.mp4> [kucuk]
tarif: nokta_yuz.py alanları; isteğe bağlı "pozlar": [[vuruş, sapma_derece, eğim_derece], ...]
"""
import json
import os
import subprocess
import sys

ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
BURA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURA)
import numpy as np  # noqa: E402
import cv2  # noqa: E402
import reels as R  # noqa: E402
from stok_video import srt_oku  # noqa: E402
from nokta_yuz import yaz  # noqa: E402

W, H, FPS = 1080, 1920, 30
ZEMIN = np.array([243, 239, 234], np.float32)
MERKEZ = np.array([675.0, 560.0])
ADIM = 9.0
# (vuruş no, sapma: + izleyicinin sağına, eğim: + yukarı) — çapraz doğrultular
POZLAR = [(0, 0, 0), (2, -18, 8), (4, 15, -6), (6, -12, -7), (8, 18, 7), (10, -7, 4), (12, 14, -8), (14, -16, 5)]


def g(x, y, cx, cy, sx, sy):
    return np.exp(-((x - cx) ** 2 / sx ** 2 + (y - cy) ** 2 / sy ** 2))


def bulut():
    im = cv2.imread(os.path.join(BURA, "gorsel", "heykel-on.jpg"))
    m = np.zeros(im.shape[:2], np.uint8)
    cv2.grabCut(im, m, (300, 70, 760, 1000), np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT)
    mk = ((m == 1) | (m == 3)).astype(np.uint8)
    cs, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mk = np.zeros_like(mk); cv2.drawContours(mk, [max(cs, key=cv2.contourArea)], -1, 1, -1)
    mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    rgb = im[:, :, ::-1].astype(np.float32) / 255
    L = cv2.GaussianBlur(rgb @ np.array([0.299, 0.587, 0.114], np.float32), (0, 0), 1.5)
    yerel = L - cv2.GaussianBlur(L, (0, 0), 14)
    hh, ww = L.shape
    Y, X = np.mgrid[0:hh, 0:ww].astype(np.float32)
    # derinlik (piksel): baş elipsoidi, boyunda silindir
    e = 1 - ((X - 675) / 370) ** 2 - ((Y - 540) / 470) ** 2
    z = np.sqrt(np.clip(e, 0, 1)) * 300
    boyun = np.sqrt(np.clip(1 - ((X - 690) / 240) ** 2, 0, 1)) * 230
    z = np.where(Y > 820, np.maximum(z, boyun * np.clip((Y - 760) / 120, 0, 1)), z)
    z += 95 * np.exp(-((X - 682) / (26 + 0.25 * np.clip(Y - 520, 0, 140))) ** 2) * np.clip((Y - 500) / 140, 0, 1) * (Y < 665)
    z += 30 * g(X, Y, 682, 648, 45, 22)                       # burun ucu, kanatlar
    z -= 45 * g(X, Y, 568, 498, 60, 32) + 45 * g(X, Y, 792, 498, 60, 32)   # göz çukurları
    z += 18 * g(X, Y, 568, 500, 34, 16) + 18 * g(X, Y, 792, 500, 34, 16)   # göz küreleri
    z += 22 * g(X, Y, 690, 715, 70, 28) + 28 * g(X, Y, 690, 815, 80, 38)   # dudaklar, çene
    z += 22 * g(X, Y, 680, 420, 200, 45)                      # alın
    z += 90 * yerel                                           # yüzey ayrıntısı (saç bukleleri)
    gy, gx = np.gradient(cv2.GaussianBlur(z, (0, 0), 6))
    nn = np.sqrt(gx ** 2 + gy ** 2 + 1)
    ys, xs = np.mgrid[ADIM / 2:hh:ADIM, ADIM / 2:ww:ADIM]
    xs = xs + (np.arange(ys.shape[0]) % 2)[:, None] * ADIM / 2
    rng = np.random.default_rng(4)
    xs = xs + rng.normal(0, 0.5, xs.shape); ys = ys + rng.normal(0, 0.5, ys.shape)
    xi = np.clip(xs.astype(int), 0, ww - 1); yi = np.clip(ys.astype(int), 0, hh - 1)
    ic = (mk[yi, xi] > 0) & (ys < 1060)
    xi, yi = xi[ic], yi[ic]
    lum = L[yi, xi]
    lo, hi = np.percentile(lum, 4), np.percentile(lum, 98)
    koy = np.clip(1 - (lum - lo) / (hi - lo), 0, 1) ** 0.9 * 0.8 + np.clip(-yerel[yi, xi] * 6, 0, 1) * 0.5 + 0.08
    N = np.stack([-gx[yi, xi], -gy[yi, xi], np.ones(len(xi))], -1) / nn[yi, xi, None]
    sol = np.clip((1060 - ys[ic]) / 150, 0, 1)
    return xs[ic], ys[ic], z[yi, xi], np.clip(koy, 0, 1), N, sol


def ritim(ses, t0, sure):
    """Kare başına vuruş nabzı (0..1) ve ilk vuruşun zamanı, vuruş aralığı."""
    sr = 8000
    def oku(af):
        return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(sure + 0.3), "-i", ses,
                                             "-ac", "1", "-ar", str(sr), "-af", af, "-f", "f32le", "-"],
                                            capture_output=True).stdout, np.float32)
    n = int(sure * FPS) + 2; hop = sr // FPS
    def zarf(x):
        e = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop + hop // 2] ** 2) + 1e-9) for i in range(n)])
        return np.clip(np.diff(np.log(e), prepend=np.log(e[0])), 0, None)
    o = zarf(oku("lowpass=f=160")) * 1.0 + zarf(oku("highpass=f=1500")) * 0.6
    o = o / (np.percentile(o, 98) + 1e-6)
    # tempo ve faz: 0.4-1.0 sn aralığında öz ilinti
    ac = np.correlate(o - o.mean(), o - o.mean(), "full")[n - 1:]
    lag = np.arange(len(ac)) / FPS
    m = (lag > 0.5) & (lag < 0.72)
    aralik = lag[m][np.argmax(ac[m])]
    fazlar = np.linspace(0, aralik, 30, endpoint=False)
    puan = [sum(o[int(round((p + k * aralik) * FPS))] for k in range(int(sure / aralik)) if int(round((p + k * aralik) * FPS)) < n)
            for p in fazlar]
    ilk = fazlar[int(np.argmax(puan))]
    p = np.zeros(n); y = 0.0
    for i in range(n):
        y = max(np.clip(o[i], 0, 1), y * 0.80)
        p[i] = y
    return p, ilk, aralik


def uret(tarif, cikti, kucuk):
    t0, sure = tarif["t0"], tarif["sure"]
    ses = os.path.join(BURA, tarif["ses"])
    sozler = srt_oku(os.path.join(BURA, tarif["srt"]))
    satirlar = [(s, e, t) for s, e, t in sozler if e > t0 and s < t0 + sure]
    puls, ilk, aralik = ritim(ses, t0, sure)
    print(f"vuruş aralığı {aralik:.3f} sn ({60 / aralik:.0f} BPM), ilk vuruş {ilk:.2f} sn", flush=True)

    x0, y0, z0, koy, N, sol = bulut()
    renk_a = np.array([226, 160, 160], np.float32)
    renk_k = np.array([150, 48, 64], np.float32)
    renk = renk_a[None] * (1 - koy[:, None]) + renk_k[None] * koy[:, None]
    taban = 1.5 + 3.9 * koy ** 1.2
    merkez_uz = np.hypot(x0 - MERKEZ[0], y0 - MERKEZ[1])
    rg = np.random.default_rng(11)
    dag_aci = rg.uniform(0, 2 * np.pi, len(x0)); dag_hiz = rg.uniform(-1, 1, len(x0))
    dag_uz = rg.uniform(10, 70, len(x0)) * (0.6 + merkez_uz / 600)
    rast_w = rg.uniform(4, 11, len(x0)); rast_f = rg.uniform(0, 2 * np.pi, len(x0))
    ort_r = float(np.mean(1.5 + 3.9 * koy ** 1.2))
    # yüzün belirdiği anlar (vuruş numarası, netlik): vuruşa oturan dağılma ve toparlanma
    nk = np.array(tarif.get("netlik", [(0, 1), (2, 1), (4, 0), (5.5, 0), (7, 1), (10, 1), (12, 0), (13, 0), (15, 1)]), float)
    nk[:, 0] = nk[:, 0] * 0 + nk[:, 0]
    zt = [0.0] + [ilk + b * aralik for b in nk[1:-1, 0]] + [sure]
    zt = np.array(zt); nv = nk[:, 1]

    def netlik(t):
        k = min(max(np.searchsorted(zt, t, side="right") - 1, 0), len(zt) - 2)
        u = np.clip((t - zt[k]) / max(1e-6, zt[k + 1] - zt[k]), 0, 1)
        u = u * u * (3 - 2 * u)
        return nv[k] + (nv[k + 1] - nv[k]) * u

    pz = [(ilk + b * aralik, np.radians(s), np.radians(e)) for b, s, e in tarif.get("pozlar", POZLAR)]
    pz = [(0.0, pz[0][1], pz[0][2])] + [p for p in pz if 0 < p[0] < sure - 0.3] + [(sure, pz[0][1], pz[0][2])]
    pz = np.array(pz)

    def poz(t):
        k = min(max(np.searchsorted(pz[:, 0], t, side="right") - 1, 0), len(pz) - 2)
        u = np.clip((t - pz[k, 0]) / max(1e-6, pz[k + 1, 0] - pz[k, 0]), 0, 1)
        u = u * u * (3 - 2 * u)
        u = u + 0.08 * np.sin(np.pi * u) * (1 - u) * 4                        # hafif fazla dönüp yerine oturma
        return pz[k, 1] + (pz[k + 1, 1] - pz[k, 1]) * u, pz[k, 2] + (pz[k + 1, 2] - pz[k, 2]) * u

    olc = 1.28
    cx, cy = W / 2, H * 0.335
    lyr = [(s - t0, e - t0, R.text_layer(t, R.font(R.F_SERIF, 64, 500), 900, H * 0.745)) for s, e, t in satirlar]
    lyr = [(-1.0 if k == 0 and s < 1.2 else s, e, L) for k, (s, e, L) in enumerate(lyr)]
    if lyr and sure - lyr[-1][1] < 4:
        lyr[-1] = (lyr[-1][0], sure + 1, lyr[-1][2])
    tag = R.text_layer(tarif.get("kunye", "ZİFİR"), R.font(R.F_SANS, 30), 960, H * 0.805)
    son = R.text_layer(tarif["son_yazi"], R.font(R.F_SANS, 34), 900, H * 0.84) if tarif.get("son_yazi") else None

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{t0}", "-t", f"{sure}", "-i", ses, "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.03,afade=t=out:st={sure - tarif.get('ses_sonu', 0.25)}:d={tarif.get('ses_sonu', 0.25)}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "27" if kucuk else "19", "-maxrate", "3500k" if kucuk else "9000k",
        "-bufsize", "9000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    n = round(sure * FPS)
    for f in range(n):
        t = f / FPS
        # yavaş, ağır baş hareketi: döngü boyunca çapraz sekiz çizen tek bir salınım
        ff_ = 2 * np.pi * t / sure * tarif.get("salinim", 1)
        yaw = np.radians(tarif.get("sapma", 13)) * np.sin(ff_)
        pitch = np.radians(tarif.get("egim", 6)) * np.sin(2 * ff_ + 0.5) + np.radians(0.6) * puls[f]
        c = netlik(t)
        X, Y, Z = x0 - MERKEZ[0], y0 - MERKEZ[1], z0
        cyw, syw, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
        X2 = X * cyw + Z * syw; Z2 = -X * syw + Z * cyw
        Y2 = Y * cp - Z2 * sp; Z3 = Y * sp + Z2 * cp
        nx2 = N[:, 0] * cyw + N[:, 2] * syw; nz2 = -N[:, 0] * syw + N[:, 2] * cyw
        nz3 = N[:, 1] * sp + nz2 * cp
        per = 1400 / (1400 - Z3)
        px = cx + X2 * olc * per; py = cy + Y2 * olc * per
        # dağılma: yüz netliği düşünce noktalar yerinden kayar, boyutları kendi kafasına göre titreşir
        dag = (1 - c) ** 1.3
        aci = dag_aci + 0.35 * t * dag_hiz
        px = px + np.cos(aci) * dag_uz * dag; py = py + np.sin(aci) * dag_uz * dag
        gor = np.clip(nz3 * 2.5 + 0.2, 0, 1) * sol
        # ritim: nabız + merkezden dışa yayılan dalga (vuruş aralığında bir tur)
        faz = 2 * np.pi * (t - ilk) / aralik
        dalga = 1 + (0.18 + 0.22 * puls[f]) * np.sin(merkez_uz / 55 - faz)
        r_dogru = taban * (0.92 + 0.18 * puls[f]) * (1 + 0.08 * np.sin(merkez_uz / 55 - faz)) * per * olc / 1.15
        r_rast = ort_r * (0.15 + 1.7 * (0.5 + 0.5 * np.sin(rast_w * t + rast_f))) * (0.8 + 0.6 * puls[f]) * per * olc / 1.15
        r = r_dogru * c + r_rast * (1 - c)
        acik = 1 + 0.08 * puls[f]
        fr = np.empty((H, W, 3), np.float32); fr[:] = ZEMIN
        for i in np.argsort(Z3):
            a = gor[i]
            if a < 0.04 or r[i] < 0.4:
                continue
            col = ZEMIN + (renk[i] * min(1.0, acik * (0.9 + 0.1 * a)) - ZEMIN) * a
            cv2.circle(fr, (int(px[i] * 4), int(py[i] * 4)), max(2, int(r[i] * 4)), col.tolist(), -1, cv2.LINE_AA, 2)
        for s, e, L in lyr:
            if s - 0.05 <= t <= e:
                al = min(1, (t - s + 0.05) / 0.25, (e - t) / 0.2)
                yaz(fr, L, max(0, al) * 0.92, (60, 40, 44), int(12 * (1 - min(1, (t - s + 0.05) / 0.4))))
        yaz(fr, tag, 0.75, (110, 90, 92))
        if son is not None and t > sure - 2.2:
            yaz(fr, son, min(1, (t - sure + 2.2) / 0.35) * 0.85, (110, 90, 92))
        ff.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    uret(json.load(open(ARGS[0], encoding="utf-8")), ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
