"""Antik heykel profilinden noktalı (halftone) şarkı söyleyen baş: alt çene vokal enerjisine göre açılır.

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
    wj = cene_agirligi(x0, y0)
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
        a = -0.11 * agiz[f] * wj
        dx, dy = x0 - MENTESE[0], y0 - MENTESE[1]
        ca, sa = np.cos(a), np.sin(a)
        x = MENTESE[0] + dx * ca - dy * sa
        y = MENTESE[1] + dx * sa + dy * ca
        # baş salınımı: hafif dönüş + derinliğe göre paralaks + nefes gibi büyüme
        yaw = 0.05 * np.sin(faz)
        x = x + der * 38 * np.sin(faz) + (y - 800) * 0.02 * np.sin(faz + 0.6)
        y = y + 6 * np.sin(2 * faz)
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
