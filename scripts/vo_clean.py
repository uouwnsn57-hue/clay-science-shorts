"""Clean Gemini TTS takes: drop the start click and the static burst some takes end with, fade, normalize.

usage: python vo_clean.py <src_dir> <dst_dir>
"""
import glob, os, sys
import numpy as np
import soundfile as sf

SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)
for f in sorted(glob.glob(os.path.join(SRC, "*.wav"))):
    x, sr = sf.read(f)
    n = int(sr * 0.02)
    jump = np.array([np.abs(np.diff(x[i:i + n])).max() for i in range(0, len(x) - n, n)])
    tail0 = max(0, len(jump) - int(0.6 / 0.02))
    bad = [i for i in range(tail0, len(jump)) if jump[i] > 0.9]          # sample-to-sample jumps = burst
    end = (bad[0] * n - int(sr * 0.03)) if bad else len(x)
    y = x[int(sr * 0.03):end].copy()                                       # skip the first 30 ms (click)
    fi, fo = int(sr * 0.01), int(sr * 0.06)
    y[:fi] *= np.linspace(0, 1, fi); y[-fo:] *= np.linspace(1, 0, fo)
    y *= 0.89 / max(1e-6, np.abs(y).max())
    sf.write(os.path.join(DST, os.path.basename(f)), y, sr, subtype="PCM_16")
    print(os.path.basename(f), f"{len(x) / sr:.2f}s -> {len(y) / sr:.2f}s", "burst" if bad else "")
