"""Kullanıcının vapur videosu: martı simiti elden kapar. Gerçek hızda akar, kapış anına doğru yavaş çekime
iner, kapış karesinde donar (yavaş yakınlaşma) ve ekrana şarkı adı + platformlar gelir. Ekranda söz yok.

Kullanım: simit_an.py <kaynak.mov> <çıktı.mp4> [kucuk]
"""
import os, subprocess, sys
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import cv2  # noqa: E402
import reels as R  # noqa: E402

W, H, FPS = 1080, 1920, 30
A_SON = 10.8     # gerçek hızın bittiği kaynak saniyesi
KAPIS = 11.30    # gagası simitte (kaynak saniyesi)
RAMPA = 1.5      # yavaşlama süresi (çıktı)
DONMA = 4.0      # donuk kare süresi
YAZI = 1.6       # donmadan kaç sn sonra şarkı yazısı gelir (son 2,4 sn)
VURUS = 39.86    # şarkıda nakaratın girdiği an: donma buna denk gelir
SURE = A_SON + RAMPA + DONMA
T0 = VURUS - (A_SON + RAMPA)


def kaynak_saniye(u):
    if u <= A_SON:
        return u
    if u <= A_SON + RAMPA:
        p = (u - A_SON) / RAMPA
        return A_SON + (KAPIS - A_SON) * (1 - (1 - p) ** 3)   # başta hız 1, sonda 0
    return KAPIS


def canli(o):
    """Renkleri koru, canlandır: doygunluk + hafif kontrast (soluk filtre yok)."""
    L = o.mean(2, keepdims=True)
    o = L + (o - L) * 1.22
    return np.clip((o - 128) * 1.06 + 128, 0, 255)


def takip(kareler):
    xs = []
    for f in kareler:
        s = cv2.resize(f, (480, 270)).astype(np.float32)
        bg = cv2.medianBlur(s.astype(np.uint8), 31).astype(np.float32)
        d = np.abs(s - bg).sum(2); d[230:] = 0
        m = d > 60
        if m.sum() > 30:
            yy, xx = np.nonzero(m); w = d[m]; xs.append((xx * w).sum() / w.sum() / 480)
        else:
            xs.append(np.nan)
    xs = np.array(xs); t = np.arange(len(xs)) / FPS
    ok = ~np.isnan(xs); xs = np.interp(t, t[ok], xs[ok])
    k = np.ones(31) / 31
    for _ in range(2):
        xs = np.convolve(np.pad(xs, 15, mode="edge"), k, "valid")
    # kapışa yaklaşırken el + gaga + martı kadrajda: merkez 0.30
    a = np.clip((t - 10.2) / 0.6, 0, 1); a = a * a * (3 - 2 * a)
    return xs * (1 - a) + 0.25 * a


def main(src, cikti, kucuk):
    cap = cv2.VideoCapture(src); kareler = []
    while True:
        ok, f = cap.read()
        if not ok or len(kareler) > int((KAPIS + 0.2) * FPS):
            break
        kareler.append(f)
    xs = takip(kareler)
    cw = 810                       # daha geniş kadraj (az zoom): 810x1080 -> 1080x1440, üst/alt bulanık dolgu
    ih = round(1080 * W / cw); ust = (H - ih) // 2

    def kirp(i):
        f = kareler[i]
        x0 = int(np.clip(xs[i] * 1920 - cw / 2, 0, 1920 - cw))
        x1 = int(np.clip(xs[i] * 1920 - 608 / 2, 0, 1920 - 608))
        bg = cv2.resize(f[:, x1:x1 + 608], (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        bg = cv2.resize(cv2.GaussianBlur(bg, (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) * 0.8
        on = cv2.resize(f[:, x0:x0 + cw], (W, ih), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        out = bg.copy(); out[ust:ust + ih] = on
        yum = 28                                   # keskin kenar yerine yumuşak geçiş
        for k in range(yum):
            a = (k + 1) / (yum + 1)
            out[ust + k] = on[k] * a + bg[ust + k] * (1 - a)
            out[ust + ih - 1 - k] = on[ih - 1 - k] * a + bg[ust + ih - 1 - k] * (1 - a)
        return canli(out)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vin = np.clip(1.08 - 0.35 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .66)) ** 2), 0.75, 1)[..., None]
    alt = np.clip((yy - H * 0.62) / (H * 0.3), 0, 1)[..., None] * 0.45          # yazı için alt karartma
    isim = R.text_layer("ZİFİR", R.font(R.F_SANS, 30), 960, H * 0.765)
    baslik = R.text_layer("Yolun Sonunda", R.font(R.F_SERIF, 92, 500), 960, H * 0.805)
    alt_yazi = R.text_layer("Spotify, YouTube Music ve tüm platformlarda", R.font(R.F_SANS, 36), 960, H * 0.865)
    rng = np.random.default_rng(0)
    grains = [rng.normal(0, 4, (H, W, 1)).astype(np.float32) for _ in range(6)]
    sarki = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../yolun-sonunda/yolun-sonunda.wav")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{T0}", "-t", f"{SURE}", "-i", sarki, "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.03,afade=t=out:st={SURE - 1.2}:d=1.2",
        "-c:v", "libx264", "-preset", "medium", "-crf", "27" if kucuk else "19", "-maxrate", "3000k" if kucuk else "8000k",
        "-bufsize", "10000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    onbellek = {}
    for j in range(round(SURE * FPS)):
        u = j / FPS
        s = kaynak_saniye(u) * FPS
        i = min(int(round(s)), len(kareler) - 1); f = 0.0   # yavaşta kare karışımı hayalet yapıyor: en yakın kare
        i2 = min(i + 1, len(kareler) - 1)
        for q in (i, i2):
            if q not in onbellek:
                onbellek[q] = kirp(q)
        for q in [q for q in onbellek if q < i - 1]:
            del onbellek[q]
        fr = onbellek[i] * (1 - f) + onbellek[i2] * f if f > 0.02 else onbellek[i]
        fr = fr[..., ::-1]
        d = u - (A_SON + RAMPA)                         # donmadan sonra geçen süre
        if d > 0:
            fr = fr + 25 * np.exp(-d / 0.25)            # kapış anında hafif parlama
            fr = fr * (1 - alt * float(np.clip((d - YAZI + 0.3) / 0.6, 0, 1)))
        fr = fr * vin
        if u > SURE - 0.5:
            fr = fr * max(0, (SURE - u) / 0.5)
        out = np.clip(fr + grains[j % 6], 0, 255)
        e = d - YAZI                                    # şarkı yazısı yalnızca en sonda
        if e > 0.1:
            R.comp_text(out, baslik, min(1, (e - 0.1) / 0.45), (255, 246, 235), int(14 * max(0, 1 - (e - 0.1) / 0.5)))
        if e > 0:
            R.comp_text(out, isim, min(1, e / 0.45) * 0.9, (240, 232, 222))
        if e > 0.5:
            R.comp_text(out, alt_yazi, min(1, (e - 0.5) / 0.45), (245, 238, 228))
        ff.stdin.write(out.astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main(ARGS[0], ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
