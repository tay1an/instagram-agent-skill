"""Kullanıcının verdiği ışık küresi görselinden reel: küre kendi merkezinde döner, şarkının temposuna göre hafifçe
büyüyüp küçülür; siyah zeminde göz kırpan küçük yıldızlar; şarkı sözleri altta, künye ve son yazı.
Filtre/kumlanma yok: görselin kendi renkleri.
Kullanım: kure.py tarif.json çıktı.mp4 [kucuk]
Tarif: {"gorsel","merkez":[x,y],"yaricap","ses","srt","t0","sure","donus" (derece/sn),"nabiz" (sn),"son_yazi"}
"""
import json, math, os, subprocess, sys
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import cv2  # noqa: E402
import reels as R  # noqa: E402
from stok_video import srt_oku  # noqa: E402

W, H, FPS = 1080, 1920, 30


def main(t, cikti, kucuk):
    bura = os.path.dirname(os.path.abspath(__file__))
    im = cv2.cvtColor(cv2.imread(os.path.join(bura, t["gorsel"])), cv2.COLOR_BGR2RGB).astype(np.float32)
    cx, cy = t["merkez"]
    if t.get("tam_kare"):
        # görselin tamamı (yalnız telefonun durum çubuğu kırpılır, köşedeki düğme silinir), kırpmadan döner
        for x, y, rr in t.get("sil", []):
            m0 = np.zeros(im.shape[:2], np.uint8); cv2.circle(m0, (x, y), rr, 255, -1)
            im = cv2.inpaint(im.astype(np.uint8), m0, 9, cv2.INPAINT_TELEA).astype(np.float32)
        y0 = t.get("ust_kirp", 0)
        k = W / im.shape[1]
        hh = int(round((im.shape[0] - y0) * k))
        tam = cv2.resize(im[y0:], (W, hh), interpolation=cv2.INTER_LANCZOS4)
        disk = np.zeros((max(H, hh), W, 3), np.float32); disk[:hh] = tam
        maske = np.zeros(disk.shape[:2], np.float32); maske[:hh] = 1
        piv = (cx * k, (cy - y0) * k)
        D = None
    else:
        r = t["yaricap"]
        D = int(t.get("cap", 1000))                                         # karede kürenin çapı
        disk = im[cy - r:cy + r, cx - r:cx + r]
        disk = cv2.resize(disk, (D, D), interpolation=cv2.INTER_LANCZOS4)
        yy, xx = np.mgrid[0:D, 0:D].astype(np.float32)
        d = np.sqrt((xx - D / 2) ** 2 + (yy - D / 2) ** 2) / (D / 2)
        maske = np.clip((1 - d) / 0.012, 0, 1)                               # yumuşak kenar
    rng = np.random.default_rng(4)
    yild = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.6, 2.2), rng.uniform(0, 6.3), rng.uniform(0.6, 1.8))
            for _ in range(140)]
    t0, sure = t["t0"], t["sure"]
    sozler = srt_oku(os.path.join(bura, t["srt"]))
    lyr = [(s - t0, min(e, t0 + sure + 1) - t0, R.text_layer(x, R.font(R.F_SERIF, 64, 500), 900, H * 0.84))
           for s, e, x in sozler if e > t0 and s < t0 + sure]
    kunye = R.text_layer(t.get("kunye", "ZİFİR  —  YOLUN SONUNDA"), R.font(R.F_SANS, 30), 960, H * 0.93)
    son = R.text_layer(t["son_yazi"], R.font(R.F_SANS, 36), 960, H * 0.10) if t.get("son_yazi") else None
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{t0}", "-t", f"{sure}", "-i", os.path.join(bura, t["ses"]), "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.03,afade=t=out:st={sure - t.get('ses_sonu', 0.6)}:d={t.get('ses_sonu', 0.6)}",
        "-c:v", "libx264", "-preset", "slow", "-crf", "21" if kucuk else "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", cikti],
        stdin=subprocess.PIPE)
    merk = (W / 2, H * t.get("merkez_y", 0.42))
    for j in range(round(sure * FPS)):
        u = j / FPS
        aci = -t.get("donus", 14) * u
        olc = t.get("taban_olcek", 1.0) + t.get("nabiz_genlik", 0.05) * (0.5 - 0.5 * math.cos(2 * math.pi * u / t.get("nabiz", 2.4)))  # nefes
        out = np.zeros((H, W, 3), np.float32)
        for x, y, s, f, h in yild:                                          # göz kırpan yıldızlar
            a = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(u * h * 2 + f))
            cv2.circle(out, (int(x), int(y)), int(round(s)), (255 * a, 245 * a, 235 * a), -1, cv2.LINE_AA)
        if D is None:                                                       # tam kare: kendi merkezinde döner
            A = cv2.getRotationMatrix2D(piv, aci, olc)
        else:
            A = cv2.getRotationMatrix2D((D / 2, D / 2), aci, olc)
            A[0, 2] += merk[0] - D / 2; A[1, 2] += merk[1] - D / 2
        if D is None:                                                       # kenarlar boş kalmasın: yansıyarak devam
            k = cv2.warpAffine(disk, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
        else:
            k = cv2.warpAffine(disk, A, (W, H), flags=cv2.INTER_CUBIC)
        m = (np.ones((H, W, 1), np.float32) if D is None
             else cv2.warpAffine(maske, A, (W, H), flags=cv2.INTER_LINEAR)[..., None])
        if D is not None:
            out = out + cv2.GaussianBlur(k * m, (0, 0), 28) * 0.55          # kürenin etrafa yaydığı ışık
        out = out * (1 - m) + k * m
        if u < 0.5:
            out *= u / 0.5
        for b, e, L in lyr:
            if b <= u < e:
                R.comp_text(out, L, max(0, min(1, (u - b) / 0.3, (e - u) / 0.3)), (250, 246, 240))
        if u > sure - 3.2:
            R.comp_text(out, kunye, min(1, (u - sure + 3.2) / 0.4) * 0.9, (240, 235, 228))
            if son is not None:
                R.comp_text(out, son, min(1, (u - sure + 3.2) / 0.4) * 0.95, (245, 240, 232))
        ff.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main(json.load(open(ARGS[0], encoding="utf-8")), ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
