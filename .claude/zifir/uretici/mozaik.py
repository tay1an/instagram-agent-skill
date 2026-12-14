"""Vitray/mozaik masal reeli: gerçek görüntüler sıcak toprak paletine indirgenir, sabit Voronoi hücreleri ve kalın
konturla vitray gibi görünür; altta kalın, iki renkli (sarı/beyaz) anlatı altyazısı; arkada şarkı.
Tarif: {"ses","t0","planlar":[{"dosya","bas","sure","mx"}],"yazilar":[[bas, bit, "sarı satır", "beyaz satır"]],"kunye"}
Kullanım: mozaik.py tarif.json çıktı.mp4 [kucuk]
"""
import json, os, subprocess, sys
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import cv2  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
import reels as R  # noqa: E402
from montaj import kareler  # noqa: E402

W, H, FPS = 1080, 1920, 30
SIYAH = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
PAL = np.array([[48, 30, 20], [86, 54, 32], [132, 88, 52], [178, 128, 74], [214, 170, 110], [236, 208, 160],
                [246, 232, 200]], np.float32)          # RGB: koyu kahve -> krem


def hucreler(n=8500, tohum=3):
    rng = np.random.default_rng(tohum)
    pts = (rng.random((n, 2)) * [W, H]).astype(int)
    m = np.ones((H, W), np.uint8) * 255
    m[pts[:, 1], pts[:, 0]] = 0
    _, lbl = cv2.distanceTransformWithLabels(m, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    s = np.zeros((H, W), bool)
    s[:-1] |= lbl[:-1] != lbl[1:]; s[:, :-1] |= lbl[:, :-1] != lbl[:, 1:]
    s = cv2.dilate(s.astype(np.uint8), np.ones((2, 2), np.uint8)) > 0
    sap = rng.normal(0, 0.075, lbl.max() + 1).astype(np.float32)
    return lbl, s, sap


def mozaik(fr, lbl, sinir, sap, duz=1):
    k = cv2.resize(fr.astype(np.uint8), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    k = cv2.medianBlur(k, 3 + 2 * duz)
    for _ in range(2 + duz):
        k = cv2.bilateralFilter(k, 9, 60, 7)
    g = cv2.cvtColor(k, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    g = np.clip((g - g.mean()) * 1.25 + 0.55, 0, 1)
    kenar = cv2.Canny(k, 50 + 25 * duz, 140 + 40 * duz)
    n, cc, st, _ = cv2.connectedComponentsWithStats(kenar, 8)
    kenar[np.isin(cc, np.nonzero(st[:, cv2.CC_STAT_AREA] < 25)[0])] = 0     # kırıntı çizgileri at
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    kenar = cv2.dilate(cv2.resize(kenar, (W, H), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8)) > 0
    q = np.clip(g + sap[lbl] * 0.5, 0, 0.999) * len(PAL)
    o = PAL[q.astype(int)] * (1 + sap[lbl][..., None] * 0.6)
    o[sinir] *= 0.6
    o[kenar] = (30, 20, 14)
    return o


def kareler_sigdir(p):
    """Görüntüyü kırpmadan küçültüp (ör. yuvarlak ayna bütün görünsün) ortalar; üst/alt koyu dolgu."""
    n = round(p["sure"] * FPS); yuk = int(H * p["olcek"]) // 2 * 2
    vf = (f"fps={FPS},scale=-2:{yuk}:flags=lanczos,crop='min(iw,{W})':ih:'(iw-ow)*{p.get('mx', 0.5)}':0,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x2a1a10")
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(p["bas"]), "-i", p["dosya"], "-vf", vf, "-an",
                           "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    son = None; k = 0
    while k < n:
        b = pr.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        son = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32); k += 1
        yield son
    pr.wait()
    for _ in range(n - k):
        yield son


AY_C, AY_R = (W / 2, H * 0.40), (330, 470)          # çizilmiş aynanın merkezi ve yarıçapları


def ayna_sahnesi():
    """Tuğla duvar + oval ayna çerçevesi (çizim) ve aynanın camı. (duvar_rgb, cam_rgb, ic_maske, cerceve_maske)"""
    img = Image.new("RGB", (W, H), (150, 100, 60)); d = ImageDraw.Draw(img)
    bh, bw = 92, 210
    for r in range(H // bh + 1):
        off = (r % 2) * bw // 2
        for c in range(-1, W // bw + 2):
            x0, y0 = c * bw - off, r * bh
            ton = 135 + (r * 7 + c * 13) % 40
            d.rectangle([x0 + 6, y0 + 6, x0 + bw - 6, y0 + bh - 6], fill=(ton + 40, ton - 5, ton - 50))
    d.rectangle([0, int(H * 0.76), W, H], fill=(120, 80, 48))               # zemin
    duvar = np.asarray(img, np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    e = ((xx - AY_C[0]) / AY_R[0]) ** 2 + ((yy - AY_C[1]) / AY_R[1]) ** 2
    ic = e < 1.0
    cer = (e >= 1.0) & (((xx - AY_C[0]) / (AY_R[0] + 34)) ** 2 + ((yy - AY_C[1]) / (AY_R[1] + 34)) ** 2 < 1.0)
    cam = np.zeros((H, W, 3), np.float32) + np.array([238, 222, 190], np.float32)
    serit = (np.sin((xx + yy * 0.6) / 38) > 0.82)                           # camda çapraz parlama
    cam[serit] = (252, 244, 226)
    cam *= (1 - 0.25 * np.clip((e - 0.6) / 0.4, 0, 1))[..., None]
    return duvar, cam, ic, cer


def ayna_kare(fr, sahne, kaybolan):
    duvar, cam, ic, cer = sahne
    o = duvar.copy()
    x0, y0 = int(AY_C[0] - AY_R[0]), int(AY_C[1] - AY_R[1])
    yan = cv2.resize(fr, (2 * AY_R[0], 2 * AY_R[1]), interpolation=cv2.INTER_AREA)
    tam = np.zeros_like(o); tam[y0:y0 + 2 * AY_R[1], x0:x0 + 2 * AY_R[0]] = yan
    o[ic] = tam[ic] * 0.85 + cam[ic] * 0.15
    if kaybolan is not None:
        k = ic & kaybolan
        o[k] = cam[k]
    o[cer] = (70, 42, 24)
    return o


def altyazi(sari, beyaz, boy=84):
    img = Image.new("L", (W, H), 0); sh = Image.new("L", (W, H), 0); yl = Image.new("L", (W, H), 0)
    f = ImageFont.truetype(SIYAH, boy)
    satir = [(s, True) for s in sari.split("\n") if s] + [(s, False) for s in beyaz.split("\n") if s]
    y = H * 0.78 - 50 * (len(satir) - 1)
    for s, sar in satir:
        for hedef, kalin in ((sh, 9), (img, 0)):
            ImageDraw.Draw(hedef).text((W / 2, y), s, font=f, fill=255, anchor="mm", stroke_width=kalin, stroke_fill=255)
        if sar:
            ImageDraw.Draw(yl).text((W / 2, y), s, font=f, fill=255, anchor="mm")
        y += boy * 1.2
    return (np.asarray(img, np.float32) / 255, np.asarray(sh, np.float32) / 255, np.asarray(yl, np.float32) / 255)


def yaz(out, L, a, olcek):
    t, sh, yl = L
    if olcek != 1.0:
        M = cv2.getRotationMatrix2D((W / 2, H * 0.78), 0, olcek)
        t, sh, yl = (cv2.warpAffine(x, M, (W, H)) for x in (t, sh, yl))
    out *= 1 - (sh * a)[..., None]
    out += (sh * a)[..., None] * np.array([22, 16, 12], np.float32)
    renk = np.array([255, 255, 255], np.float32) * (1 - yl[..., None]) + np.array([250, 205, 60], np.float32) * yl[..., None]
    out[:] = out * (1 - (t * a)[..., None]) + renk * (t * a)[..., None]


def main(tarif, cikti, kucuk):
    bura = os.path.dirname(os.path.abspath(__file__))
    t0 = tarif["t0"]; sure = sum(p["sure"] for p in tarif["planlar"])
    lbl, sinir, sap = hucreler()
    yazilar = [(b, e, altyazi(s, w, tarif.get("yazi_boy", 84))) for b, e, s, w in tarif["yazilar"]]
    kunye = R.text_layer(tarif.get("kunye", "ZİFİR  —  YOLUN SONUNDA"), R.font(R.F_SANS, 30), 960, H * 0.93)
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{t0}", "-t", f"{sure}", "-i", os.path.join(bura, tarif["ses"]), "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.02,afade=t=out:st={sure - tarif.get('ses_sonu', 0.35)}:d={tarif.get('ses_sonu', 0.35)}",
        "-c:v", "libx264", "-preset", "slow", "-crf", "21" if kucuk else "17", "-maxrate", "9000k" if kucuk else "14000k",
        "-bufsize", "16000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    sahne = ayna_sahnesi() if any(p.get("ayna") for p in tarif["planlar"]) else None
    sira = np.random.default_rng(7).permutation(lbl.max() + 1)          # hücrelerin kaybolma sırası
    j = 0
    for p in tarif["planlar"]:
        pj = 0; taban = None
        for fr in (kareler_sigdir(p) if p.get("olcek") else kareler(p)):
            u = j / FPS
            if p.get("ayna"):
                kb = None; oran = 0.0
                if p.get("kayip"):                                        # plan boyunca yavaş eksilme
                    f0, f1 = p["kayip"]
                    oran = f0 + (f1 - f0) * pj / max(1, round(p["sure"] * FPS))
                if p.get("kaybol"):                                       # yansıma hücre hücre silinir
                    a0, a1 = p["kaybol"]
                    oran = max(oran, float(np.clip((pj / FPS - a0) / (a1 - a0), 0, 1)))
                if oran > 0:
                    kb = sira[lbl] < oran * len(sira)
                fr = ayna_kare(fr, sahne, kb)
            adim = max(1, round(FPS / tarif.get("animasyon_fps", FPS)))   # animasyon filmi gibi kare tutma
            if pj % adim == 0 or taban is None:
                taban = mozaik(fr, lbl, sinir, sap, p.get("duz", 1))
            out = taban.copy()
            if tarif.get("sakin") and pj < 12:                            # planlar karanlıktan yavaşça açılır
                out *= 0.25 + 0.75 * (pj + 1) / 12
            for b, e, L in yazilar:
                if b <= u < e:
                    if tarif.get("sakin"):
                        yaz(out, L, max(0, min(1, (u - b) / 0.45, (e - u) / 0.35)), 1.0)
                    else:
                        a = min(1, (u - b) / 0.12, (e - u) / 0.12)
                        yaz(out, L, a, 1.0 + 0.08 * max(0, 1 - (u - b) / 0.15))
            if u > sure - 3:
                R.comp_text(out, kunye, min(1, (u - sure + 3) / 0.4) * 0.9, (250, 240, 225))
            ff.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
            j += 1; pj += 1
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main(json.load(open(ARGS[0], encoding="utf-8")), ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
