"""Kullanıcının vapur videosu: martı simiti elden kapar. Gerçek hızda akar, kapışa doğru yavaş çekime iner ve
yavaş çekimde devam eder (donma yok); şarkı yazısı yalnızca en sonda. Filtre/kumlanma yok, renkler kaynaktaki gibi.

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
A_SON = 10.6     # gerçek hızın bittiği kaynak saniyesi
KAPIS = 11.30    # gagası simitte (kaynak saniyesi)
YAVAS = 0.3      # kapıştan sonraki yavaş çekim hızı
BITIS = 12.40    # kaynakta son kare: martı denizin üstünde, adanın önünden süzülürken
RAMPA = 2 * (KAPIS - A_SON) / (1 + YAVAS)          # hız 1 -> YAVAS doğrusal iner, kapışta YAVAS'a ulaşır
SURE = A_SON + RAMPA + (BITIS - KAPIS) / YAVAS
VURUS = 39.86    # nakaratın girdiği an = kapış anı
T0 = VURUS - (A_SON + RAMPA)
YAZI_SURE = 2.4  # şarkı yazısı son kaç saniyede


def kaynak_saniye(u):
    if u <= A_SON:
        return u
    if u <= A_SON + RAMPA:
        x = u - A_SON
        return A_SON + x - (1 - YAVAS) * x * x / (2 * RAMPA)
    return KAPIS + (u - A_SON - RAMPA) * YAVAS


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
    # kapışa yaklaşırken el + gaga + martı kadrajda (0.25); kapıştan sonra kaçan martıyı elle verilmiş noktalarla izle
    a = np.clip((t - 10.0) / 0.6, 0, 1); a = a * a * (3 - 2 * a)
    kt = [11.25, 11.35, 11.45, 11.55, 11.65, 11.75, 11.85, 12.1, 12.4]
    kx = [0.25, 0.31, 0.42, 0.55, 0.65, 0.74, 0.79, 0.76, 0.70]
    el = np.interp(t, kt, kx, left=0.25)
    el = np.convolve(np.pad(el, 4, mode="edge"), np.ones(9) / 9, "valid")
    return xs * (1 - a) + el * a


def main(src, cikti, kucuk):
    cap = cv2.VideoCapture(src); kareler = []
    while True:
        ok, f = cap.read()
        if not ok or len(kareler) > int((BITIS + 0.2) * FPS):
            break
        kareler.append(f)
    xs = takip(kareler)
    cw = 810                       # geniş kadraj (az zoom): 810x1080 -> 1080x1440, üst/alt aynı karenin bulanığı
    ih = round(1080 * W / cw); ust = (H - ih) // 2

    def kirp(i):
        f = kareler[i]
        x0 = int(np.clip(xs[i] * 1920 - cw / 2, 0, 1920 - cw))
        x1 = int(np.clip(xs[i] * 1920 - 608 / 2, 0, 1920 - 608))
        bg = cv2.resize(f[:, x1:x1 + 608], (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        bg = cv2.resize(cv2.GaussianBlur(bg, (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        on = cv2.resize(f[:, x0:x0 + cw], (W, ih), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        out = bg.copy(); out[ust:ust + ih] = on
        for k in range(28):
            a = (k + 1) / 29
            out[ust + k] = on[k] * a + bg[ust + k] * (1 - a)
            out[ust + ih - 1 - k] = on[ih - 1 - k] * a + bg[ust + ih - 1 - k] * (1 - a)
        return out[..., ::-1]

    isim = R.text_layer("ZİFİR", R.font(R.F_SANS, 30), 960, H * 0.765)
    baslik = R.text_layer("Yolun Sonunda", R.font(R.F_SERIF, 92, 500), 960, H * 0.805)
    alt_yazi = R.text_layer("Spotify, YouTube Music ve tüm platformlarda", R.font(R.F_SANS, 36), 960, H * 0.865)
    sarki = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../yolun-sonunda/yolun-sonunda.wav")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{T0}", "-t", f"{SURE}", "-i", sarki, "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.03,afade=t=out:st={SURE - 1.0}:d=1.0",
        "-c:v", "libx264", "-preset", "slow", "-crf", "20" if kucuk else "16", "-maxrate", "9000k" if kucuk else "14000k",
        "-bufsize", "16000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    onbellek = {}
    for j in range(round(SURE * FPS)):
        u = j / FPS
        i = min(int(round(kaynak_saniye(u) * FPS)), len(kareler) - 1)   # en yakın kare: karışım/hayalet yok
        if i not in onbellek:
            onbellek = {i: kirp(i)}
        out = onbellek[i].copy()
        if u > SURE - 0.4:
            out *= max(0, (SURE - u) / 0.4)
        e = u - (SURE - YAZI_SURE)
        if e > 0.1:
            R.comp_text(out, baslik, min(1, (e - 0.1) / 0.45), (255, 248, 240), int(14 * max(0, 1 - (e - 0.1) / 0.5)))
        if e > 0:
            R.comp_text(out, isim, min(1, e / 0.45) * 0.95, (245, 240, 232))
        if e > 0.5:
            R.comp_text(out, alt_yazi, min(1, (e - 0.5) / 0.45), (250, 245, 238))
        ff.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main(ARGS[0], ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
