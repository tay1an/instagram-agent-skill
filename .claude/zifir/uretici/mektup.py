"""Zifir — Uzak: 'Mektup' — kâğıt kesme gece şehri. Mektup katlanıp kâğıt kuşa döner, şehir üstünde uçar,
uzaktaki ışıklı pencereye gider; ışık söner, kuş tekrar mektup olur, nakaratla ışık yeniden yanar.
Kullanım: mektup.py out.mp4 | mektup.py x "t1,t2" sheet.jpg
"""
import math, os, subprocess, sys
import numpy as np, cv2

BURA = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
SES = os.path.join(BURA, "uzak.m4a")
T0, SURE = 17.8, 30.0
NF = int(SURE * FPS)
ISIK_SON, ISIK_YAN = 17.6, 26.0
rng = np.random.default_rng(21)

GECE1 = np.array([18, 22, 48], np.float32)
GECE2 = np.array([40, 34, 66], np.float32)
KAGIT = np.array([238, 230, 214], np.float32)
SARI = np.array([255, 196, 104], np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


# --- kâğıt şehir katmanları (dünya x koordinatında siluet profilleri)
def sehir_profil(n, gen_min, gen_max, h_min, h_max, tohum):
    r = np.random.default_rng(tohum)
    xs, hs, x = [], [], -400.0
    while x < 4200:
        w = r.uniform(gen_min, gen_max); h = r.uniform(h_min, h_max)
        xs.append((x, x + w, h)); x += w + r.uniform(0, 30)
    return xs


KATMAN = [  # (parallax, taban y, binalar, renk, pencere yoğunluğu)
    (0.25, 1260, sehir_profil(0, 120, 260, 260, 560, 1), np.array([46, 46, 84], np.float32), 0.05),
    (0.55, 1400, sehir_profil(0, 140, 300, 220, 520, 2), np.array([32, 32, 64], np.float32), 0.07),
    (1.00, 1560, sehir_profil(0, 180, 340, 160, 420, 3), np.array([20, 20, 42], np.float32), 0.0),
]
HEDEF_X = 2010.0   # hedef binanın dünya x'i (parallax 0.55 katmanı)
HEDEF_PENCERE = (HEDEF_X + 60, 1400 - 380)   # katman koordinatında pencere


def kamera_x(t):
    if t < 3.0:
        return 0.0
    if t < 18.5:
        return 2300 * ease((t - 3.0) / 15.5)
    return 2300.0


def katman_ciz(fr, kx, par, taban, binalar, renk, pen, t):
    """Kâğıt kesme: dolgu + hafif üst ışık + alt gölge (katmanın altındakine düşen)."""
    m = np.zeros((H, W), np.float32)
    off = kx * par
    for (x0, x1, h) in binalar:
        sx0, sx1 = int(x0 - off), int(x1 - off)
        if sx1 < -50 or sx0 > W + 50:
            continue
        cv2.rectangle(m, (sx0, int(taban - h)), (sx1, H), 1.0, -1)
        if (int(x0) // 7) % 3 == 0:   # bazı çatılarda üçgen
            cv2.fillPoly(m, [np.array([(sx0, int(taban - h)), ((sx0 + sx1) // 2, int(taban - h - 60)), (sx1, int(taban - h))], np.int32)], 1.0)
    golge = cv2.GaussianBlur(np.roll(m, 14, 0), (0, 0), 12)[..., None] * 0.55
    fr *= (1 - golge)
    mm = cv2.GaussianBlur(m, (0, 0), 0.8)[..., None]
    doku = (1 + 0.04 * np.sin(xx * 0.9 + yy * 0.7)[..., None])
    fr[:] = fr * (1 - mm) + renk * doku * mm
    return m


def kus_noktalari(cx, cy, olc, kanat, aci, katla):
    """katla: 0 = düz mektup (dikdörtgen), 1 = kâğıt kuş. Döndürür: üçgen listesi (renk tonu ile)."""
    # mektup dikdörtgeni → kuş gövdesi + iki kanat
    mektup = [(-70, -48), (70, -48), (70, 48), (-70, 48)]
    gov = [(-80, 6), (90, -4), (-30, 18)]
    k1 = [(-20, 0), (30, 0), (-10, -110 * kanat)]
    k2 = [(-20, 4), (30, 4), (0, 70 * kanat)]
    kuyruk = [(-80, 6), (-110, -20), (-60, 10)]
    def don(p):
        x, y = p; c, s = math.cos(aci), math.sin(aci)
        return (cx + olc * (x * c - y * s), cy + olc * (x * s + y * c))
    if katla < 0.999:
        q = katla
        # mektubun dört köşesi kuşun köşelerine kayar; ortada katlanan üçgenler
        hedef = [gov[1], k1[2], gov[0], k2[2]]
        dik = [(m[0] * (1 - q) + h[0] * q, m[1] * (1 - q) + h[1] * q) for m, h in zip(mektup, hedef)]
        return [([don(p) for p in dik], 1.0), ([don(p) for p in [dik[0], dik[2], (0, 0)]], 0.82)]
    return [([don(p) for p in kuyruk], 0.78), ([don(p) for p in k2], 0.86), ([don(p) for p in gov], 0.95), ([don(p) for p in k1], 1.0)]


def kus_durum(t, kx):
    """Döner: ekran x, y, ölçek, kanat açıklığı, açı, katlanma."""
    if t < 3.0:   # masada mektup, katlanır
        k = ease((t - 0.4) / 2.2)
        return 540, 1200 - 260 * ease((t - 2.4) / 0.6), 2.2 - 0.6 * k, 0.4 + 0.6 * k, -0.05, k
    kanat = 0.55 + 0.45 * math.sin(t * 9)
    if t < 9.0:
        g = t - 3.0
        return 540 + 60 * math.sin(g * 0.8), 940 - 120 * math.sin(g * 0.5), 1.6, kanat, -0.12 + 0.08 * math.sin(g * 2), 1.0
    if t < 15.0:  # rüzgâr: savrulup takla atar, toparlanır
        g = t - 9.0
        tak = math.exp(-((g - 2.2) / 0.9) ** 2)
        return 540 - 180 * tak, 900 + 140 * tak * math.sin(g * 5), 1.5, kanat, -0.1 + tak * 2 * math.pi * ease((g - 1.3) / 1.8), 1.0
    # pencereye doğru: ekran koordinatında hedef pencere
    px = HEDEF_PENCERE[0] - kx * 0.55; py = HEDEF_PENCERE[1] + 90
    if t < 19.5:
        k = ease((t - 15.0) / 4.5)
        x = 540 * (1 - k) + (px - 10) * k; y = 900 * (1 - k) + py * k
        return x, y, 1.5 - 0.7 * k, kanat * (1 - 0.6 * k), -0.1 + 0.1 * k, 1.0
    k = ease((t - 19.5) / 1.6)   # pervaza konup tekrar mektuba döner
    return px - 10, py + 4 * k, 0.8, 0.3 * (1 - k), 0.0, 1 - k


def kare(f):
    t = f / FPS
    kx = kamera_x(t)
    gy = (yy / H)[..., None]
    fr = GECE1 * (1 - gy) + GECE2 * gy
    # ay ve yıldızlar
    ay = np.exp(-(((xx - 820 + kx * 0.05) / 70) ** 2 + ((yy - 380) / 70) ** 2))[..., None]
    fr = fr + ay * KAGIT * 0.9 + cv2.GaussianBlur(ay[..., 0], (0, 0), 60)[..., None] * KAGIT * 0.4
    for i, (par, taban, binalar, renk, pen) in enumerate(KATMAN):
        katman_ciz(fr, kx, par, taban, binalar, renk, pen, t)
        if i == 1:   # hedef bina ve pencere bu katmanda
            bx = HEDEF_X - kx * par
            cv2.rectangle(fr, (int(bx - 40), int(taban - 520)), (int(bx + 220), H), tuple((renk * 1.15).tolist()), -1)
            wx, wy = int(HEDEF_PENCERE[0] - kx * par), int(HEDEF_PENCERE[1])
            if t < ISIK_SON:
                yan = 1.0
            elif t < ISIK_YAN:
                yan = max(0.0, 1 - (t - ISIK_SON) / 0.25)
            else:
                yan = ease((t - ISIK_YAN) / 0.6)
            pen_m = np.zeros((H, W), np.float32)
            cv2.rectangle(pen_m, (wx - 50, wy - 70), (wx + 50, wy + 70), 1.0, -1)
            fr = fr * (1 - pen_m[..., None]) + pen_m[..., None] * (SARI * yan + np.array([30, 30, 50], np.float32) * (1 - yan))
            parl = cv2.GaussianBlur(pen_m, (0, 0), 50)[..., None] * yan
            fr = fr + parl * SARI * (0.7 if t < ISIK_YAN else 1.0 + 0.4 * ease((t - ISIK_YAN) / 1.5))
            # pervaz
            cv2.rectangle(fr, (wx - 64, wy + 70), (wx + 64, wy + 80), tuple((KAGIT * 0.5).tolist()), -1)
    # oda ve masa önde (kamera kaydıkça soldan çıkar)
    oda_x = -kx * 1.2
    if oda_x > -W:
        cv2.rectangle(fr, (int(oda_x - 200), 1300), (int(oda_x + 760), H), tuple((GECE1 * 0.75).tolist()), -1)   # masa
        cv2.line(fr, (int(oda_x - 200), 1300), (int(oda_x + 760), 1300), tuple((KAGIT * 0.35).tolist()), 3, cv2.LINE_AA)
        cv2.rectangle(fr, (int(oda_x - 200), 0), (int(oda_x + 60), H), tuple((GECE1 * 0.6).tolist()), -1)          # pencere kenarı
        cv2.rectangle(fr, (int(oda_x + 1000), 0), (int(oda_x + 1080), H), tuple((GECE1 * 0.6).tolist()), -1)
    # kâğıt kuş / mektup
    x, y, olc, kanat, aci, katla = kus_durum(t, kx)
    gol = np.zeros((H, W), np.float32)
    for pts, ton in kus_noktalari(x + 10, y + 18, olc, kanat, aci, katla):
        cv2.fillPoly(gol, [np.array(pts, np.int32)], 1.0, cv2.LINE_AA)
    gol = cv2.GaussianBlur(gol, (0, 0), 8)[..., None] * 0.45
    fr = fr * (1 - gol)
    for pts, ton in kus_noktalari(x, y, olc, kanat, aci, katla):
        p = np.array(pts, np.int32)
        renk = KAGIT * ton
        if t >= ISIK_YAN:   # ışık yanınca mektup sıcak ışıkla boyanır
            renk = renk * (1 - 0.35 * ease((t - ISIK_YAN) / 0.8)) + SARI * 0.35 * ease((t - ISIK_YAN) / 0.8)
        cv2.fillPoly(fr, [p], tuple(renk.tolist()), cv2.LINE_AA)
        cv2.polylines(fr, [p], True, tuple((KAGIT * ton * 0.75).tolist()), 1, cv2.LINE_AA)
    # rüzgâr çizgileri (9-15 sn)
    if 9.0 <= t < 15.0:
        g = t - 9.0
        for j in range(7):
            yy0 = 600 + j * 110 + 30 * math.sin(j * 2.1)
            x0 = (W + 300) - ((g * 900 + j * 260) % (W + 600))
            cv2.line(fr, (int(x0), int(yy0)), (int(x0 + 220), int(yy0 - 20)), tuple((KAGIT * 0.35).tolist()), 2, cv2.LINE_AA)
    # ışık yanınca sıcak hale tüm ekrana yayılır
    if t >= ISIK_YAN:
        k = ease((t - ISIK_YAN) / 2.5)
        fr = fr + np.exp(-(((xx - x) / 500) ** 2 + ((yy - y) / 600) ** 2))[..., None] * SARI * 0.18 * k
    # final: kamera pencereye yaklaşır
    if t > 18.5:
        z = 1 + 1.3 * ease((t - 18.5) / 4.0)
        wx, wy = HEDEF_PENCERE[0] - kx * 0.55, HEDEF_PENCERE[1] + 40
        M = np.float32([[z, 0, W / 2 - wx * z + (wx - W / 2) * (1 - (z - 1) / 1.3) * 0], [0, z, H * 0.45 - wy * z]])
        M[0, 2] = W / 2 - wx * z; 
        fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    vin = (1 - 0.45 * np.clip(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.47) / (H * 0.66)) ** 2, 0, 1))[..., None]
    fr = fr * vin
    if t > SURE - 0.6:
        fr *= max(0, (SURE - t) / 0.6)
    fr = fr + rng.normal(0, 3, (H, W, 1)).astype(np.float32)
    return np.clip(fr, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    if sys.argv[1] == "x":
        ims = [cv2.resize(kare(int(float(v) * FPS)), (216, 384)) for v in sys.argv[2].split(",")]
        cv2.imwrite(sys.argv[3], cv2.cvtColor(np.concatenate(ims, 1), cv2.COLOR_RGB2BGR)); sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-ss", str(T0), "-t", str(SURE), "-i", SES, "-af", f"afade=t=in:d=0.3,afade=t=out:st={SURE - 1.5}:d=1.5",
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-b:v", "7M", "-maxrate", "10M",
                           "-bufsize", "14M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                           "-shortest", sys.argv[1]], stdin=subprocess.PIPE)
    for f in range(NF):
        ff.stdin.write(kare(f).tobytes())
    ff.stdin.close(); ff.wait(); print("done")
