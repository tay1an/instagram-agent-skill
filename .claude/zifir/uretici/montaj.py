"""Yüksek çözünürlüklü telifsiz kliplerden vuruşa oturan dikey reel (filtre/kumlanma yok, sert kesmeler).
Tarif: {"ses","srt","t0","planlar":[{"dosya","bas","sure","mx"}], "kanca","kanca_sure","cagri","cagri_sure","kunye"}
Kanca/çağrı Instagram yazı kutusu tarzında (beyaz zemin, siyah kalın yazı). Kullanım: montaj.py tarif.json çıktı.mp4 [kucuk]
"""
import json, os, subprocess, sys
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1] + ["/dev/null"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import reels as R  # noqa: E402
from stok_video import srt_oku  # noqa: E402
from tikla import kutu, kutu_bas  # noqa: E402

W, H, FPS = 1080, 1920, 30


EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


def kutu_emoji(metin, boy, y):
    """kutu() gibi; satır sonundaki emojiyi (ör. 🙏) renkli çizer. (a, t, emoji_rgb, emoji_a) döner."""
    from PIL import Image, ImageDraw, ImageFont
    from tikla import BOLD
    f = ImageFont.truetype(BOLD, boy)
    ef = ImageFont.truetype(EMOJI_FONT, 109)
    es = int(boy * 1.05)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    sat = metin.split("\n")
    em = [s.endswith("🙏") for s in sat]
    sat = [s[:-1].rstrip() if e else s for s, e in zip(sat, em)]
    gen = [d0.textlength(s, font=f) + (es + boy * 0.25 if e else 0) for s, e in zip(sat, em)]
    lh = boy * 1.25; px, py = boy * 0.55, boy * 0.35
    bw, bh = max(gen) + 2 * px, lh * len(sat) + 2 * py
    a = Image.new("L", (W, H), 0); t = Image.new("L", (W, H), 0); er = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0 = (W - bw) / 2, y - bh / 2
    ImageDraw.Draw(a).rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=boy * 0.38, fill=255)
    dt = ImageDraw.Draw(t)
    e1 = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(e1).text((0, 0), "🙏", font=ef, embedded_color=True)
    e1 = e1.crop(e1.getbbox()).resize((es, es), Image.LANCZOS)
    for k, (s, e, g) in enumerate(zip(sat, em, gen)):
        cy = y0 + py + lh * (k + 0.5)
        sx = W / 2 - g / 2
        dt.text((sx, cy), s, font=f, fill=255, anchor="lm")
        if e:
            er.paste(e1, (int(sx + d0.textlength(s, font=f) + boy * 0.25), int(cy - es / 2)), e1)
    ea = np.asarray(er, np.float32)
    return np.asarray(a, np.float32) / 255, np.asarray(t, np.float32) / 255, ea[..., :3], ea[..., 3:] / 255


def kareler(p):
    n = round(p["sure"] * FPS)
    hiz = p.get("hiz", 1.0)
    vf = (f"setpts=PTS/{hiz},fps={FPS},crop='min(iw,ih*9/16)':'min(ih,iw*16/9)':'(iw-ow)*{p.get('mx', 0.5)}':'(ih-oh)/2',"
          f"scale={W}:{H}:flags=lanczos")
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(p["bas"]), "-i", p["dosya"], "-vf", vf, "-an",
                           "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    son = None
    for _ in range(n):
        b = pr.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        son = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32)
        yield son
    pr.wait()
    for _ in range(n - (_ + 1 if son is not None else 0)):   # klip kısa kalırsa son kareyi tut
        yield son


def main(tarif, cikti, kucuk):
    bura = os.path.dirname(os.path.abspath(__file__))
    t0 = tarif["t0"]; sure = sum(p["sure"] for p in tarif["planlar"])
    sozler = [(s - t0, e - t0, R.text_layer(m, R.font(R.F_SERIF, 66, 500), 900, H * 0.74))
              for s, e, m in srt_oku(os.path.join(bura, tarif["srt"])) if e > t0 and s < t0 + sure]
    sozler = [(max(-1, s), (sure + 1 if k == len(sozler) - 1 and sure - e < 1.0 else e), L) for k, (s, e, L) in enumerate(sozler)]
    kanca = kutu(tarif["kanca"], 58, H * 0.19) if tarif.get("kanca") else None
    cagri = kutu_emoji(tarif["cagri"], tarif.get("cagri_boy", 58), H * tarif.get("cagri_y", 0.19))
    kunye = R.text_layer(tarif["kunye"], R.font(R.F_SANS, 30), 960, H * 0.805)
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-ss", f"{t0}", "-t", f"{sure}", "-i", os.path.join(bura, tarif["ses"]),
        "-map", "0:v", "-map", "1:a", "-af", f"afade=t=in:d=0.02,afade=t=out:st={sure - tarif.get('ses_sonu', 0.06)}:d={tarif.get('ses_sonu', 0.06)}",
        "-c:v", "libx264", "-preset", "slow", "-crf", "20" if kucuk else "16", "-maxrate", "9000k" if kucuk else "14000k",
        "-bufsize", "16000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", cikti], stdin=subprocess.PIPE)
    j = 0
    ks, cs = tarif.get("kanca_sure", 2.6), tarif.get("cagri_sure", 2.2)
    for p in tarif["planlar"]:
        for fr in kareler(p):
            u = j / FPS
            out = fr.copy()
            if kanca is not None and u < ks:
                kutu_bas(out, kanca, min(1, (ks - u) / 0.2), 1.0 + 0.06 * max(0, 1 - u / 0.15))
            if u >= sure - cs:
                e = u - (sure - cs)
                al = min(1, e / 0.15)
                kutu_bas(out, cagri[:2], al)
                out[:] = out * (1 - cagri[3] * al) + cagri[2] * cagri[3] * al
                R.comp_text(out, kunye, min(1, e / 0.3) * 0.95, (245, 240, 232))
            for s, e2, L in sozler:
                if s - 0.05 <= u <= e2:
                    R.comp_text(out, L, max(0, min(1, (u - s + 0.05) / 0.2, (e2 - u) / 0.2)), (255, 248, 240))
            ff.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
            j += 1
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main(json.load(open(ARGS[0], encoding="utf-8")), ARGS[1], len(ARGS) > 2 and ARGS[2] == "kucuk")
    print("done", ARGS[1], flush=True)
