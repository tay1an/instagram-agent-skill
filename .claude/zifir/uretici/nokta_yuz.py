"""Noktalardan oluşan, dönen ve şarkıyı söylüyormuş gibi ağzı açılıp kapanan 3B baş (derinlik taraması görünümü).

Yüz tamamen yordamsal (gerçek kişi değil): önden bakan bir derinlik haritası ızgarası 3B nokta bulutuna çevrilir,
baş yavaşça sağa sola döner, alt çene vokal enerjisine göre iner. Açık krem zemin, koyu serif söz.

Kullanım: nokta_yuz.py <tarif.json> <çıktı.mp4> [kucuk]
tarif.json: {"ses": "../yolun-sonunda/yolun-sonunda.wav", "srt": "...", "kunye": "...", "t0": 20.9, "sure": 9.3,
             "son_yazi": "..."}
"""
import json
import os
import subprocess
import sys

ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
BURA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURA)
import numpy as np  # noqa: E402
import cv2  # noqa: E402
import reels as R  # noqa: E402
from stok_video import srt_oku  # noqa: E402

W, H, FPS = 1080, 1920, 30
ZEMIN = np.array([243, 240, 236], np.float32)
AGIZ_Y = -0.50                      # ağız çizgisi (yüz koordinatı, yukarı +)


def g(u, v, cu, cv, su, sv):
    return np.exp(-((u - cu) ** 2 / su ** 2 + (v - cv) ** 2 / sv ** 2))


def yuz_haritasi(nu=74, nv=104):
    """Önden derinlik (z), renk tonu ve bölge etiketleri. u: -1..1 sağ-sol, v: -1.3..1.3 aşağı-yukarı."""
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(1.3, -1.3, nv))
    rng = np.random.default_rng(3)
    u = u + rng.normal(0, 0.004, u.shape); v = v + rng.normal(0, 0.004, v.shape)
    # kafa silueti: üstte geniş kafatası, aşağıda daralan çene
    gen = 0.80 - 0.20 * np.clip(-(v + 0.25) / 0.85, 0, 1) ** 1.6
    yuk = np.where(v > 0, 1.12, 1.02)
    r2 = (u / gen) ** 2 + ((v - 0.05) / yuk) ** 2
    ic = r2 < 1
    z = np.sqrt(np.clip(1 - r2, 0, 1)) * 0.85
    burun = 0.30 * np.exp(-(u / (0.06 + 0.06 * np.clip((0.2 - v) / 0.5, 0, 1))) ** 2) * np.clip((0.30 - v) / 0.55, 0, 1) ** 0.8 * (v > -0.33)
    burun += 0.12 * g(u, v, 0, -0.27, 0.10, 0.07) + 0.07 * g(np.abs(u), v, 0.11, -0.30, 0.06, 0.05)
    burun *= (v > -0.36) | (g(u, v, 0, -0.33, 0.12, 0.03) > 0)
    z += burun
    z -= 0.20 * g(np.abs(u), v, 0.30, 0.16, 0.16, 0.10)                     # göz çukurları
    z -= 0.10 * g(u, v, 0, 0.18, 0.08, 0.08)                                # burun kökü
    z += 0.09 * g(np.abs(u), v, 0.30, 0.15, 0.09, 0.05)                     # göz küresi
    z += 0.09 * g(np.abs(u), v, 0.28, 0.31, 0.22, 0.05)                     # kaş kemiği
    z -= 0.07 * g(np.abs(u), v, 0.62, 0.12, 0.10, 0.25)                     # şakak
    z += 0.07 * g(np.abs(u), v, 0.44, -0.04, 0.13, 0.10)                    # elmacık
    z -= 0.06 * g(np.abs(u), v, 0.38, -0.42, 0.12, 0.16)                    # yanak çukuru
    z -= 0.05 * g(np.abs(u), v, 0.20, -0.36, 0.05, 0.12)                    # burun-dudak çizgisi
    z -= 0.05 * g(np.abs(u), v, 0.22, AGIZ_Y, 0.04, 0.03)                   # ağız köşesi
    z += 0.08 * g(u, v, 0, AGIZ_Y + 0.045, 0.19, 0.035) - 0.03 * g(u, v, 0, -0.38, 0.04, 0.05)  # üst dudak, oluk
    z += 0.08 * g(u, v, 0, AGIZ_Y - 0.06, 0.17, 0.04) - 0.04 * g(u, v, 0, AGIZ_Y, 0.2, 0.012)  # alt dudak, ağız çizgisi
    z -= 0.03 * g(u, v, 0, AGIZ_Y - 0.15, 0.15, 0.04)                        # dudak altı çukur
    z += 0.09 * g(u, v, 0, -0.84, 0.17, 0.09)                                # çene ucu
    # bölgeler: 0 deri, 1 dudak, 2 göz, 3 saç
    bol = np.zeros(u.shape, np.int8)
    bol[(np.abs(u) < 0.19) & (np.abs(v - AGIZ_Y) < 0.07 * (1 - (u / 0.2) ** 2) + 0.012)] = 1
    bol[g(np.abs(u), v, 0.31, 0.16, 0.10, 0.04) > 0.5] = 2
    sac = (v > 0.62 - 0.25 * np.abs(u) ** 2) | ((np.abs(u) > 0.62) & (v > 0.0))
    bol[sac & ic] = 3
    gy, gx = np.gradient(z, v[:, 0], u[0])
    nx, ny, nz = -gx, -gy, np.ones_like(z)
    nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    N = np.stack([nx / nn, ny / nn, nz / nn], -1)
    return u[ic], v[ic], z[ic], bol[ic], N[ic]


