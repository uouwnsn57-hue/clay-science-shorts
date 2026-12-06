"""Build a HyperFrames project (1080x1920 vertical short) from an episode.json description.

usage: python build.py <episode_dir>
  reads  <episode_dir>/episode.json, voice WAVs, images
  writes <episode_dir>/edit/  (index.html, compositions/sNN.html, assets/, timeline.json)
then:   cd <episode_dir>/edit && npx --yes hyperframes@<ver> check --json / snapshot / render

Timing comes from the voice: each scene = LEAD + its voice line + TAIL. A line's captions can be split
into parts; each part starts at the voice pause nearest its share of the text. Everything else on screen
is placed by `part` (which caption part) + `at` (seconds after that part starts).
See example/episode.json for every option.
"""
import json, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
from common import config, ffmpeg, font_path

cfg = config()
FFM, FFP = ffmpeg(cfg)
EP = Path(sys.argv[1]).resolve()
SPEC = json.loads((EP / "episode.json").read_text(encoding="utf-8"))
ED = EP / "edit"; A = ED / "assets"
for sub in ("img", "audio", "fonts"):
    (A / sub).mkdir(parents=True, exist_ok=True)
(ED / "compositions").mkdir(exist_ok=True)
FONT = font_path(cfg); shutil.copy(FONT, A / "fonts" / FONT.name)
HFV = cfg.get("hyperframes_version", "0.9.72")

W, H = 1080, 1920
LEAD, TAIL = 0.12, 0.15
C = {"cream": "#f6ecdf", "ink": "#3a2a22", "accent": "#c2410c", "pink": "#ff6f91", **SPEC.get("colors", {})}


