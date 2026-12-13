"""Hikâyeli, doğal görünümlü Aziz Tahin reel'i (telifsiz stok + kendi görüntülerimiz).
Kullanım: python3 reel2.py SPEC.json [--taslak]
SPEC:
{"id": "...", "muzik": "/yol/parca.mp3" | "jingle-1", "muzik_bas": 0,
 "sfx": [{"t": 0.0, "tur": "pop|whoosh|ding|tik"}],
 "sahneler": [
   {"tip": "video", "src": "/yol/x.mp4", "bas": 0, "sure": 2.0, "x": 0.5, "hiz": 1,
    "yazi": "HTML", "stil": "kutu|dev|alt", "boy": 66, "y": 330},
   {"tip": "foto", "src": "medya/x.jpg", "pos": "50% 50%", "sure": 2.0, "yazi": "..."},
   {"tip": "son", "baslik": "HTML", "alt": "HTML", "pill": "HTML", "sure": 2.6}
 ]}
Göreli yollar .claude/instagram/ altına göredir. Çıktı: medya/reel-<id>.mp4
"""
import json, os, shutil, subprocess, sys
KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HF = os.path.join(KOK, "hyperframes")
spec = json.load(open(sys.argv[1])); taslak = "--taslak" in sys.argv
rid = spec["id"]; D = os.path.join(HF, rid); A = os.path.join(D, "assets")
shutil.rmtree(A, ignore_errors=True); os.makedirs(A, exist_ok=True)
for x in ("fonts", "vendor", "hyperframes.json", "package.json"):
    s = os.path.join(HF, "kis-kasigi", x); d = os.path.join(D, x)
    if not os.path.exists(d): (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, d)
open(os.path.join(D, "meta.json"), "w").write(json.dumps({"id": rid, "name": rid}))
yol = lambda p: p if os.path.isabs(p) else os.path.join(KOK, p)

import re
def yazi_html(i, s):
    if not s.get("yazi"): return ""
    s = dict(s); s["yazi"] = re.sub(r" (?=[\U0001F000-\U0001FFFF\u2600-\u27BF\u2190-\u21FF])", "&nbsp;", s["yazi"])
    stil = s.get("stil", "kutu"); y = s.get("y", 300 if stil != "alt" else 1180)
    if stil == "dev":
        return f'<div class="dev" id="y{i}" style="top:{y}px;font-size:{s.get("boy",150)}px">{s["yazi"]}</div>'
    return f'<div class="kutuwrap" style="top:{y}px"><span class="kutu" id="y{i}" style="font-size:{s.get("boy", 84 if s.get("sabit") else 72)}px">{s["yazi"]}</span></div>'

