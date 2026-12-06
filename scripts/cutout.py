"""Cut out stickers/characters (rembg, BiRefNet) -> RGBA PNG cropped to content + a check image.

usage: python cutout.py <out_dir> <img1> [<img2> ...]
Never write into the folder the inputs come from with the same names: outputs keep the input file name.
"""
import sys
from pathlib import Path
from PIL import Image
from rembg import new_session, remove
from common import config

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
sess = new_session(config().get("rembg_model", "birefnet-general"))
for p in map(Path, sys.argv[2:]):
    if p.resolve().parent == out.resolve():
        raise SystemExit(f"refusing to overwrite the source: {p} (use another out_dir)")
    rgba = remove(Image.open(p).convert("RGB"), session=sess)
    rgba = rgba.crop(rgba.getbbox())
    rgba.save(out / f"{p.stem}.png")
    w, h = rgba.size
    check = Image.new("RGB", (w * 2 + 30, h + 20), (255, 255, 255))
    dark = Image.new("RGB", (w, h), (30, 30, 30)); dark.paste(rgba, (0, 0), rgba)
    tile = Image.new("RGB", (w, h), (255, 255, 255))
    for y in range(0, h, 24):
        for x in range(0, w, 24):
            if (x // 24 + y // 24) % 2:
                tile.paste((200, 60, 200), (x, y, x + 24, y + 24))
    tile.paste(rgba, (0, 0), rgba)
    check.paste(dark, (10, 10)); check.paste(tile, (w + 20, 10))
    check.save(out / f"_check_{p.stem}.jpg", quality=90)
    print("cut", p.stem, rgba.size, flush=True)
