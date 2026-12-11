"""Yolun Sonunda 'tıklatan' reel (kullanıcının vapur-martı videosu). Algoritma için:
- 0. karede merak sorusu (IG yazı kutusu tarzı) + nakarat hemen girer (sessiz giriş yok)
- ödül (simit kapışı) sonda, 'Yolun sonunda' vuruşunda; yavaş çekimde devam eder
- ekranda söz (sessiz izleyen için), sonda 'gönder' çağrısı, kesintisiz döngü (tekrar izlenme)
Filtre/kumlanma yok. Kullanım: tikla.py <kaynak.mov> <çıktı.mp4> [kucuk]
"""
import os, subprocess, sys
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import cv2  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
import reels as R  # noqa: E402
from stok_video import srt_oku  # noqa: E402
from simit_an import takip  # noqa: E402

W, H, FPS = 1080, 1920, 30
T0 = 39.75                 # nakarat başı: 0. saniyede müzik dolu
S0 = 2.38                  # kaynakta başlangıç (martı kameraya yakın)
A_SON, KAPIS, YAVAS, BITIS = 10.6, 11.30, 0.3, 12.55
RAMPA = 2 * (KAPIS - A_SON) / (1 + YAVAS)
U_KAPIS = A_SON - S0 + RAMPA            # = 9.30 -> şarkıda 49.05 'Yolun sonunda'
SURE = U_KAPIS + (BITIS - KAPIS) / YAVAS
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


def kaynak_saniye(u):
    s = u + S0
    if s <= A_SON:
        return s
    x = s - A_SON
    if x <= RAMPA:
        return A_SON + x - (1 - YAVAS) * x * x / (2 * RAMPA)
    return KAPIS + (x - RAMPA) * YAVAS


def kutu(metin, boy, y):
    """Instagram yazı kutusu: beyaz yuvarlak köşeli zemin, siyah kalın yazı. (rgb, alfa) döner."""
    f = ImageFont.truetype(BOLD, boy)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    satirlar = metin.split("\n")
    gen = max(d0.textlength(s, font=f) for s in satirlar)
    lh = boy * 1.25; px, py = boy * 0.55, boy * 0.35
    bw, bh = gen + 2 * px, lh * len(satirlar) + 2 * py
    a = Image.new("L", (W, H), 0); t = Image.new("L", (W, H), 0)
    x0, y0 = (W - bw) / 2, y - bh / 2
    ImageDraw.Draw(a).rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=boy * 0.38, fill=255)
    dt = ImageDraw.Draw(t)
    for k, s in enumerate(satirlar):
        dt.text((W / 2, y0 + py + lh * (k + 0.5)), s, font=f, fill=255, anchor="mm")
    return np.asarray(a, np.float32) / 255, np.asarray(t, np.float32) / 255


def kutu_bas(out, k, alfa, olcek=1.0):
    a, t = k
    if olcek != 1.0:
        ys, xs = np.nonzero(a > 0)
        cx, cy = xs.mean(), ys.mean()
        M = np.array([[olcek, 0, cx * (1 - olcek)], [0, olcek, cy * (1 - olcek)]], np.float32)
        a = cv2.warpAffine(a, M, (W, H)); t = cv2.warpAffine(t, M, (W, H))
    a = a[..., None] * alfa; t = t[..., None] * alfa
    out[:] = out * (1 - a) + 255 * a
    out[:] = out * (1 - t) + 15 * t


def main(src, cikti, kucuk):
    cap = cv2.VideoCapture(src); kareler = []
    while True:
        ok, f = cap.read()
        if not ok or len(kareler) > int((BITIS + 0.2) * FPS):
            break
        kareler.append(f)
    xs = takip(kareler)
    cw = 810; ih = round(1080 * W / cw); ust = (H - ih) // 2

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

    kanca = kutu("Martı simiti kapabilecek mi?", 60, H * 0.2)
    bekle = kutu("bekle…", 56, H * 0.2)
    gonder = kutu("Bu şarkıyı özlediğin\nbirine gönder", 56, H * 0.2)
    kunye = R.text_layer("ZİFİR  —  YOLUN SONUNDA  ·  SPOTIFY'DA", R.font(R.F_SANS, 30), 960, H * 0.815)
    bura = os.path.dirname(os.path.abspath(__file__))
    sozler = [(s - T0, e - T0, R.text_layer(m, R.font(R.F_SERIF, 66, 500), 900, H * 0.75))
              for s, e, m in srt_oku(os.path.join(bura, "../yolun-sonunda/sozler.srt")) if e > T0 and s < T0 + SURE]
    sozler = [(max(-1, s), (SURE + 1 if k == len(sozler) - 1 else e), L) for k, (s, e, L) in enumerate(sozler)]
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{T0}", "-t", f"{SURE}", "-i", os.path.join(bura, "../yolun-sonunda/yolun-sonunda.wav"),
        "-map", "0:v", "-map", "1:a", "-af", f"afade=t=in:d=0.02,afade=t=out:st={SURE - 0.06}:d=0.06",
        "-c:v", "libx264", "-preset", "slow", "-crf", "20" if kucuk else "16", "-maxrate", "9000k" if kucuk else "14000k",
        "-bufsize", "16000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    onbellek = {}
    for j in range(round(SURE * FPS)):
        u = j / FPS
        i = min(int(round(kaynak_saniye(u) * FPS)), len(kareler) - 1)
        if i not in onbellek:
            onbellek = {i: kirp(i)}
        out = onbellek[i].copy()
        if u < 2.6:                                   # 0. karede soru; ilk 0,15 sn hafif 'pop'
            kutu_bas(out, kanca, min(1, (2.6 - u) / 0.2), 1.0 + 0.06 * max(0, 1 - u / 0.15))
        elif 6.9 <= u < 9.2:
            kutu_bas(out, bekle, min(1, (u - 6.9) / 0.12, (9.2 - u) / 0.15))
        elif u >= SURE - 3.0:
            e = u - (SURE - 3.0)
            kutu_bas(out, gonder, min(1, e / 0.15), 1.0 + 0.05 * max(0, 1 - e / 0.15))
        for s, e, L in sozler:
            if s - 0.05 <= u <= e:
                R.comp_text(out, L, max(0, min(1, (u - s + 0.05) / 0.2, (e - u) / 0.2)), (255, 248, 240))
        if u >= SURE - 3.0:
            R.comp_text(out, kunye, min(1, (u - SURE + 3.0) / 0.3) * 0.95, (245, 240, 232))
        ff.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main(ARGS[0], ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], round(SURE, 2), round(U_KAPIS, 2), flush=True)
