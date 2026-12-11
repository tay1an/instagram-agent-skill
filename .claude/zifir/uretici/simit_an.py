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
DONMA = 3.6      # donuk kare + yazı süresi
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
    cw = 608

    def kirp(i):
        x0 = int(np.clip(xs[i] * 1920 - cw / 2, 0, 1920 - cw))
        return cv2.resize(kareler[i][:, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vin = np.clip(1.15 - 0.7 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .66)) ** 2), 0.4, 1)[..., None]
    alt = np.clip((yy - H * 0.62) / (H * 0.3), 0, 1)[..., None] * 0.55          # yazı için alt karartma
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
        fr = fr[..., ::-1] * 0.95
        d = u - (A_SON + RAMPA)                         # donmadan sonra geçen süre
        if d > 0:
            z = 1 + 0.07 * (1 - np.exp(-d / 1.6))        # ağır yakınlaşma (gagaya doğru)
            cx, cy = W * 0.30, H * 0.50
            M = np.array([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]], np.float32)
            fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            fr = fr + 40 * np.exp(-d / 0.25)            # kapış anında hafif parlama
            fr = fr * (1 - alt * min(1, d / 0.6))
        fr = fr * vin
        if u > SURE - 0.5:
            fr = fr * max(0, (SURE - u) / 0.5)
        out = np.clip(fr + grains[j % 6], 0, 255)
        if d > 0.35:
            R.comp_text(out, baslik, min(1, (d - 0.35) / 0.5), (255, 246, 235), int(14 * max(0, 1 - (d - 0.35) / 0.6)))
        if d > 0.15:
            R.comp_text(out, isim, min(1, (d - 0.15) / 0.5) * 0.85, (235, 225, 215))
        if d > 0.9:
            R.comp_text(out, alt_yazi, min(1, (d - 0.9) / 0.5) * 0.92, (240, 232, 222))
        ff.stdin.write(out.astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main(ARGS[0], ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