def vokal_zarfi(ses, t0, sure, satirlar):
    """Kare başına 0..1 ağız açıklığı: 250-3500 Hz enerjisi, yalnızca söz satırları sırasında."""
    sr = 16000
    ham = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(sure + 0.2), "-i", ses, "-ac", "1",
                          "-ar", str(sr), "-af", "highpass=f=250,lowpass=f=3500", "-f", "f32le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(ham, np.float32)
    n = int(sure * FPS) + 2; hop = sr // FPS
    e = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop + hop] ** 2) + 1e-9) for i in range(n)])
    e = np.log(e); lo, hi = np.percentile(e, 20), np.percentile(e, 97)
    e = np.clip((e - lo) / (hi - lo + 1e-6), 0, 1)
    # hızlı değişimi (hece başları) vurgula
    d = np.clip(np.diff(e, prepend=e[0]), 0, None)
    e = np.clip(0.75 * e + 1.6 * d, 0, 1)
    acik = np.zeros(n)
    for s, b, _ in satirlar:
        a, z = int(max(0, (s - t0 - 0.05) * FPS)), int(min(n, (b - t0) * FPS))
        acik[a:z] = 1
    acik = np.convolve(acik, np.ones(5) / 5, "same")
    m = e * acik
    out = np.zeros(n); y = 0.0
    for i in range(n):                                      # hızlı açılma, yumuşak kapanma
        y = y + (m[i] - y) * (0.65 if m[i] > y else 0.28)
        out[i] = y
    return out


def yaz(fr, layer, alpha, color, dy=0):
    a = layer[0]
    if alpha <= 0:
        return
    if dy:
        a = np.roll(a, dy, 0)
    fr[:] = fr * (1 - a[..., None] * alpha) + a[..., None] * alpha * np.array(color, np.float32)


