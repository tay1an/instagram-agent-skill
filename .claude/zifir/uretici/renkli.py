"""Cam mozaik versiyonu için renkli palet: cizim.py çizimlerinin renklerini canlı cam renklerine çevirir."""
import numpy as np
from PIL import Image, ImageDraw
import sys
C = M = None
W, H = 1080, 1920

def yuz_govde():
    S, CW, CH = C.S, C.CW, C.CH
    yy = np.linspace(0, 1, CH * S)[:, None, None]
    xx = np.linspace(-1, 1, CW * S)[None, :, None]
    ust, alt = np.array([52, 88, 170], np.float32), np.array([30, 50, 120], np.float32)
    bg = ust * (1 - yy) + alt * yy
    dalga = np.sin(yy[..., 0] * 26 + np.sin(xx[..., 0] * 3) * 2.2)[..., None]
    bg = bg + (dalga > 0.55) * np.array([40, 90, 60], np.float32)
    parl = np.exp(-(((xx) / 0.8) ** 2 + ((yy - 0.36) / 0.32) ** 2))
    bg = np.clip(bg + parl * np.array([50, 70, 60], np.float32), 0, 255)
    img = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    sk, el = C.sk, C.elips
    d.polygon(sk(el(330, 1060, 400, 330)), fill=C.GOMLEK, outline=C.KONTUR, width=7 * S)
    d.polygon(sk([(268, 560), (392, 560), (400, 800), (260, 800)]), fill=C.TEN_G, outline=C.KONTUR, width=6 * S)
    d.polygon(sk([(240, 772), (330, 872), (300, 900), (210, 800)]), fill=(226, 184, 70), outline=C.KONTUR, width=6 * S)
    d.polygon(sk([(420, 772), (330, 872), (360, 900), (450, 800)]), fill=(226, 184, 70), outline=C.KONTUR, width=6 * S)
    return bg, np.asarray(img, np.float32)


def ayna_sahnesi():
    img = Image.new("RGB", (W, H), (218, 200, 172)); d = ImageDraw.Draw(img)
    bh, bw = 92, 210
    rng = np.random.default_rng(2)
    for r in range(H // bh + 1):
        off = (r % 2) * bw // 2
        for c in range(-1, W // bw + 2):
            x0, y0 = c * bw - off, r * bh
            t = rng.integers(-18, 18)
            d.rectangle([x0 + 7, y0 + 7, x0 + bw - 7, y0 + bh - 7], fill=(172 + t, 78 + t // 2, 58 + t // 3))
    d.rectangle([0, int(H * 0.76), W, H], fill=(128, 122, 116))
    for i in range(8):
        y = int(H * 0.76) + 30 + i * 60
        d.line([(0, y), (W, y + 20)], fill=(150, 144, 136), width=10)
    duvar = np.asarray(img, np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    e = ((xx - M.AY_C[0]) / M.AY_R[0]) ** 2 + ((yy - M.AY_C[1]) / M.AY_R[1]) ** 2
    ic = e < 1.0
    cer = (e >= 1.0) & (((xx - M.AY_C[0]) / (M.AY_R[0] + 34)) ** 2 + ((yy - M.AY_C[1]) / (M.AY_R[1] + 34)) ** 2 < 1.0)
    cam = np.zeros((H, W, 3), np.float32) + np.array([150, 205, 214], np.float32)
    serit = (np.sin((xx + yy * 0.6) / 38) > 0.82)
    cam[serit] = (230, 246, 246)
    return duvar, cam, ic, cer


def uygula(modul):
    global C, M
    C = modul; M = modul.M
    C.KONTUR = (38, 32, 34); C.TEN = (236, 186, 148); C.TEN_G = (204, 142, 108); C.SAC = (58, 40, 34)
    C.GOMLEK = (34, 112, 72); C.KREM = (250, 244, 228); C.DUDAK = (180, 80, 70)
    C.yuz_govde = yuz_govde
    M.ayna_sahnesi = ayna_sahnesi
    C.CERCEVE = (214, 166, 52)
    C.PALET.update({
        "gulus_bg": ((38, 64, 140), (244, 146, 72), 1150, (58, 92, 62), (36, 58, 40)), "gunes": (252, 222, 120),
        "golge_bg": ((84, 164, 188), (232, 222, 184), 860, (228, 194, 124), (204, 152, 92)), "golge": (124, 98, 118),
        "kucuk_adam": (150, 40, 40), "vazgec_bg": ((40, 80, 160), (242, 204, 112), 1360, (60, 112, 72), (38, 80, 50)),
        "vazgec_adam": (142, 44, 40), "kadin": (118, 40, 52), "adam": (36, 48, 92), "parca_son": (242, 204, 96)})
