"""Shared helpers: load config.json (repo root) and find ffmpeg."""
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def config():
    p = ROOT / "config.json"
    if not p.exists():
        p = ROOT / "config.example.json"
        print("note: config.json not found, using config.example.json")
    return json.loads(p.read_text(encoding="utf-8"))


def ffmpeg(cfg=None):
    """Return (ffmpeg, ffprobe) paths: config ffmpeg_bin first, then PATH."""
    cfg = cfg or config()
    b = cfg.get("ffmpeg_bin") or ""
    if b:
        exe = ".exe" if (Path(b) / "ffmpeg.exe").exists() else ""
        return str(Path(b) / f"ffmpeg{exe}"), str(Path(b) / f"ffprobe{exe}")
    ff, fp = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ff or not fp:
        raise SystemExit("ffmpeg/ffprobe not found: install it or set ffmpeg_bin in config.json")
    return ff, fp


def font_path(cfg=None):
    cfg = cfg or config()
    p = Path(cfg.get("font_file", "fonts/Jua-Regular.ttf"))
    p = p if p.is_absolute() else ROOT / p
    if not p.exists():
        raise SystemExit(f"font not found: {p} (see fonts/README.md)")
    return p