scenes, anim, t = [], [], 0.0
dur = round(sum(s["sure"] for s in spec["sahneler"]), 2)
for i, s in enumerate(spec["sahneler"], 1):
    a, b = round(t, 2), round(t + s["sure"], 2)
    if s["tip"] == "video":
        out = os.path.join(A, f"v{i}.mp4"); hiz = s.get("hiz", 1); xf = s.get("x", 0.5)
        vf = (f"setpts=PTS/{hiz}," if hiz != 1 else "") + \
             f"crop=ih*9/16:ih:(iw-ih*9/16)*{xf}:0,scale=1080:1920:flags=lanczos,setsar=1,fps=30" + ("," + s["renk"] if s.get("renk") else "")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s.get("bas", 0)), "-t", str((s["sure"] + 0.15) * hiz), "-i", yol(s["src"]),
            "-vf", vf, "-an", "-c:v", "libx264", "-crf", "17", "-g", "15", "-pix_fmt", "yuv420p", out], check=True)
        scenes.append(f'''<video id="m{i}" class="clip" src="assets/v{i}.mp4" muted playsinline data-start="{a}" data-duration="{s["sure"]}" data-track-index="2" style="z-index:2;position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover"></video>
        <div id="s{i}" class="scene clip" data-start="{a}" data-duration="{s["sure"]}" data-track-index="1" style="z-index:3">{'<div class="golge"></div>' if s.get("yazi") else ''}{yazi_html(i, s)}</div>''')
        if s.get("zoom", True):
            anim.append(f'tl.fromTo("#m{i}", {{ scale: 1.0 }}, {{ scale: 1.07, duration: {s["sure"]}, ease: "none" }}, {a});')
    elif s["tip"] == "foto":
        ext = os.path.splitext(s["src"])[1]; shutil.copy(yol(s["src"]), os.path.join(A, f"p{i}{ext}"))
        scenes.append(f'''<div id="s{i}" class="scene clip" data-start="{a}" data-duration="{s["sure"]}" data-track-index="1" style="z-index:3">
        {f'<div class="photo" style="inset:-40px;background-image:url(assets/p{i}{ext});filter:blur(28px) brightness(0.7)"></div>' if s.get("sigdir") else ''}<div class="photo" id="m{i}" style="inset:0;background-image:url('assets/p{i}{ext}');background-position:{s.get("pos","50% 50%")};{'background-size:contain;background-repeat:no-repeat' if s.get("sigdir") else ''}"></div>{'<div class="golge"></div>' if s.get("yazi") else ''}{yazi_html(i, s)}</div>''')
        anim.append(f'tl.fromTo("#m{i}", {{ scale: {s.get("z0",1.15)} }}, {{ scale: {s.get("z1",1.02)}, duration: {s["sure"]}, ease: "power1.out" }}, {a});')
    else:
        shutil.copy(os.path.join(HF, "sablon", s.get("sonfoto", "son-26li-02.jpg")), os.path.join(A, "sonfoto.jpg"))
        scenes.append(f'''<div id="s{i}" class="scene clip" data-start="{a}" data-duration="{s["sure"]}" data-track-index="1" style="background:var(--krem);z-index:5">
        <img id="vk" src="assets/sonfoto.jpg" style="position:absolute;left:0;top:590px;width:1080px;height:608px;object-fit:cover" />
        <div class="safe" style="top:250px"><div id="c1" style="font-weight:900;font-size:{s.get("boy",92)}px;line-height:0.95;color:var(--kirmizi);letter-spacing:-3px">{s["baslik"]}</div>
        <div id="c2" style="font-weight:700;font-size:42px;line-height:1.3;margin-top:18px;color:var(--kahve)">{s.get("alt","")}</div></div>
        <div class="safe" style="top:1230px"><div id="c3"><span class="pill" style="background:var(--kahve);color:var(--krem);font-size:60px;line-height:1.12;padding:26px 34px">{s.get("pill","DM'DEN<br />TAHİN YAZIN")}</span></div>
        <div id="c4" style="margin-top:28px;font-weight:700;font-size:44px;color:var(--kahve)">Türkiye'nin her iline gönderim<br /><span style="color:var(--kirmizi)">@aziz.tahin</span></div></div></div>''')
        anim += [f'tl.fromTo("#c1", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, ease: "back.out(1.7)", duration: 0.4 }}, {a + 0.05});',
                 f'tl.fromTo("#c2", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {a + 0.2});',
                 f'tl.fromTo("#vk", {{ opacity: 0, scale: 1.08 }}, {{ opacity: 1, scale: 1, duration: 0.5 }}, {a});',
                 f'tl.fromTo("#c3", {{ opacity: 0, scale: 0.8, transformOrigin: "left center" }}, {{ opacity: 1, scale: 1, ease: "back.out(1.7)", duration: 0.4 }}, {a + 0.4});',
                 f'tl.to("#c3", {{ scale: 1.05, duration: 0.25, yoyo: true, repeat: 3, ease: "sine.inOut" }}, {a + 1.0});',
                 f'tl.fromTo("#c4", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.3 }}, {a + 0.6});']
    if s.get("yazi") and not s.get("sabit"):
        gec = s.get("gecikme", 0.05)
        anim.append(f'tl.fromTo("#y{i}", {{ opacity: 0, scale: 0.55 }}, {{ opacity: 1, scale: 1, ease: "back.out(2.2)", duration: 0.35 }}, {a + gec});')
    anim.insert(0, f'if ({a} > 0) {{ tl.set("#s{i}", {{ autoAlpha: 0 }}, 0); tl.set("#s{i}", {{ autoAlpha: 1 }}, {a}); }} ' + (f'tl.set("#s{i}", {{ autoAlpha: 0 }}, {b});' if b < dur - 0.01 else ""))
    t = b
