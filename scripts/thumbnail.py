"""Vertical thumbnail (1080x1920) from a thumbnail.json description.

usage: python thumbnail.py <episode_dir>   -> <episode_dir>/thumbnail_9x16.jpg
thumbnail.json:
{
  "bg": "assets/picked/scene_desk.png",
  "shift": 40,                       # push the scene down (px) so the title clears faces; the gap is mirrored
  "shade": 150,                      # darkening at the top (0-255) so the text pops
  "lines": [ {"text": "밤샌 다음 날", "y": 270, "size": 145, "color": "#fffaf2"},
             {"text": "낮잠?", "y": 450, "size": 175, "color": "#78aaff", "dx": -230} ],
  "stickers": [ {"img": "assets/cut/prop_pillow.png", "x": 60, "y": 700, "w": 220} ],
  "tag": {"text": "30시간 밤샘 실험", "x": 330, "y": 640, "color": "#ff6f91"}
}
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from common import config, font_path

EP = Path(sys.argv[1]).resolve()
T = json.loads((EP / "thumbnail.json").read_text(encoding="utf-8"))
FONT = str(font_path(config()))
INK = (58, 42, 34)
hexrgb = lambda h: tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))

src = Image.open(EP / T["bg"]).convert("RGB")
sw = round(src.width * 1920 / src.height)
bg = src.resize((max(1080, sw), 1920), Image.LANCZOS)
x0 = (bg.width - 1080) // 2; bg = bg.crop((x0, 0, x0 + 1080, 1920))
SH = T.get("shift", 0)
if SH:
    top = bg.crop((0, 0, 1080, SH)).transpose(Image.FLIP_TOP_BOTTOM)
    s = Image.new("RGB", (1080, 1920)); s.paste(bg, (0, SH)); s.paste(top, (0, 0)); bg = s
shade = Image.new("L", bg.size, 0); sd = ImageDraw.Draw(shade)
for y in range(950):
    sd.line([(0, y), (1080, y)], fill=int(T.get("shade", 150) * (1 - y / 950) ** 1.4))
bg = Image.composite(Image.new("RGB", bg.size, (20, 22, 40)), bg, shade)


def soft_shadow(im, op=0.35, r=10, pad=40):
    s = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    a = Image.new("L", s.size, 0); a.paste(im.getchannel("A").point(lambda v: int(v * op)), (pad, pad)); s.putalpha(a)
    return s.filter(ImageFilter.GaussianBlur(r)), pad   # padded first, so the blur has no hard edge


def clean(im):  # drop leftover background haze from the cut-out
    a = im.getchannel("A").point(lambda v: 0 if v < 60 else min(255, int((v - 60) * 255 / 160))); im.putalpha(a); return im


for st in T.get("stickers", []):
    im = clean(Image.open(EP / st["img"]).convert("RGBA")); im.thumbnail((st["w"], st["w"] * 2), Image.LANCZOS)
    s2, pd = soft_shadow(im); bg.paste(s2, (st["x"] + 10 - pd, st["y"] + 20 - pd), s2); bg.paste(im, (st["x"], st["y"]), im)

d = ImageDraw.Draw(bg)
for ln in T.get("lines", []):
    f = ImageFont.truetype(FONT, ln.get("size", 145))
    w = d.textlength(ln["text"], font=f)
    d.text(((1080 - w) / 2 + ln.get("dx", 0), ln["y"]), ln["text"], font=f, fill=hexrgb(ln.get("color", "#fffaf2")),
           stroke_width=ln.get("stroke", 14), stroke_fill=INK)
if T.get("tag"):
    tg = T["tag"]; f = ImageFont.truetype(FONT, 46); tw = d.textlength(tg["text"], font=f)
    d.rounded_rectangle((tg["x"], tg["y"], tg["x"] + tw + 60, tg["y"] + 80), 40, fill=hexrgb(tg.get("color", "#ff6f91")))
    d.text((tg["x"] + 30, tg["y"] + 10), tg["text"], font=f, fill="white")
bg.save(EP / "thumbnail_9x16.jpg", quality=93)
print("saved", EP / "thumbnail_9x16.jpg")
