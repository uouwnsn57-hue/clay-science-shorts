"""Generate clay image candidates from an assets.json spec via ComfyUI (Z-Image Turbo).

usage: python gen_assets.py <episode_dir> [names or kinds ...]
  reads  <episode_dir>/assets.json
  writes <episode_dir>/assets/candidates/<name>_<n>.png and assets/sheet_<...>.jpg

assets.json:
{
  "style": "warm 3D clay animation style, handmade clay miniature, soft cinematic lighting, cute and friendly",
  "notext": "no text, no letters, no numbers, no logo, no brand",
  "characters": {"HERO": "a cute clay young person ..."},     # {HERO} in prompts is replaced
  "items": [
    {"name": "scene_desk", "kind": "scene",   "prompt": "{HERO} sits at a desk ...", "seeds": [11, 22, 33, 44]},
    {"name": "prop_clock", "kind": "sticker", "prompt": "a round mint alarm clock", "seeds": [5, 7]},
    {"name": "brain_sleepy", "kind": "variant", "base": "refs/brain.png", "denoise": 0.8,
     "prompt": "{BRAIN} The character is very sleepy ...", "seeds": [3, 9, 15]}
  ]
}
"""
import json, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw
from comfy import run, g_zimage, g_img2img, INP

ep = Path(sys.argv[1]).resolve()
only = set(sys.argv[2:])
spec = json.loads((ep / "assets.json").read_text(encoding="utf-8"))
style, notext = spec.get("style", ""), spec.get("notext", "no text, no letters, no numbers, no logo")
chars = spec.get("characters", {})
out = ep / "assets" / "candidates"; out.mkdir(parents=True, exist_ok=True)

SIZES = {"scene": (768, 1344), "sticker": (1024, 1024), "variant": (768, 1024)}
TAIL = {"scene": "Vertical composition, empty plain space at the top.",
        "sticker": "Single object only, centered, plain very light gray background, nothing else.",
        "variant": "Single character only, full body, centered, plain very light gray background."}


def fill(p):
    for k, v in chars.items():
        p = p.replace("{" + k + "}", v)
    return p


done = []
for it in spec["items"]:
    name, kind = it["name"], it.get("kind", "sticker")
    if only and name not in only and kind not in only:
        continue
    w, h = it.get("size", SIZES[kind])
    prompt = f'{fill(it["prompt"])} {TAIL[kind]} {style}. {notext}.'
    seeds = it.get("seeds", [5, 7])
    if kind == "variant":
        base = ep / it["base"]
        shutil.copy(base, INP / f"_base_{base.name}")
    for i, seed in enumerate(seeds, 1):
        g = (g_img2img(prompt, f"_base_{Path(it['base']).name}", seed, w, h, f"{name}_{i}", it.get("denoise", 0.8))
             if kind == "variant" else g_zimage(prompt, seed, w, h, f"{name}_{i}"))
        files, sec = run(g)
        shutil.copy(files[0], out / f"{name}_{i}.png")
        print(name, i, f"{sec:.0f}s", flush=True)
    done.append((name, len(seeds)))

# contact sheet to pick from
if done:
    tw, th = 220, 300
    cols = max(n for _, n in done)
    sheet = Image.new("RGB", (200 + (tw + 8) * cols, (th + 14) * len(done) + 10), "white")
    d = ImageDraw.Draw(sheet)
    for r, (name, n) in enumerate(done):
        y = 10 + r * (th + 14)
        d.text((8, y + th // 2), name, fill="black")
        for c in range(n):
            im = Image.open(out / f"{name}_{c + 1}.png"); im.thumbnail((tw, th))
            x = 200 + c * (tw + 8); sheet.paste(im, (x, y)); d.text((x + 4, y + 2), str(c + 1), fill="black")
    tag = "_".join(sorted(only)) or "all"
    sheet.save(ep / "assets" / f"sheet_{tag}.jpg", quality=86)
    print("sheet:", ep / "assets" / f"sheet_{tag}.jpg")
