"""Zifir — Uzak: 'Gönderilmeyen mektup' — gece, masa lambası. Kalem mektubu yazar, katlanır, zarfa girer; gönderen
yazılır, alıcı boş kalır. Kamera çekmeceye iner: hepsi Zifir'den, hiçbirinde alıcı yok. Yeni zarf da oraya girer,
çekmece kapanır; masada yalnız kalem ve ucunda bir damla kalır.
Kullanım: mektup_gonderilmeyen.py out.mp4 [olcek] | mektup_gonderilmeyen.py x "t1,t2" sheet.jpg
"""
import math, os
import numpy as np, cv2
from tatmin_ortak import olcek, sm, smm, geri_cik, Sozler, ana, FPS
from yazi_yol import yollar

S = olcek()
W, H = int(1080 * S) // 2 * 2, int(1920 * S) // 2 * 2
T0, SURE = 43.5, 36.5
# Yolun Sonunda sürümü (ZIFIR_SARKI=ys): 1. nakarat. Sahne zamanları Uzak sürümü için yazıldı; YS'nin söz satırı
# başlangıçları Uzak'taki karşılıklarına eşlenir (zaman bükme), sözler gerçek zamanda yazılır.
YS = os.environ.get("ZIFIR_SARKI") == "ys"
BUK_A, BUK_B = [0, 36.5], [0, 36.5]
if YS:
    T0, SURE = 20.5, 38.6
    # mektup uzun yazılır (4 satır), çekmeceye bakış kısa tutulur
    BUK_A = [0, 0.48, 18.9, 19.36, 23.6, 26.6, 27.6, 29.8, 31.0, 33.12, 38.6]
    BUK_B = [0, 0.35, 7.6, 7.88, 11.0, 14.3, 19.6, 22.4, 27.0, 30.0, 36.5]
rng = np.random.default_rng(11)
SOZ = Sozler(T0, SURE, y=1720, renk=(240, 228, 206), boy_max=66)
SOZ.satir = [s for s in SOZ.satir if s[0] > (18.5 if os.environ.get("ZIFIR_SARKI") == "ys" else 7.0)]            # ilk iki satır kâğıda yazılıyor

WH = 3900                                                   # dünya yüksekliği (1080 ölçeğinde)
KENAR = 1990                                                # masanın ön kenarı; altı çekmece
K = 16


def P(x, y, ox=0.0, oy=0.0, z=1.0):
    return int(((x - ox) * z) * S * K), int(((y - oy) * z) * S * K)


def gurultu(h, w, kh, kw, s, sd):
    r = np.random.default_rng(sd)
    return cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (kh, kw)).astype(np.float32), (0, 0), s), (w, h))


