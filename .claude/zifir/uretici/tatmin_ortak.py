"""'Tamamlanma' reel'leri için ortak parçalar: ölçek, ses enerjisi, vuruş ızgarası, el yazısı söz katmanı, kodlama."""
import math, os, re, subprocess, sys
import numpy as np, cv2
from yazi_yol import yollar, maske

BURA = os.path.dirname(os.path.abspath(__file__))
SES = os.environ.get("ZIFIR_SES", os.path.join(BURA, "uzak.m4a"))          # başka şarkı için ortam değişkeni
FPS = 30
BEAT, CAPA = 0.957, 100.488


def olcek():
    return float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] != "x" else 1.0


def sm(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def smm(x):
    x = min(1.0, max(0.0, x)); return x * x * x * (x * (6 * x - 15) + 10)


def geri_cik(x, s=1.70158):
    """Hafif taşmalı yerine oturma (ease-out-back)."""
    x = min(1.0, max(0.0, x)) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2


def vuruslar(t0, t1):
    n0 = math.ceil((t0 - CAPA) / BEAT); n1 = math.floor((t1 - CAPA) / BEAT)
    return [CAPA + n * BEAT for n in range(n0, n1 + 1)]


def enerji(t0, sure):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(sure), "-i", SES, "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    pcm = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    nf = int(sure * FPS)
    r = np.array([np.sqrt(np.mean(pcm[int(i / FPS * 16000):int((i + 1) / FPS * 16000)] ** 2) + 1e-9) for i in range(nf)])
    return cv2.GaussianBlur((r / r.max()).reshape(-1, 1), (1, 7), 0).ravel()


def srt():
    out = []
    for bl in open(os.environ.get("ZIFIR_SRT", os.path.join(BURA, "subs.srt")), encoding="utf-8").read().strip().split("\n\n"):
        s = bl.strip().split("\n")
        if len(s) < 3 or s[2].startswith("["):
            continue
        z = re.findall(r"(\d+):(\d+):(\d+),(\d+)", s[1])
        t = [int(h) * 3600 + int(m) * 60 + int(x) + int(ms) / 1000 for h, m, x, ms in z]
        out.append((t[0], t[1], " ".join(s[2:]).strip()))
    return out


class Sozler:
    """Pencere içindeki söz satırlarını kalem gibi el yazısıyla yazar; satır bitince solar."""

    def __init__(self, T0, sure, y=1640, gen=880, renk=(244, 226, 190), kal=3.2, boy_max=74):
        self.satir = []
        self.renk = np.array(renk, np.float32)
        for a, b, m in srt():
            if b < T0 + 0.3 or a > T0 + sure - 0.5:
                continue
            a -= T0; b = min(b - T0, a + 6.0)
            g = maske(m, 100, 500).shape[1]
            boy = int(min(boy_max, 100 * gen / g))
            p, w, h = yollar(m, boy, 500)
            p = [q + np.array([540 - w / 2, y - h / 2], np.float32) for q in p]
            uz = [float(np.sum(np.linalg.norm(np.diff(q, axis=0), axis=1))) + 1 for q in p]
            yaz = max(0.8, (b - a) * 0.62)
            hiz = sum(uz) / yaz
            zam = []; t = a + 0.05
            for q, u in zip(p, uz):
                zam.append(t + np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))] / hiz); t += u / hiz
            self.satir.append([a, b, p, zam])
        for i in range(len(self.satir) - 1):          # sonraki satır başlamadan önce sönsün
            self.satir[i][1] = min(self.satir[i][1], self.satir[i + 1][0] - 0.45)
        self.kal = kal

    def ciz(self, fr, t, S):
        H, W = fr.shape[:2]
        m = np.zeros((H, W), np.float32)
        var = False
        for a, b, p, zam in self.satir:
            if t < a or t > b + 0.4:
                continue
            sol = 1.0 - sm((t - b) / 0.4)
            for q, z in zip(p, zam):
                n = int(np.searchsorted(z, t))
                if n >= 2:
                    cv2.polylines(m, [np.round(q[:n] * S * 4).astype(np.int32)], False, sol, max(1, int(self.kal * S)), cv2.LINE_AA, 2)
                    var = True
        if not var:
            return fr
        hale = cv2.GaussianBlur(m, (0, 0), 6 * S + 0.5)
        fr = fr * (1 - m[..., None] * 0.9) + m[..., None] * self.renk
        return fr + hale[..., None] * self.renk * 0.35


def kodla(cikti, W, H, T0, sure, kare_fn, kucuk=False):
    crf = "26" if kucuk else "19"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-ss", str(T0), "-t", str(sure), "-i", SES, "-af", f"afade=t=in:d=0.3,afade=t=out:st={sure - 1.2}:d=1.2",
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", crf, "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    for f in range(int(sure * FPS)):
        ff.stdin.write(kare_fn(f).tobytes())
    ff.stdin.close(); ff.wait(); print("done")


def ana(T0, sure, kare_fn, W, H):
    if sys.argv[1] == "x":
        ims = [cv2.resize(kare_fn(int(float(v) * FPS)), (270, 480)) for v in sys.argv[2].split(",")]
        cv2.imwrite(sys.argv[3], cv2.cvtColor(np.concatenate(ims, 1), cv2.COLOR_RGB2BGR)); return
    kodla(sys.argv[1], W, H, T0, sure, kare_fn, kucuk=olcek() < 1)
