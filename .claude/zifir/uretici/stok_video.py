"""Telifsiz gerçek görüntülerden (Mixkit vb.) şarkılı dikey reel: her söz satırında plan değişir, 10-sabah'taki
gibi büyük serif söz ilk karede görünür, altında küçük künye.

Kullanım: stok_video.py <tarif.json> <çıktı.mp4> [kucuk]
tarif.json: {"t0": 43.3, "sure": 15.7, "planlar": [{"dosya": "...mp4", "bas": 2.0, "mx": 0.5, "ton": "dogal",
             "sure": 4.25}, ...]}   (planların süreleri toplamı = sure)
İsteğe bağlı: "ses"/"srt" (uretici/ klasörüne göre yol; varsayılan Uzak), "kunye" (varsayılan "ZİFİR  —  UZAK"),
plan içinde "ters": true (klibi tersten oynatır, ör. yaklaşan tren uzaklaşır).
"""
import re
import json
import os
import subprocess
import sys

ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import cv2  # noqa: E402
import reels as R  # noqa: E402

W, H, FPS = 1080, 1920, 30
TONLAR = {
    "dogal": None,
    "gece": ((4, 8, 22), (190, 205, 255), 0.75),
    "sicak": ((20, 10, 6), (255, 214, 170), 0.8),
    "soguk": ((6, 10, 20), (200, 216, 236), 0.8),
}


def ton(o, ad):
    """foto_video.py ile aynı mantık: karartma + renk eşleme + vinyet."""
    if TONLAR[ad] is None:
        a = o * 0.86
    else:
        g, i, k = TONLAR[ad]
        L = (o @ np.array([0.299, 0.587, 0.114], np.float32))[..., None] / 255
        L = np.clip((L - 0.5) * 1.15 + 0.5, 0, 1)
        a = (np.array(g, np.float32) * (1 - L) + np.array(i, np.float32) * L) * k + o * (1 - k)
        a *= 0.9
    return a * VIN


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIN = (np.clip(1.2 - 0.8 * (((xx - W / 2) / (W * .72)) ** 2 + ((yy - H / 2) / (H * .64)) ** 2), 0.3, 1)
       * np.clip(0.55 + (yy / H) / 0.55 * 0.45, 0.55, 1))[..., None]


def plan_kareleri(p):
    """Planı 9:16 kırpılmış, 30 fps kareler olarak verir; klip kısa kalırsa yavaşlatır."""
    sure = p["sure"]
    uz = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p["dosya"]],
                              capture_output=True, text=True).stdout)
    kalan = max(0.5, uz - p["bas"] - 0.1)
    yavas = max(1.0, sure / kalan) * p.get("yavas", 1.0)
    ters = f"trim=duration={sure / yavas + 0.2:.3f},reverse," if p.get("ters") else ""
    vf = (f"{ters}setpts={yavas:.4f}*PTS,fps={FPS},crop='min(iw,ih*9/16)':'min(ih,iw*16/9)':'(iw-ow)*{p.get('mx', 0.5)}':'(ih-oh)/2',"
          f"scale={W}:{H}:flags=lanczos")
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(p["bas"]), "-i", p["dosya"], "-vf", vf, "-an",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = round(sure * FPS); son = None
    for _ in range(n):
        b = pr.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            son = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32)
        yield son
    pr.kill()


def srt_oku(yol):
    """reels.load_lyrics ile aynı kural: satır bir sonrakine kadar sürer, en çok 4.5 sn."""
    out = []
    for blok in open(yol, encoding="utf-8").read().strip().split("\n\n"):
        sat = blok.strip().split("\n")
        if len(sat) < 3 or sat[2].startswith("["):
            continue
        ts = [int(h) * 3600 + int(m) * 60 + int(x) + int(ms) / 1000
              for h, m, x, ms in re.findall(r"(\d+):(\d+):(\d+),(\d+)", sat[1])]
        out.append((ts[0], ts[1], sat[2]))
    return [(s, min((out[i + 1][0] if i + 1 < len(out) else e) - 0.25, s + 4.5), t) for i, (s, e, t) in enumerate(out)]