# ---------- katmanlar (dünya koordinatı, S ölçeğinde) ----------
hw, ww = int(WH * S), W
YYw = np.arange(hw, dtype=np.float32)[:, None] / S; XXw = np.arange(ww, dtype=np.float32)[None, :] / S
n1 = gurultu(hw, ww, hw // 50 + 2, ww // 3 + 2, 1.0, 2)
damar = np.sin(XXw * 0.03 + 2.6 * n1 + 0.6 * np.sin(YYw * 0.003)) * 0.5 + 0.5
ince = gurultu(hw, ww, hw // 3, ww // 14 + 1, 0.6, 3)
MASA = np.array([62, 38, 25], np.float32) * (0.8 + 0.25 * damar[..., None] + 0.07 * ince[..., None])
# masa kenarı: pah ve gölge
pah = np.clip((YYw - (KENAR - 18)) / 18, 0, 1)
MASA = MASA * (1 + 0.35 * np.exp(-((YYw - (KENAR - 10)) / 6) ** 2))[..., None]
MASA_A = (YYw < KENAR).astype(np.float32) * np.ones_like(XXw)

# çekmece içi: açık renk kontrplak, yan duvarlar
n2 = gurultu(hw, ww, hw // 60 + 2, ww // 4 + 2, 1.0, 5)
CEK = np.array([118, 92, 64], np.float32) * (0.85 + 0.15 * (np.sin(XXw * 0.05 + 2 * n2) * 0.5 + 0.5))[..., None]
duvar = np.minimum(np.clip((XXw - 40) / 50, 0, 1), np.clip((1040 - XXw) / 50, 0, 1))
CEK = CEK * (0.45 + 0.55 * duvar)[..., None]
CEK_UST, CEK_ALT = KENAR - 60, KENAR + 1560                # çekmece kutusu (açıkken altı görünür)
cek_m = ((YYw > CEK_UST) & (YYw < CEK_ALT)).astype(np.float32) * np.ones_like(XXw)
CEK = CEK * (1 - 0.6 * np.clip(1 - (CEK_ALT - YYw) / 60, 0, 1))[..., None]
CEK = CEK * cek_m[..., None] + np.array([10, 9, 9], np.float32) * (1 - cek_m[..., None])


ADRES = yollar("Zifir", 58, 500)
GON = (30, 22)                                              # zarf içinde gönderen yazısının yeri


def zarf(w, h, renk, arka, leke, harf, sd):
    """RGBA zarf parçası (1080 ölçeğinde w,h → S ölçeği)."""
    r = np.random.default_rng(sd)
    pw, ph = int((w + 40) * S), int((h + 40) * S)
    yy = np.arange(ph, dtype=np.float32)[:, None] / S - 20; xx = np.arange(pw, dtype=np.float32)[None, :] / S - 20
    a = ((xx >= 0) & (xx <= w) & (yy >= 0) & (yy <= h)).astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), 0.6 * S + 0.2)
    lif = gurultu(ph, pw, ph // 6 + 2, pw // 6 + 2, 1.0, sd)
    img = np.array(renk, np.float32) * (0.96 + 0.03 * lif[..., None])
    img = img * (1 - 0.12 * np.clip(1 - np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / 26, 0, 1))[..., None]
    c = np.zeros((ph, pw), np.float32)
    k = S * K
    if arka:
        q = [(20, 20), (20 + w / 2, 20 + h * 0.56), (20 + w, 20)]
        cv2.polylines(c, [np.round(np.array(q) * k).astype(np.int32)], False, 1.0, max(1, int(2 * S)), cv2.LINE_AA, 4)
        cv2.line(c, (int(20 * k), int((20 + h) * k)), (int((20 + w * 0.42) * k), int((20 + h * 0.47) * k)), 0.6, max(1, int(1.5 * S)), cv2.LINE_AA, 4)
        cv2.line(c, (int((20 + w) * k), int((20 + h) * k)), (int((20 + w * 0.58) * k), int((20 + h * 0.47) * k)), 0.6, max(1, int(1.5 * S)), cv2.LINE_AA, 4)
        c = cv2.GaussianBlur(c, (0, 0), 0.8 * S + 0.3)
        img = img * (1 - c[..., None] * 0.22)
    if leke:
        lx, ly, lr = r.uniform(0.2, 0.8) * w + 20, r.uniform(0.25, 0.75) * h + 20, r.uniform(48, 70)
        d = np.hypot(xx + 20 - lx, yy + 20 - ly)
        hal = np.exp(-((d - lr) / 4.0) ** 2) * 0.5 + 0.12 * (d < lr)
        img = img * (1 - hal[..., None] * np.array([0.25, 0.4, 0.6], np.float32))
    if harf:
        p, pw2, ph2 = ADRES                              # gönderen: sol üst köşede "Zifir"; alıcı yeri boş
        m = np.zeros((ph, pw), np.float32)
        ox, oy = 20 + GON[0], 20 + GON[1]
        for q in p:
            cv2.polylines(m, [np.round((q + np.array([ox, oy])) * S * 4).astype(np.int32)], False, 1.0, max(1, int(3.0 * S)), cv2.LINE_AA, 2)
        m = cv2.GaussianBlur(m, (0, 0), 0.5 * S + 0.2)
        img = img * (1 - m[..., None] * 0.85) + m[..., None] * 0.85 * np.array([34, 38, 66], np.float32)
    return img, a


def yapistir(img, alf, parca, cx, cy, ang, golge=1.0, ox=0.0, oy=0.0, z=1.0, sol=1.0):
    p, a = parca
    ph, pw = a.shape
    M = cv2.getRotationMatrix2D((pw / 2, ph / 2), ang, z)
    M[0, 2] += (cx - ox) * z * S - pw / 2; M[1, 2] += (cy - oy) * z * S - ph / 2
    h, w = img.shape[:2]
    pa = cv2.warpAffine(a, M, (w, h)) * sol
    if golge > 0:
        g = cv2.GaussianBlur(np.roll(np.roll(pa, int(10 * S * golge), 0), int(6 * S * golge), 1), (0, 0), 7 * S * golge + 0.5)
        img *= (1 - g[..., None] * 0.5)
    pp = cv2.warpAffine(p, M, (w, h))
    img[:] = img * (1 - pa[..., None]) + pp * pa[..., None]
    if alf is not None:
        np.maximum(alf, pa, out=alf)


# çekmecedeki eski zarflar (sararmış; gönderen Zifir, alıcı boş)
ESKI = []
for i in range(16):
    yas = rng.uniform(0, 1)
    renk = np.array([238, 230, 212]) * (1 - yas) + np.array([212, 186, 140]) * yas
    on = rng.random() < 0.6
    cx = rng.uniform(250, 830); cy = KENAR + 150 + i * 82 + rng.uniform(-30, 30)
    ESKI.append((cx, cy, rng.uniform(-14, 14), zarf(560, 330, renk, not on, rng.random() < 0.35, on, 100 + i)))
ESKI.sort(key=lambda e: e[1])
for cx, cy, ang, pr in ESKI:
    yapistir(CEK, None, pr, cx, cy, ang, golge=1.0)

# ---------- mektup ----------
KAGIT = (540, 820, 780, 1000)                                # merkez x,y; w,h
KX0, KY0 = KAGIT[0] - KAGIT[2] / 2, KAGIT[1] - KAGIT[3] / 2
SATIRLAR_YS = [("Diyemedim niye niye", 0.42, 2.0), ("Bilemedim yine yine", 2.25, 3.75),
               ("Yolun sonunda kendimi bile", 4.0, 5.5), ("Görmem görmem niye", 5.75, 7.45)]
SATIRLAR = [("Ufuk daldırır beni", 0.35, 1.95), ("başka bir hayale", 2.05, 3.85),
            ("Yük olur her yudum", 4.15, 5.85), ("içe işledikçe", 5.95, 7.55)]
if YS:
    SATIRLAR = SATIRLAR_YS
YAZI = []
for i, (m, a, b) in enumerate(SATIRLAR):
    p, w, h = yollar(m, 74, 520)
    p = [q + np.array([KX0 + 90 + (i % 2) * 40, KY0 + 150 + i * 120 - h / 2], np.float32) for q in p]
    uz = [float(np.sum(np.linalg.norm(np.diff(q, axis=0), axis=1))) + 1 for q in p]
    ara = min(0.07, 0.3 * (b - a) / max(1, len(p)))           # çizgiler arası kalem kaldırma (satır süresini aşmasın)
    bosluk = ara * (len(p) - 1)
    hiz = sum(uz) / max(0.3, (b - a) - bosluk)
    t = a
    for q, u in zip(p, uz):
        z = t + np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))] / hiz
        YAZI.append((q, z)); t = z[-1] + ara