src = open(os.path.join(HF, "kis-kasigi", "index.html")).read()
head = src[:src.index("<body>")].replace("Kış sabahı kaşığı", spec.get("baslik", rid))
head = head.replace("</style>", """
      .kutuwrap { position: absolute; left: 70px; width: 820px; text-align: center; }
      .kutu { display: inline; background: #fff; color: #111; font-weight: 900; line-height: 1.42; letter-spacing: -1px;
              padding: 6px 22px; border-radius: 18px; box-decoration-break: clone; -webkit-box-decoration-break: clone; }
      .dev { position: absolute; left: 50px; width: 840px; text-align: center; font-weight: 900; line-height: 0.95; letter-spacing: -4px;
             color: #fff; text-shadow: 0 0 2px #000, 0 6px 30px rgba(0,0,0,0.7), 0 2px 0 #000; }
      .golge { position: absolute; left: 0; right: 0; top: 0; height: 760px; background: linear-gradient(180deg, rgba(0,0,0,0.35), rgba(0,0,0,0)); }
    </style>""")
html = head + f'''<body>
    <div id="root" data-composition-id="{rid}" data-width="1080" data-height="1920" data-start="0" data-duration="{dur}">
      {chr(10).join(scenes)}
      <script>
        (function () {{
          const tl = gsap.timeline({{ paused: true }});
          {chr(10).join(anim)}
          window.__timelines = window.__timelines || {{}};
          window.__timelines["{rid}"] = tl;
        }})();
      </script>
    </div>
  </body>
</html>
'''
open(os.path.join(D, "index.html"), "w").write(html)
S = os.environ.get("SCRATCH", "/tmp")
sessiz = os.path.join(S, f"{rid}-sessiz.mp4")
cmd = ["npx", "--yes", "hyperframes@0.8.209", "render", "-o", sessiz] + (["-f", "3", "-q", "draft"] if taslak else [])
r = subprocess.run(cmd, cwd=D, capture_output=True, text=True)
print([l for l in r.stdout.splitlines() if "rendered" in l] or r.stdout[-800:] + r.stderr[-800:])
for x in (".hyperframes", ".transcode-cache"): shutil.rmtree(os.path.join(D, x), ignore_errors=True)
if taslak: sys.exit()

# Ses: müzik + efektler
m = spec.get("muzik", "jingle-1")
mp = os.path.join(KOK, "medya", "muzik", f"{m}.m4a") if m.startswith("jingle") else m
inputs = ["-i", sessiz, "-ss", str(spec.get("muzik_bas", 0)), "-i", mp]
fc = [f"[1:a]volume={spec.get('muzik_vol', 1.0)},afade=t=in:d=0.15,afade=t=out:st={max(0, dur - 1.2)}:d=1.2[mz]"]
mix = ["[mz]"]
SFX = {"pop": "sine=f=520:d=0.09,afade=t=out:d=0.09,volume=0.7",
       "ding": "sine=f=1320:d=0.35,afade=t=out:d=0.35,volume=0.45",
       "tik": "sine=f=2200:d=0.03,volume=0.5",
       "whoosh": "anoisesrc=d=0.45:c=pink:a=0.5,bandpass=f=900:w=800,afade=t=in:d=0.2,afade=t=out:st=0.2:d=0.25"}
for k, e in enumerate(spec.get("sfx", [])):
    ms = int(e["t"] * 1000)
    fc.append(f"{SFX[e['tur']]},adelay={ms}|{ms},aformat=channel_layouts=stereo[e{k}]"); mix.append(f"[e{k}]")
fc.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5[a]")
out = os.path.join(KOK, "medya", f"reel-{rid}.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", str(dur), "-movflags", "+faststart", out], check=True)
print(out)
