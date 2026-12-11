"""Turn a song into the game's three music layers and find where its beats fall.

    python tools/import_music.py art_src/hard_battle_2.ogg 140

The song is split by frequency: lows (always on), mids (return at streak 5) and highs
(return at streak 12). Together they add back up to the full song, so playing well
"un-muffles" the music. The first-beat offset is found by matching an onset envelope
against a beat grid at the given BPM, and written into settings.py.
"""
import os
import re
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 22050


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def first_beat(x, bpm):
    hop = 256
    frames = len(x) // hop
    energy = np.array([np.sum(x[i * hop:(i + 1) * hop] ** 2) for i in range(frames)])
    onset = np.maximum(0, np.diff(np.log1p(energy * 1000), prepend=0))
    spb = 60 / bpm
    best, best_score = 0.0, -1
    for phase in np.arange(0, spb, 0.005):
        idx = ((phase + np.arange(0, len(x) / SR - spb, spb)) * SR / hop).astype(int)
        idx = idx[idx < len(onset)]
        score = onset[idx].sum()
        if score > best_score:
            best, best_score = phase, score
    return round(float(best), 3)


def main(path, bpm):
    out = os.path.join(ROOT, "sounds")
    bands = {"stem_drums": "lowpass=f=300", "stem_bass": "highpass=f=300,lowpass=f=2500",
             "stem_lead": "highpass=f=2500"}
    for name, flt in bands.items():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-af", flt, "-ac", "2", "-c:a", "libvorbis",
                        "-q:a", "5", os.path.join(out, f"{name}.ogg")], check=True)
    fb = first_beat(decode(path), bpm)
    p = os.path.join(ROOT, "settings.py")
    s = open(p).read()
    s = re.sub(r"BPM = \d+", f"BPM = {bpm}", s, count=1)
    s = re.sub(r"FIRST_BEAT = [\d.]+", f"FIRST_BEAT = {fb}", s, count=1)
    open(p, "w").write(s)
    print(f"layers written, BPM {bpm}, first beat at {fb} s")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