MUREKKEP = np.array([30, 34, 62], np.float32)


def kagit_doku():
    w, h = KAGIT[2], KAGIT[3]
    pw, ph = int((w + 40) * S), int((h + 40) * S)
    yy = np.arange(ph, dtype=np.float32)[:, None] / S - 20; xx = np.arange(pw, dtype=np.float32)[None, :] / S - 20
    a = cv2.GaussianBlur(((xx >= 0) & (xx <= w) & (yy >= 0) & (yy <= h)).astype(np.float32), (0, 0), 0.6 * S + 0.2)
    lif = gurultu(ph, pw, ph // 5, pw // 5, 0.8, 41)
    img = np.array([242, 236, 222], np.float32) * (0.965 + 0.03 * lif[..., None])
    for i in range(7):                                       # silik satır çizgileri
        y = 150 + i * 120 + 28
        img = img * (1 - 0.05 * np.exp(-((yy - y) / 1.2) ** 2))[..., None]
    return img, a


KDOKU = kagit_doku()
YENI = zarf(560, 330, (240, 233, 216), False, False, False, 300)
ZARF_MASA = (540, 1240, -3.0)                                # masadaki yeni zarfın yeri
YENI_Z = zarf(560, 330, (240, 233, 216), False, False, True, 300)


def kalem_ucu(t):
    """Kalemin ucunun konumu ve kaldırma miktarı (0 değiyor)."""
    if t < 7.6:
        onceki = None
        for q, z in YAZI:
            if t < z[0]:
                if onceki is None:
                    return q[0], 1.0
                pq, pz = onceki
                u = sm((t - pz[-1]) / max(0.01, z[0] - pz[-1]))
                return pq[-1] * (1 - u) + q[0] * u, math.sin(math.pi * u)
            if t <= z[-1]:
                n = int(np.searchsorted(z, t))
                return q[min(n, len(q) - 1)], 0.0
            onceki = (q, z)
        return onceki[0][-1], 0.0
    return None, 0.0


def kare(f):
    tr = f / FPS
    t = float(np.interp(tr, BUK_A, BUK_B))                  # sahne zamanı (YS'de bükülmüş)
    # kamera: kâğıda yakın başlar, geri çekilir; 11'de çekmeceye iner; 27'den kapanırken masaya döner
    z = 1.32 - 0.32 * smm(t / 4.5)
    oy = 960 - 960 / z
    oy = oy + (1630 + 120 * smm((t - 15.5) / 8)) * smm((t - 10.9) / 3.2) - 1750 * smm((t - 27.2) / 4.6)
    ox = 540 - 540 / z
    # çekmece kayıp kapanır
    kap = smm((t - 27.0) / 3.6)
    cek_dy = -1500 * kap
    lamba = 1 - 0.38 * sm((t - 23.1) / 2.6) + 0.18 * sm((t - 31.0) / 2.5)
    # ---- çekmece katmanı
    y0 = int((oy - cek_dy) * S); hh = int(H / z); ww_ = int(W / z)
    def kes(L, dy=0.0):
        a = int((oy - dy) * S); x = int(ox * S)
        p = np.zeros((hh, ww_) + L.shape[2:], np.float32) + (10 if L.ndim == 3 else 0)
        s0, s1 = max(0, a), min(L.shape[0], a + hh)
        if s1 > s0:
            p[s0 - a:s1 - a] = L[s0:s1, x:x + ww_]
        return cv2.resize(p, (W, H), interpolation=cv2.INTER_LINEAR)
    fr = kes(CEK, cek_dy)
    # yeni zarf çekmeceye düşer (19.6-22.6), çekmeceyle birlikte kayar
    if t >= 19.6:
        u = smm((t - 19.6) / 2.6)
        cx = ZARF_MASA[0] * (1 - u) + 600 * u
        cy = ZARF_MASA[1] * (1 - u) + (KENAR + 760) * u + cek_dy
        ang = ZARF_MASA[2] * (1 - u) + 6 * u
        yuk = math.sin(math.pi * u) * 0.5
        yapistir(fr, None, YENI_Z, cx, cy, ang, golge=1 + 2 * yuk, ox=ox, oy=oy, z=z * (1 + 0.08 * yuk))
    # ---- masa katmanı
    masa = kes(MASA); ma = kes(MASA_A)
    # masa kenarının çekmeceye düşen gölgesi
    YY = (np.arange(H, dtype=np.float32)[:, None] / S) / z + oy
    fr = fr * (1 - 0.55 * np.exp(-np.clip(YY - KENAR, 0, None) / 70) * (YY > KENAR))[..., None]
    masa_al = np.zeros((H, W), np.float32)
    # kâğıt → katlanma → zarf
    if t < 9.9:
        kat = smm((t - 8.0) / 1.5)                           # 0 açık, 1 üçe katlı
        img, a = KDOKU
        m = np.zeros(a.shape, np.float32)
        for q, zz in YAZI:
            n = int(np.searchsorted(zz, t))
            if n >= 2:
                cv2.polylines(m, [np.round((q[:n] - np.array([KX0 - 20, KY0 - 20])) * S * 4).astype(np.int32)], False, 1.0,
                              max(1, int(3.4 * S)), cv2.LINE_AA, 2)
        m = cv2.GaussianBlur(m, (0, 0), 0.45 * S + 0.2)
        img = img * (1 - m[..., None] * 0.9) + m[..., None] * 0.9 * MUREKKEP
        if kat > 0:
            ph = img.shape[0]
            yeni_h = max(2, int(ph * (1 - 0.66 * kat)))
            img = cv2.resize(img, (img.shape[1], yeni_h)); a = cv2.resize(a, (a.shape[1], yeni_h))
            yy = np.linspace(0, 1, yeni_h)[:, None]
            img = img * (1 - 0.22 * kat * np.exp(-((yy - 0.5) / 0.02) ** 2))[..., None]
            img = img * (1 - 0.1 * kat * yy)[..., None]
        sol = 1 - sm((t - 9.3) / 0.6)
        cy = KAGIT[1] + (ZARF_MASA[1] - KAGIT[1]) * smm((t - 8.0) / 1.9)
        masa_ust = masa.copy()
        yapistir(masa_ust, masa_al, (img, a), KAGIT[0], cy, -1.5 * (1 - kat) + ZARF_MASA[2] * kat, golge=0.6, ox=ox, oy=oy, z=z, sol=sol)
        masa = masa_ust
    if 9.3 <= t < 19.6 or (t >= 19.6 and False):
        u = sm((t - 9.3) / 0.6)
        yapistir(masa, masa_al, YENI, ZARF_MASA[0], ZARF_MASA[1], ZARF_MASA[2], golge=0.8, ox=ox, oy=oy, z=z, sol=u)
    # zarfa gönderen yazılır (10.0-10.8); alıcı boş kalır
    ux = None
    if 9.95 <= t < 19.6:
        p, w2, h2 = ADRES
        ax, ay = ZARF_MASA[0] - 280 + GON[0], ZARF_MASA[1] - 165 + GON[1]
        top = sum(len(q) for q in p)
        ilerle = sm((t - 10.0) / 0.8)                    # gönderen yazılır; alıcı yerine kalem gider ama yazamaz
        m = np.zeros((H, W), np.float32); kalan = int(top * ilerle); son = None
        for q in p:
            n = min(len(q), kalan); kalan -= n
            if n >= 2:
                qq = (q[:n] + np.array([ax, ay]) - np.array([ox, oy])) * z
                cv2.polylines(m, [np.round(qq * S * 4).astype(np.int32)], False, 1.0, max(1, int(3.4 * S * z)), cv2.LINE_AA, 2)
                son = q[n - 1] + np.array([ax, ay])
        masa = masa * (1 - m[..., None] * 0.9) + m[..., None] * 0.9 * MUREKKEP
        if son is not None:
            ux = son
    fr = fr * (1 - ma[..., None]) + masa * ma[..., None]
    # ---- kalem
    uc, kalk = kalem_ucu(t)
    if uc is None:
        if ux is not None and t < 11.2:
            u = sm((t - 10.85) / 0.3)
            uc = np.array(ux) * (1 - u) + np.array([ZARF_MASA[0] + 10, ZARF_MASA[1] - 20]) * u
            kalk = 0.8 * u
        else:
            uc, kalk = None, 0.0
    if t < 8.0 and uc is not None:
        kalk = max(kalk, sm((t - 7.6) / 0.4))
    if uc is None or t >= 11.2:
        # kalem masaya bırakılmış
        u = smm((t - 11.2) / 1.0) if t >= 11.2 else 0
        x0, y0 = (np.array(ux if ux is not None else (ZARF_MASA[0], ZARF_MASA[1])) if t < 12.2 else np.array([0, 0]))
        bas = np.array([ZARF_MASA[0] + 10, ZARF_MASA[1] - 20]); son = np.array([380.0, 1150.0])
        uc = bas * (1 - u) + son * u if t < 12.2 else son
        aci = -50 * (1 - u) + 12 * u; kalk = 0.6 * math.sin(math.pi * u)
    else:
        aci = -50 + 4 * math.sin(t * 2.1)
    uc = np.array(uc, np.float64)
    r = math.radians(aci)
    d = np.array([math.cos(r), math.sin(r)])          # uçtan gövdeye
    d = np.array([d[0], -abs(d[1]) if aci < 0 else d[1]])
    nrm = np.array([-d[1], d[0]])
    lift = 10 * kalk
    def govde(off):
        b = uc + off
        q = [b, b + d * 58 + nrm * 9, b + d * 58 - nrm * 9]
        g = [b + d * 58 + nrm * 13, b + d * 470 + nrm * 13, b + d * 470 - nrm * 13, b + d * 58 - nrm * 13]
        return q, g
    gl = np.zeros((H, W), np.float32)
    q, g = govde(np.array([14 + lift * 2.2, 22 + lift * 3.0]))
    for poly in (q, g):
        cv2.fillConvexPoly(gl, np.array([P(x, y, ox, oy, z) for x, y in poly], np.int32), 1.0, cv2.LINE_AA, 4)
    gl = cv2.GaussianBlur(gl, (0, 0), (6 + lift * 1.5) * S * z + 0.5)
    fr = fr * (1 - gl[..., None] * 0.55)
    q, g = govde(np.array([0, -lift]))
    kl = np.zeros((H, W, 3), np.float32); ka = np.zeros((H, W), np.float32)
    cv2.fillConvexPoly(kl, np.array([P(x, y, ox, oy, z) for x, y in q], np.int32), (150, 140, 128), cv2.LINE_AA, 4)
    cv2.fillConvexPoly(kl, np.array([P(x, y, ox, oy, z) for x, y in g], np.int32), (22, 20, 24), cv2.LINE_AA, 4)
    for poly in (q, g):
        cv2.fillConvexPoly(ka, np.array([P(x, y, ox, oy, z) for x, y in poly], np.int32), 1.0, cv2.LINE_AA, 4)
    b = uc + np.array([0, -lift])
    cv2.line(kl, P(*(b + d * 70 + nrm * 5), ox, oy, z), P(*(b + d * 460 + nrm * 5), ox, oy, z), (88, 80, 74), max(1, int(3 * S * z)), cv2.LINE_AA, 4)
    cv2.line(kl, P(*(b + d * 62 + nrm * 13), ox, oy, z), P(*(b + d * 62 - nrm * 13), ox, oy, z), (190, 156, 92), max(1, int(7 * S * z)), cv2.LINE_AA, 4)
    cv2.line(kl, P(*(b + d * 6), ox, oy, z), P(*(b + d * 40), ox, oy, z), (215, 205, 190), max(1, int(1.6 * S * z)), cv2.LINE_AA, 4)
    fr = fr * (1 - ka[..., None]) + kl
    # son: kalemin ucunda mürekkep damlası birikir
    if t > 30.5:
        u = sm((t - 30.5) / 3.5)
        cx, cy = uc
        rr = 3 + 7 * u
        dm = np.zeros((H, W), np.float32)
        cv2.circle(dm, P(cx - 6, cy + 4, ox, oy, z), int(rr * S * z * K), 1.0, -1, cv2.LINE_AA, 4)
        dm = cv2.GaussianBlur(dm, (0, 0), 0.6 * S + 0.2)
        fr = fr * (1 - dm[..., None] * 0.92) + dm[..., None] * 0.92 * np.array([20, 24, 48], np.float32)
        hl = np.zeros((H, W), np.float32)
        cv2.circle(hl, P(cx - 6 - rr * 0.35, cy + 4 - rr * 0.35, ox, oy, z), int(rr * 0.25 * S * z * K), 1.0, -1, cv2.LINE_AA, 4)
        fr = fr + cv2.GaussianBlur(hl, (0, 0), 0.6 * S + 0.2)[..., None] * 170 * u
    # ---- lamba ışığı (dünyaya bağlı, sol üstten)
    XX = (np.arange(W, dtype=np.float32)[None, :] / S) / z + ox
    isik = 0.2 + 0.24 * np.clip((YY - KENAR + 200) / 400, 0, 1) + 1.05 * np.exp(-(((XX - 330) / 760) ** 2 + ((YY - 640) / 1250) ** 2))
    isik = isik * lamba
    fr = fr * isik[..., None] * np.array([1.06, 0.98, 0.86], np.float32)
    fr = SOZ.ciz(fr, tr, S)
    vin = (1 - 0.55 * np.clip(((np.arange(W)[None, :] / S - 540) / 820) ** 2 + ((np.arange(H)[:, None] / S - 940) / 1200) ** 2, 0, 1))[..., None]
    fr = fr * vin
    if t < 0.2:
        fr *= t / 0.2
    if tr > SURE - 1.6:
        fr *= max(0, (SURE - tr) / 1.6)
    return np.clip(fr + rng.normal(0, 2.2, (H, W, 1)), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    ana(T0, SURE, kare, W, H)