def uret(tarif, cikti, kucuk):
    t0, sure = tarif["t0"], tarif["sure"]
    t1 = t0 + sure
    bura = os.path.dirname(os.path.abspath(__file__))
    sarki = os.path.join(bura, tarif["ses"]) if tarif.get("ses") else R.SONG
    sozler = srt_oku(os.path.join(bura, tarif["srt"])) if tarif.get("srt") else R.LYRICS
    tag = R.text_layer(tarif.get("kunye", "ZİFİR  —  UZAK"), R.font(R.F_SANS, 30), 960, H * 0.715)
    lyr = [(s - t0, e - t0, R.text_layer(txt, R.font(R.F_SERIF, 64, 500), 900, H * 0.6))
           for s, e, txt in sozler if e > t0 and s < t1]
    son = None                                            # videonun sonunda künyenin altında küçük not
    if tarif.get("son_yazi"):
        son = (R.text_layer(tarif["son_yazi"], R.font(R.F_SANS, 34), 960, H * 0.755), tarif.get("son_sure", 2.2))
    vurgu = None                                          # sonda büyük, dikkat çekici platform kartı
    if tarif.get("son_vurgu"):
        vurgu = (R.text_layer(tarif["son_vurgu"], R.font(R.F_SERIF, 64, 600), 1000, H * 0.30), tarif.get("vurgu_sure", 3.5))
    kapanis = None                                        # son saniyelerde üstte kullanıcının istediği soru
    if tarif.get("kapanis"):
        kapanis = (R.text_layer(tarif["kapanis"], R.font(R.F_ITAL, 54, 400), 900, H * 0.16), tarif.get("kapanis_sure", 3.0))
    kanca = None
    if tarif.get("kanca"):
        kanca = (R.text_layer(tarif["kanca"], R.font(R.F_ITAL, 54, 400), 900, H * 0.16), tarif.get("kanca_sure", 2.4))
    lyr = [x for x in lyr if x[1] > 0.6]
    lyr = [(-1.0 if k == 0 and s < 1.2 else s, e, L) for k, (s, e, L) in enumerate(lyr)]
    if lyr and sure - lyr[-1][1] < 4:
        lyr[-1] = (lyr[-1][0], sure + 1, lyr[-1][2])
    rng = np.random.default_rng(0)
    grains = [rng.normal(0, 5, (H, W, 1)).astype(np.float32) for _ in range(6)]
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{t0}", "-t", f"{sure}", "-i", sarki, "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.03,afade=t=out:st={sure - tarif.get('ses_sonu', 0.9)}:d={tarif.get('ses_sonu', 0.9)}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "27" if kucuk else "21", "-maxrate", "3000k" if kucuk else "6000k",
        "-bufsize", "8000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    j = 0; onceki = None
    for p in tarif["planlar"]:
        for k, fr in enumerate(plan_kareleri(p)):
            t = j / FPS
            if not tarif.get("filtresiz"):                  # filtresiz: renk/karartma/vinyet/kumlanma yok
                fr = ton(fr, p.get("ton", "dogal")) * p.get("parlak", 1.0)
            itme = p.get("itme", 0.0)                         # plan boyunca yavaş yakınlaşma (ilk karede hareket)
            if itme:
                z = 1 + itme * k / max(1, round(p["sure"] * FPS))
                cw, ch = W / z, H / z
                M = np.array([[z, 0, -(W - cw) / 2 * z], [0, z, -(H - ch) / 2 * z]], np.float32)
                fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR)
            if onceki is not None and k < 6:                  # planlar arası kısa geçiş
                a = (k + 1) / 7
                fr = fr * a + onceki * (1 - a)
            if not tarif.get("dongu") and t > sure - 0.9:
                fr = fr * max(0, (sure - t) / 0.9)
            out = np.clip(fr if tarif.get("filtresiz") else fr + grains[j % 6], 0, 255)
            R.comp_text(out, tag, 0.8, (235, 225, 215))
            if kanca is not None and t < kanca[1]:            # açılıştaki kısa merak cümlesi
                a = min(1, (kanca[1] - t) / 0.4)
                R.comp_text(out, kanca[0], a, (235, 228, 218))
            if kapanis is not None and t > sure - kapanis[1]:
                R.comp_text(out, kapanis[0], min(1, (t - sure + kapanis[1]) / 0.4), (240, 232, 222))
            if son is not None and t > sure - son[1]:
                R.comp_text(out, son[0], min(1, (t - sure + son[1]) / 0.35) * 0.9, (235, 225, 215))
            if vurgu is not None and t > sure - vurgu[1]:
                va = min(1, (t - sure + vurgu[1]) / 0.45)
                yy = np.arange(H, dtype=np.float32)           # yazının arkasında yumuşak koyu gölge (okunurluk)
                prof = np.exp(-((yy - H * 0.30) / (H * 0.11)) ** 2)
                out *= (1 - 0.55 * va * prof)[:, None, None]
                R.comp_text(out, vurgu[0], va, (255, 244, 225), int(30 * (1 - va)))
            for s, e, L in lyr:
                if s - 0.05 <= t <= e:
                    a = min(1, (t - s + 0.05) / 0.25, (e - t) / 0.2)
                    R.comp_text(out, L, max(0, a), (255, 246, 235), int(12 * (1 - min(1, (t - s + 0.05) / 0.4))))
            ff.stdin.write(out.astype(np.uint8).tobytes())
            j += 1
        onceki = fr
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    uret(json.load(open(ARGS[0], encoding="utf-8")), ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