def uret(tarif, cikti, kucuk):
    t0, sure = tarif["t0"], tarif["sure"]
    ses = os.path.join(BURA, tarif["ses"])
    sozler = srt_oku(os.path.join(BURA, tarif["srt"]))
    satirlar = [(s, e, t) for s, e, t in sozler if e > t0 and s < t0 + sure]
    agiz = vokal_zarfi(ses, t0, sure, satirlar)

    U, V, Z, B, N = yuz_haritasi()
    rng = np.random.default_rng(7)
    titre = rng.normal(0, 1, (len(U), 2)).astype(np.float32)
    # renkler (RGB): deri pembe, dudak kırmızı, göz koyu gri, saç gri
    renk = np.array([[226, 120, 128], [205, 60, 74], [110, 96, 104], [150, 140, 146]], np.float32)[B]
    # normal: derinlik gradyanından (komşu yaklaşık); basit ışık
    alt = (V < AGIZ_Y - 0.02) & (np.abs(U) < 0.62)
    agirlik = np.clip(1 - (np.abs(U) / 0.62) ** 2, 0, 1)                    # çene menteşesi kenarda sabit
    # ağız içi (açılınca görünen koyu noktalar)
    iu, iv = np.meshgrid(np.linspace(-0.16, 0.16, 15), np.linspace(AGIZ_Y + 0.005, AGIZ_Y - 0.18, 12))
    iu, iv = iu.ravel() + rng.normal(0, 0.006, iu.size), iv.ravel() + rng.normal(0, 0.005, iv.size)

    S = 400.0                                   # piksel / birim
    CX, CY = W / 2, H * 0.36
    lyr = [(s - t0, e - t0, R.text_layer(t, R.font(R.F_SERIF, 64, 500), 900, H * 0.665)) for s, e, t in satirlar]
    lyr = [(-1.0 if k == 0 and s < 1.2 else s, e, L) for k, (s, e, L) in enumerate(lyr)]
    if lyr and sure - lyr[-1][1] < 4:
        lyr[-1] = (lyr[-1][0], sure + 1, lyr[-1][2])
    tag = R.text_layer(tarif.get("kunye", "ZİFİR"), R.font(R.F_SANS, 30), 960, H * 0.735)
    son = R.text_layer(tarif["son_yazi"], R.font(R.F_SANS, 34), 960, H * 0.765) if tarif.get("son_yazi") else None

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{t0}", "-t", f"{sure}", "-i", ses, "-map", "0:v", "-map", "1:a",
        "-af", f"afade=t=in:d=0.03,afade=t=out:st={sure - 0.25}:d=0.25",
        "-c:v", "libx264", "-preset", "medium", "-crf", "27" if kucuk else "20", "-maxrate", "3000k" if kucuk else "7000k",
        "-bufsize", "8000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    n = round(sure * FPS)
    for f in range(n):
        t = f / FPS
        faz = 2 * np.pi * t / sure                              # döngü: baş hareketi başa döner
        yaw = 0.42 * np.sin(faz) + 0.08 * np.sin(2 * faz)
        pitch = 0.07 * np.sin(faz + 1.1) - 0.03
        m = agiz[f]
        x, y, z = U.copy(), V.copy(), Z.copy()
        # çene: alt bölge aşağı ve hafif geri
        dy = m * 0.16 * agirlik * alt * np.clip((AGIZ_Y + 0.02 - y) / 0.06, 0, 1)
        y = y - dy; z = z - dy * 0.35
        x = x + titre[:, 0] * 0.0025; y = y + titre[:, 1] * 0.0025
        # ağız içi noktaları
        ac = 0.16 * m
        sec = (iv > AGIZ_Y - ac + 0.01) & (np.abs(iu) < 0.16 * np.sqrt(np.clip(1 - ((iv - (AGIZ_Y - ac / 2)) / (ac / 2 + 1e-3)) ** 2, 0, 1)))
        X = np.concatenate([x, iu[sec]]); Y = np.concatenate([y, iv[sec]])
        Zz = np.concatenate([z, np.full(sec.sum(), 0.62)])
        C = np.concatenate([renk, np.tile(np.array([[120, 40, 52]], np.float32), (sec.sum(), 1))])
        # döndür (yaw: y ekseni, pitch: x ekseni)
        cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
        X2 = X * cy + Zz * sy; Z2 = -X * sy + Zz * cy
        Y2 = Y * cp - Z2 * sp; Z3 = Y * sp + Z2 * cp
        per = 3.2 / (3.2 - Z3)
        px = CX + X2 * S * per; py = CY - Y2 * S * per
        # görünürlük: dönünce arkada kalan yan noktalar seyrelir/kaybolur (yüzey yönü yaklaşık: (x, z) çemberi)
        Ni = np.concatenate([N, np.tile([[0, 0, 1.0]], (sec.sum(), 1))])
        nx2 = Ni[:, 0] * cy + Ni[:, 2] * sy; nz2 = -Ni[:, 0] * sy + Ni[:, 2] * cy
        ny2 = Ni[:, 1] * cp - nz2 * sp; nz3 = Ni[:, 1] * sp + nz2 * cp
        gor = np.clip(nz3 * 3.0 + 0.1, 0, 1)
        L = np.array([-0.45, 0.35, 0.82]); L /= np.linalg.norm(L)
        isik = np.clip(nx2 * L[0] + ny2 * L[1] + nz3 * L[2], 0, 1) ** 1.3
        # ışık: soldan-önden; derinlik arttıkça (öne çıkan) daha aydınlık -> küçük nokta
        isik[len(U):] = 0.45
        r = (1.0 + 5.2 * (1 - isik)) * per
        sira = np.argsort(Z3)
        fr = np.empty((H, W, 3), np.float32); fr[:] = ZEMIN
        for i in sira:
            a = gor[i]
            if a < 0.05:
                continue
            col = ZEMIN + (C[i] * (0.8 + 0.2 * isik[i]) - ZEMIN) * a * (0.3 + 0.6 * (1 - isik[i]))
            cv2.circle(fr, (int(px[i] * 4), int(py[i] * 4)), max(1, int(r[i] * 4 * (0.6 + 0.4 * a))),
                       col.tolist(), -1, cv2.LINE_AA, 2)
        for s, e, L in lyr:
            if s - 0.05 <= t <= e:
                al = min(1, (t - s + 0.05) / 0.25, (e - t) / 0.2)
                yaz(fr, L, max(0, al) * 0.92, (52, 40, 42), int(12 * (1 - min(1, (t - s + 0.05) / 0.4))))
        yaz(fr, tag, 0.75, (90, 80, 80))
        if son is not None and t > sure - 2.2:
            yaz(fr, son, min(1, (t - sure + 2.2) / 0.35) * 0.8, (90, 80, 80))
        ff.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    uret(json.load(open(ARGS[0], encoding="utf-8")), ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