def probe(p):
    return float(subprocess.run([FFP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


# ---- images: copy everything referenced, remember sizes
ASZ = {}
def asset(rel, as_jpg=False):
    src = EP / rel
    name = src.stem + (".jpg" if as_jpg else src.suffix)
    dst = A / "img" / name
    if as_jpg:
        Image.open(src).convert("RGB").resize((W, round(W * Image.open(src).height / Image.open(src).width)), Image.LANCZOS).save(dst, quality=92)
    else:
        shutil.copy(src, dst)
    ASZ[name] = Image.open(dst).size
    return f"assets/img/{name}"


# ---- voice lines and their pauses
nchar = lambda s: len(re.findall(r"[\w]", re.sub("<[^>]+>", "", s)))
VO = EP / SPEC.get("voice_dir", "audio/vo")
scenes, t = [], 0.0
for i, sc in enumerate(SPEC["scenes"], 1):
    lid, caps = sc["line"], sc["captions"]
    p = VO / f"{lid}.wav"; shutil.copy(p, A / "audio" / p.name); d = probe(p)
    log = subprocess.run([FFM, "-hide_banner", "-i", str(p), "-af", "silencedetect=noise=-35dB:d=0.1", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    mids = [(a + b) / 2 for a, b in zip(st, en) if 0.3 < a < d - 0.3]
    tot, cum, cuts = sum(nchar(x) for x in caps), 0, []
    for x in caps[:-1]:
        cum += nchar(x); guess = d * cum / tot
        near = min(mids, key=lambda m: abs(m - guess)) if mids else guess
        cuts.append(round(near if abs(near - guess) < 0.9 else guess, 3))
    dur = round(LEAD + d + TAIL, 3)
    scenes.append({"id": f"s{i:02d}", "spec": sc, "line": lid, "vo_dur": d, "start": round(t, 3), "dur": dur,
                   "parts": [LEAD] + [round(LEAD + c, 3) for c in cuts]})
    t += dur
END = SPEC.get("end_card")
if END:
    scenes.append({"id": f"s{len(scenes) + 1:02d}", "spec": None, "line": None, "start": round(t, 3),
                   "dur": END.get("duration", 4.5), "parts": [0]})
    t += END.get("duration", 4.5)
TOTAL = round(t, 3)
print("total", TOTAL, "s")

CSS = f"""
@font-face {{ font-family: 'Main'; src: url('assets/fonts/{FONT.name}'); }}
#root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Main', sans-serif; background: {C['cream']}; color: {C['ink']}; }}
.bg {{ position: absolute; left: 0; top: 15px; width: 1080px; height: 1890px; object-fit: cover; }}
.paper {{ position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 38%, #fff8ee 0%, {C['cream']} 55%, #ecdcc8 100%); }}
.it {{ position: absolute; }}
.it img {{ position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: contain; }}
.cap {{ position: absolute; left: 100px; width: 780px; bottom: 690px; text-align: center; }}
.cap .box {{ display: inline-block; padding: 16px 30px; border-radius: 26px; background: rgba(40, 26, 18, 0.82);
  color: #fff; font-size: 44px; line-height: 1.3; }}
.kw {{ position: absolute; left: 100px; width: 780px; top: 300px; text-align: center; }}
.kw .in {{ display: inline-block; padding: 16px 38px; border-radius: 28px; background: #fffaf2; color: {C['ink']};
  font-size: 74px; line-height: 1.18; border: 7px solid {C['ink']}; box-shadow: 0 10px 0 {C['ink']}; }}
.kw .in b {{ color: {C['accent']}; font-weight: normal; }}
.kw .in small {{ display: block; font-size: 38px; color: #7a6152; margin-top: 4px; }}
.tag {{ position: absolute; padding: 8px 24px; border-radius: 40px; background: {C['pink']}; color: #fff; font-size: 46px;
  box-shadow: 0 6px 0 rgba(0,0,0,0.18); }}
.txt {{ position: absolute; text-align: center; line-height: 1.1; }}
.txt.stroke {{ -webkit-text-stroke: 8px {C['ink']}; paint-order: stroke fill; }}
.stamp {{ position: absolute; padding: 12px 34px; border: 10px solid #e23b2e; border-radius: 18px; color: #e23b2e;
  background: rgba(255,255,255,0.75); letter-spacing: 0.04em; }}
"""

r3 = lambda x: round(x, 3)
ENTER = {
    "pop": '{opacity: 0, scale: 0.2}, {opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.8)"}',
    "drop": '{opacity: 0, y: -500}, {opacity: 1, y: 0, duration: 0.45, ease: "bounce.out"}',
    "slide": '{opacity: 0, x: 500}, {opacity: 1, x: 0, duration: 0.4, ease: "back.out(1.4)"}',
    "fade": '{opacity: 0, y: 30}, {opacity: 1, y: 0, duration: 0.3, ease: "power2.out"}',
    "slam": '{opacity: 0, scale: 2.2}, {opacity: 1, scale: 1, duration: 0.3, ease: "power3.in"}',
}
AUTO_SFX = {"pop": ("pop", 0.35), "drop": ("thud", 0.5), "slide": ("whoosh", 0.35), "slam": ("thud", 0.5)}


def loop(sel, prop, t0, t1, per):
    n = max(1, int((t1 - t0) / per) - 1)
    n -= (n % 2 == 0)
    return f'tl.to("{sel}", {{{prop}, duration: {per}, yoyo: true, repeat: {max(1, n)}, ease: "sine.inOut"}}, {r3(t0)});\n'


def place(s, el, html_fn, sfx_list):
    """common timing/animation for items, texts, tags, stamps"""
    parts, d = s["parts"], s["dur"]
    t0 = r3(parts[el.get("part", 0)] + el.get("at", 0.0))
    t_end = r3(parts[el["hide_part"]] - 0.1) if el.get("hide_part") is not None else d
    anim = el.get("anim", "pop")
    sel = f'#{s["id"]}-{el["id"]}'
    html = html_fn(sel[1:], "" if anim == "none" else "opacity:0;")
    js = f'tl.fromTo("{sel}", {ENTER[anim]}, {t0});\n' if anim != "none" else ""
    if el.get("bob"): js += loop(sel + "-in", f'y: -{el.get("bob_px", 8)}', t0 + 0.4, t_end, el.get("bob_per", 0.38))
    if el.get("wobble"): js += loop(sel + "-in", f'rotation: {el.get("wobble_deg", 4)}', t0 + 0.4, t_end, 0.55)
    if el.get("pulse"): js += loop(sel + "-in", "scale: 1.08", t0 + 0.4, t_end, 0.45)
    if el.get("spin"): js += f'tl.to("{sel}-in", {{rotation: 360, duration: {r3(max(0.5, t_end - t0 - 0.4))}, ease: "none"}}, {r3(t0 + 0.4)});\n'
    if el.get("hide_part") is not None: js += f'tl.to("{sel}", {{opacity: 0, scale: 0.85, duration: 0.12}}, {t_end});\n'
    if SPEC.get("auto_sfx", True) and anim in AUTO_SFX and el.get("sfx", True):
        sfx_list.append((s, AUTO_SFX[anim][0], t0, AUTO_SFX[anim][1]))
    return html, js


def scene_html(s, sfx_list):
    sc, sid, parts, d = s["spec"], s["id"], s["parts"], s["dur"]
    body, js = "", ""
    if sc.get("bg"):
        src = asset(sc["bg"], as_jpg=True)
        body += f'<img class="bg" id="{sid}-bg" src="{src}" />'
        z0, z1 = sc.get("push", [1.0, 1.1])
        js += f'tl.fromTo("#{sid}-bg", {{scale: {z0}}}, {{scale: {z1}, duration: {d}, ease: "none", transformOrigin: "50% 60%"}}, 0);\n'
    else:
        body += f'<div class="paper" id="{sid}-paper"></div>'
    for el in sc.get("items", []):
        src = asset(el["img"]); iw, ih = ASZ[Path(src).name]; h = round(el["w"] * ih / iw)
        hf = lambda i, op, el=el, src=src, h=h: (f'<div class="it" id="{i}" style="left:{el["x"]}px;top:{el["y"]}px;width:{el["w"]}px;height:{h}px;'
                                                 f'z-index:{el.get("z", 4)};{op}"><img id="{i}-in" src="{src}" /></div>')
        a, b = place(s, el, hf, sfx_list); body += a; js += b
    for el in sc.get("texts", []):
        hf = lambda i, op, el=el: (f'<div class="txt{" stroke" if el.get("stroke", True) else ""}" id="{i}" style="left:{el.get("x", 100)}px;'
                                   f'width:{el.get("w", 780)}px;top:{el["y"]}px;font-size:{el.get("size", 120)}px;color:{el.get("color", C["accent"])};'
                                   f'z-index:{el.get("z", 6)};{op}"><div id="{i}-in">{el["html"]}</div></div>')
        a, b = place(s, el, hf, sfx_list); body += a; js += b
    for el in sc.get("tags", []):
        el = {"anim": "fade", **el}
        hf = lambda i, op, el=el: (f'<div class="tag" id="{i}" style="left:{el["x"]}px;top:{el["y"]}px;background:{el.get("color", C["pink"])};'
                                   f'z-index:{el.get("z", 8)};{op}"><span id="{i}-in">{el["text"]}</span></div>')
        a, b = place(s, el, hf, sfx_list); body += a; js += b
    for el in sc.get("stamps", []):
        el = {"anim": "slam", **el}
        rot = el.get("rotation", -10)
        hf = lambda i, op, el=el, rot=rot: (f'<div id="{i}" style="position:absolute;left:{el["x"]}px;top:{el["y"]}px;z-index:{el.get("z", 9)};{op}">'
                                            f'<div class="stamp" id="{i}-in" style="position:relative;font-size:{el.get("size", 92)}px;transform:rotate({rot}deg)">{el["text"]}</div></div>')
        a, b = place(s, el, hf, sfx_list); body += a; js += b
    # keywords: each lasts until the next one or the scene end
    kws = sc.get("keywords", [])
    for k, kw in enumerate(kws):
        st = r3(parts[kw.get("part", 0)] + kw.get("at", 0.0)) if k or kw.get("part", 0) else 0.05
        en = r3(parts[kws[k + 1].get("part", 0)] + kws[k + 1].get("at", 0.0)) if k + 1 < len(kws) else d
        body += (f'<div class="kw clip" id="{sid}-kw{k}" data-start="{st}" data-duration="{r3(en - st)}" data-track-index="2" '
                 f'style="z-index:15;top:{kw.get("top", 300)}px"><div class="in" id="{sid}-kwin{k}">{kw["html"]}</div></div>')
        js += f'tl.fromTo("#{sid}-kwin{k}", {{opacity: 0, scale: 0.6, rotation: -3}}, {{opacity: 1, scale: 1, rotation: 0, duration: 0.28, ease: "back.out(2.2)"}}, {st});\n'
    # captions
    ends = parts[1:] + [d]
    for k, (a, b) in enumerate(zip(parts, ends)):
        cid = f"{sid}-cap{k}"
        body += (f'<div class="cap clip" id="{cid}" data-start="{a}" data-duration="{r3(b - a)}" data-track-index="3" style="z-index:20">'
                 f'<div class="box" id="{cid}-box">{sc["captions"][k]}</div></div>')
        js += f'tl.fromTo("#{cid}-box", {{opacity: 0, y: 16}}, {{opacity: 1, y: 0, duration: 0.15, ease: "power2.out"}}, {a});\n'
    for x in sc.get("sfx", []):
        sfx_list.append((s, x["name"], r3(parts[x.get("part", 0)] + x.get("at", 0.0)), x.get("vol", 0.35)))
    return body, js


def end_html(s, sfx_list):
    d = s["dur"]
    src = asset(END["img"]); iw, ih = ASZ[Path(src).name]; w = END.get("w", 400); h = round(w * ih / iw)
    body = '<div class="paper" id="end-paper"></div>'
    body += (f'<div class="it" id="end-m" style="left:{(W - w) // 2}px;top:330px;width:{w}px;height:{h}px;z-index:3">'
             f'<img id="end-m-in" src="{src}" /></div>')
    body += (f'<div id="end-t" style="position:absolute;left:100px;width:780px;top:{330 + h + 70}px;text-align:center;z-index:5;'
             f'font-size:64px;line-height:1.3;opacity:0">{END.get("text", "")}</div>')
    body += (f'<div id="end-src" style="position:absolute;left:100px;width:780px;top:{330 + h + 280}px;text-align:center;z-index:5;'
             f'font-size:32px;line-height:1.5;color:#6b5547;opacity:0">{END.get("source", "")}</div>')
    js = 'tl.fromTo("#end-m", {opacity: 0, scale: 0.5}, {opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.8)"}, 0.05);\n'
    js += loop("#end-m-in", "y: -8", 0.5, d, 0.4)
    js += 'tl.fromTo("#end-t", {opacity: 0, y: 30}, {opacity: 1, y: 0, duration: 0.3, ease: "power2.out"}, 0.3);\n'
    js += 'tl.fromTo("#end-src", {opacity: 0}, {opacity: 1, duration: 0.3}, 0.2);\n'
    sfx_list.append((s, "sparkle", 0.1, 0.3))
    return body, js


sfx_list = []
for s in scenes:
    body, js = scene_html(s, sfx_list) if s["spec"] else end_html(s, sfx_list)
    (ED / "compositions" / f'{s["id"]}.html').write_text(f"""<template>
  <style>{CSS}</style>
  <div id="root" data-composition-id="{s["id"]}" data-width="{W}" data-height="{H}" data-layout-allow-overlap data-layout-allow-overflow>
    {body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{js}    window.__timelines["{s["id"]}"] = tl;
  </script>
</template>
""", encoding="utf-8")

hosts = "".join(f'      <div id="{s["id"]}" data-composition-id="{s["id"]}" data-composition-src="compositions/{s["id"]}.html" '
                f'data-start="{s["start"]}" data-duration="{s["dur"]}" data-track-index="1" data-track-kind="graphics" '
                f'data-width="{W}" data-height="{H}"></div>\n' for s in scenes)

# ---- audio: voice, sound effects, ducked music
audio = "".join(f'      <audio id="vo-{s["line"]}" class="clip" src="assets/audio/{s["line"]}.wav" data-start="{r3(s["start"] + LEAD)}" '
                f'data-duration="{r3(s["vo_dur"])}" data-track-index="5" data-volume="1"></audio>\n' for s in scenes if s["line"])
if SPEC.get("sfx_dir"):
    sdir = EP / SPEC["sfx_dir"]; SFXDUR = {}
    for p in sdir.glob("*.mp3"):
        shutil.copy(p, A / "audio" / f"sfx_{p.name}"); SFXDUR[p.stem] = probe(p)
    gain = SPEC.get("sfx_gain", 2.0)
    for i, (s, nm, lt, vol) in enumerate(sorted(sfx_list, key=lambda x: x[0]["start"] + x[2])):
        if nm not in SFXDUR:
            print("missing sfx:", nm); continue
        audio += (f'      <audio id="sfx-{i:02d}-{nm}" class="clip" src="assets/audio/sfx_{nm}.mp3" data-start="{r3(s["start"] + lt)}" '
                  f'data-duration="{r3(min(1.0, SFXDUR[nm]))}" data-track-index="{(6, 7, 9)[i % 3]}" '
                  f'data-volume="{round(min(3.98, vol * gain), 2)}" data-fade-out="0.1"></audio>\n')
if SPEC.get("bgm"):
    bgm = EP / SPEC["bgm"]; blen = probe(bgm)
    bstart = r3(max(0.0, TOTAL - blen - 0.2))  # land the track's own ending on the end card
    ins, delays = [], []
    voiced = [s for s in scenes if s["line"]]
    for k, s in enumerate(voiced):
        ins += ["-i", str(A / "audio" / f'{s["line"]}.wav')]
        delays.append(f'[{k}:a]adelay={int((s["start"] + LEAD) * 1000)}:all=1[v{k}]')
    n = len(delays)
    fc = ";".join(delays) + ";" + "".join(f"[v{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0,apad=whole_dur={TOTAL}[bed];"
    fc += f"[{n}:a]aresample=24000,volume={SPEC.get('bgm_volume', 0.22)},adelay={int(bstart * 1000)}:all=1,apad=whole_dur={TOTAL}[m];"
    fc += f"[m][bed]sidechaincompress=threshold=0.015:ratio=8:attack=20:release=350:makeup=1[d];[d]atrim=0:{TOTAL},afade=t=out:st={r3(TOTAL - 1.2)}:d=1.2[o]"
    subprocess.run([FFM, "-v", "error", "-y", *ins, "-i", str(bgm), "-filter_complex", fc, "-map", "[o]", "-ac", "1",
                    str(A / "audio" / "bgm_ducked.wav")], check=True)
    audio += f'      <audio id="bgm" class="clip" src="assets/audio/bgm_ducked.wav" data-start="0" data-duration="{TOTAL}" data-track-index="8" data-volume="1"></audio>\n'

(ED / "index.html").write_text(f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: {C['cream']}; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
{hosts}{audio}    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""", encoding="utf-8")

# project files HyperFrames expects
pkg = {"name": "short", "private": True, "type": "module", "scripts": {k: f"npx --yes hyperframes@{HFV} {k if k != 'dev' else 'preview'}"
                                                                         for k in ("dev", "check", "render")}}
(ED / "package.json").write_text(json.dumps(pkg, indent=2), encoding="utf-8")
(ED / "meta.json").write_text(json.dumps({"id": "short", "name": "short"}), encoding="utf-8")
(ED / "hyperframes.json").write_text(json.dumps({"paths": {"blocks": "compositions", "assets": "assets"}}, indent=2), encoding="utf-8")
json.dump({"total": TOTAL, "scenes": [{k: v for k, v in s.items() if k != "spec"} for s in scenes]},
          open(ED / "timeline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("snapshot times (one per caption part):",
      ",".join(str(r3(s["start"] + p + 0.9)) for s in scenes for p in s["parts"]))
