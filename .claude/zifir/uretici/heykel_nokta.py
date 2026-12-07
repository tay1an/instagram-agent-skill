"""Antik heykel profilinden noktalı (halftone) baş: şarkı boyunca belli açılarda başını eğip kaldırır.

Kaynak görsel: gorsel/heykel-profil.jpg = Wikimedia Commons "Antinous Mandragone profil.jpg" (kamu malı).
Noktalar heykelin yüzeyine bağlıdır; çene bölgesindeki noktalar kulak altındaki menteşe etrafında döner,
baş çok yavaş salınır. Açık krem zemin, gül kurusu noktalar, koyu serif söz.

Kullanım: heykel_nokta.py <tarif.json> <çıktı.mp4> [kucuk]   (tarif: nokta_yuz.py ile aynı alanlar)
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
from nokta_yuz import vokal_zarfi, yaz  # noqa: E402

W, H, FPS = 1080, 1920, 30
ZEMIN = np.array([243, 239, 234], np.float32)
MENTESE = np.array([560.0, 770.0])           # kaynak görselde çene menteşesi (kulak altı)
AGIZ = np.array([248.0, 930.0])              # dudakların birleştiği ön nokta
BOYUN = np.array([700.0, 1150.0])            # başın eğildiği eksen (boyun)
# (saniye, eğim derece: + yukarı bakış / - öne eğilme, dönüş -1..1: + izleyiciye doğru)
POZLAR = [(0.0, 4.0, 0.2), (1.8, -2.0, 0.6), (3.6, 1.0, 0.0), (4.8, 7.0, -0.4), (6.6, -4.0, 0.3), (8.2, 2.0, 0.5)]
KES_Y = 1290                                 # boyun altı kesilir
ADIM = 10.0                                  # kaynakta nokta aralığı (piksel)


def noktalar():
    im = cv2.imread(os.path.join(BURA, "gorsel", "heykel-profil.jpg"))[:, :, ::-1].astype(np.float32) / 255
    L = im @ np.array([0.299, 0.587, 0.114], np.float32)
    maske = (L > 0.10).astype(np.uint8)
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    Lb = cv2.GaussianBlur(L, (0, 0), 2.0)
    # yerel kontrast: kıvrım ve gölgeler belirginleşsin
    yerel = Lb - cv2.GaussianBlur(Lb, (0, 0), 18) * 0.85
    ys, xs = np.mgrid[ADIM / 2:KES_Y:ADIM, ADIM / 2:im.shape[1]:ADIM]
    sira = (np.arange(ys.shape[0]) % 2)[:, None] * ADIM / 2         # tuğla düzeni (altıgen ızgara)
    xs = xs + sira
    rng = np.random.default_rng(4)
    xs = xs + rng.normal(0, 0.6, xs.shape); ys = ys + rng.normal(0, 0.6, ys.shape)
    xi = np.clip(xs.astype(int), 0, im.shape[1] - 1); yi = np.clip(ys.astype(int), 0, im.shape[0] - 1)
    ic = maske[yi, xi] > 0
    x, y = xs[ic], ys[ic]
    lum = Lb[yi, xi][ic]; yr = yerel[yi, xi][ic]
    lo, hi = np.percentile(lum, 5), np.percentile(lum, 97)
    koy = np.clip(1 - (lum - lo) / (hi - lo), 0, 1) ** 0.9 * 0.7 + np.clip(-yr * 5, 0, 1) * 0.45 + 0.12
    koy = np.clip(koy, 0, 1)
    # derinlik: siluet kenarından uzaklık (yaklaşık), salınımda paralaks için
    dt = cv2.distanceTransform(maske, cv2.DIST_L2, 5)
    der = np.clip(dt[yi, xi][ic] / 160, 0, 1)
    return x, y, koy, der


def cene_agirligi(x, y):
    """Ağız-menteşe çizgisinin altındaki noktalar için 0..1; dudakta keskin, menteşeye doğru yumuşak geçiş."""
    d = MENTESE - AGIZ
    s = np.clip(((x - AGIZ[0]) * d[0] + (y - AGIZ[1]) * d[1]) / (d @ d), 0, 1)   # çizgi boyunca konum
    nx, ny = -d[1], d[0]; nn = np.hypot(nx, ny)
    alt = ((x - AGIZ[0]) * nx + (y - AGIZ[1]) * ny) / nn                          # çizginin altında +
    alt = -alt if (np.array([0.0, 1.0]) @ np.array([nx, ny])) < 0 else alt
    bant = 2.0 + 70 * s ** 1.5
    w = np.clip((alt + bant * 0.3) / bant, 0, 1)
    w *= np.clip((MENTESE[0] + 30 - x) / 90, 0, 1)                                # menteşe arkası sabit
    w *= np.clip((1150 - y) / 70, 0, 1)                                           # boyun sabit
    return w * (x < MENTESE[0] + 30)


def uret(tarif, cikti, kucuk):
    t0, sure = tarif["t0"], tarif["sure"]
    ses = os.path.join(BURA, tarif["ses"])
    sozler = srt_oku(os.path.join(BURA, tarif["srt"]))
    satirlar = [(s, e, t) for s, e, t in sozler if e > t0 and s < t0 + sure]
    agiz = vokal_zarfi(ses, t0, sure, satirlar)

    x0, y0, koy, der = noktalar()
    wb = np.clip((1250 - y0) / 220, 0, 1)                                       # boyun dibi sabit
    pz = np.array(tarif.get("pozlar", POZLAR), np.float64)
    if pz[-1, 0] < sure:
        pz = np.vstack([pz, [sure, pz[0, 1], pz[0, 2]]])                       # döngü: başa dön

    def poz(t):
        k = np.searchsorted(pz[:, 0], t, side="right") - 1
        k = min(max(k, 0), len(pz) - 2)
        u = (t - pz[k, 0]) / max(1e-6, pz[k + 1, 0] - pz[k, 0])
        u = 0.5 - 0.5 * np.cos(np.pi * np.clip(u, 0, 1))
        return pz[k, 1] + (pz[k + 1, 1] - pz[k, 1]) * u, pz[k, 2] + (pz[k + 1, 2] - pz[k, 2]) * u
    renk_a = np.array([222, 150, 150], np.float32)       # açık gül
    renk_k = np.array([150, 52, 66], np.float32)         # şarap
    renk = renk_a[None] * (1 - koy[:, None]) + renk_k[None] * koy[:, None]
    yaricap = 1.0 + 4.6 * koy ** 1.1
    olc = float(tarif.get("olcek", 0.92))
    ox = W / 2 - 660 * olc; oy = H * 0.07
    rng = np.random.default_rng(9)
    faz0 = rng.uniform(0, 2 * np.pi, len(x0))

    lyr = [(s - t0, e - t0, R.text_layer(t, R.font(R.F_SERIF, 64, 500), 900, H * 0.735)) for s, e, t in satirlar]
    lyr = [(-1.0 if k == 0 and s < 1.2 else s, e, L) for k, (s, e, L) in enumerate(lyr)]
    if lyr and sure - lyr[-1][1] < 4:
        lyr[-1] = (lyr[-1][0], sure + 1, lyr[-1][2])
    tag = R.text_layer(tarif.get("kunye", "ZİFİR"), R.font(R.F_SANS, 30), 960, H * 0.795)
    son = R.text_layer(tarif["son_yazi"], R.font(R.F_SANS, 34), 960, H * 0.825) if tarif.get("son_yazi") else None

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{t0}", "-t", f"{sure}", "-i", ses, "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.03,afade=t=out:st={sure - 0.25}:d=0.25",
        "-c:v", "libx264", "-preset", "medium", "-crf", "27" if kucuk else "19", "-maxrate", "3500k" if kucuk else "9000k",
        "-bufsize", "9000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    n = round(sure * FPS)
    alt_sinir = (KES_Y - 160)
    for f in range(n):
        t = f / FPS
        faz = 2 * np.pi * t / sure
        # çene: menteşe etrafında dönüş (görüntü koordinatında negatif açı = çene aşağı)
        # baş hareketi: anahtar pozlar arasında yumuşak geçiş (boyun eksenli eğilme + hafif dönüş paralaksı)
        egim, donus = poz(t)
        egim += 0.6 * agiz[f]                                                   # vokalle küçük kalkış
        a = np.radians(egim) * wb
        dx, dy = x0 - BOYUN[0], y0 - BOYUN[1]
        ca, sa = np.cos(a), np.sin(a)
        x = BOYUN[0] + dx * ca - dy * sa
        y = BOYUN[1] + dx * sa + dy * ca
        x = x + der * 45 * donus * wb
        yaw = 0.05 * donus
        z = 1 + 0.015 * np.sin(faz + 1.3)
        px = ox + (x - 640) * olc * z + 640 * olc
        py = oy + y * olc * z
        par = 0.85 + 0.15 * np.sin(faz0 + 4 * faz)                                 # hafif ışıltı
        r = yaricap * par * (1 + 0.04 * yaw)
        sol = np.clip((alt_sinir + 160 - y0) / 160, 0, 1)                          # boyun altı silinerek biter
        fr = np.empty((H, W, 3), np.float32); fr[:] = ZEMIN
        for i in np.argsort(-yaricap):
            if sol[i] <= 0.02:
                continue
            col = ZEMIN + (renk[i] - ZEMIN) * sol[i]
            cv2.circle(fr, (int(px[i] * 4), int(py[i] * 4)), max(2, int(r[i] * 4 * (0.5 + 0.5 * sol[i]))),
                       col.tolist(), -1, cv2.LINE_AA, 2)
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
