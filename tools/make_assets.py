"""Generate OFFBEAT's placeholder assets so the repo needs no downloaded files.

Run once from the project root:
    python tools/make_assets.py

Creates:
    images/nova.png          placeholder fighter sprite
    music/offbeat.ogg        2-minute 120 BPM test track (first kick lands exactly at 0.0 s)
    sounds/*.wav             perfect / good / miss / jump effects

Needs: pygame, numpy, and ffmpeg on PATH (only to turn the WAV into OGG,
because Pygame Zero's music player reads .ogg/.mp3, not .wav).
"""
import os
import shutil
import subprocess
import sys
import wave

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 44100
BPM = 120
SONG_SECONDS = 120


def path(*parts):
    p = os.path.join(ROOT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def write_wav(filename, samples):
    samples = np.clip(samples, -1.0, 1.0)
    data = (samples * 32767).astype(np.int16)
    with wave.open(filename, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def env(n, decay):
    t = np.arange(n) / SR
    return np.exp(-t * decay)


# ---------- drums and bass ----------
def kick():
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    freq = 45 + 85 * np.exp(-t * 30)          # pitch drops 130 Hz -> 45 Hz
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase) * env(n, 14)


def snare(rng):
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    noise = rng.uniform(-1, 1, n) * env(n, 22)
    body = np.sin(2 * np.pi * 190 * t) * env(n, 30)
    return 0.55 * noise + 0.35 * body


def hat(rng):
    n = int(0.05 * SR)
    noise = rng.uniform(-1, 1, n)
    noise = noise - np.concatenate(([0], noise[:-1]))   # crude high-pass
    return 0.25 * noise * env(n, 70)


def bass_note(freq, length):
    n = int(length * SR)
    t = np.arange(n) / SR
    wave_ = np.sign(np.sin(2 * np.pi * freq * t)) * 0.6 + np.sin(2 * np.pi * freq * t) * 0.4
    fade = np.minimum(1, (n - np.arange(n)) / (0.01 * SR))
    return wave_ * env(n, 6) * fade


def add(track, clip, at_seconds, gain=1.0):
    i = int(round(at_seconds * SR))
    if i >= len(track):
        return
    j = min(len(track), i + len(clip))
    track[i:j] += clip[: j - i] * gain


def make_song():
    rng = np.random.default_rng(7)
    spb = 60 / BPM
    track = np.zeros(SONG_SECONDS * SR)
    k, s, h = kick(), snare(rng), hat(rng)
    roots = [55.0, 55.0, 43.65, 49.0]          # A, A, F, G (low octave)
    total_beats = int(SONG_SECONDS / spb)

    for b in range(total_beats):
        t = b * spb
        add(track, k, t, 0.9)                   # kick on EVERY beat = the grid you play to
        if b >= 8:                              # first 8 beats: kick only, to learn the beat
            add(track, h, t + spb / 2, 0.8)     # off-beat hats
            if b % 4 in (1, 3):
                add(track, s, t, 0.7)           # snare on 2 and 4
            root = roots[(b // 4) % 4]
            add(track, bass_note(root, spb / 2 * 0.9), t, 0.28)
            add(track, bass_note(root * 2, spb / 2 * 0.9), t + spb / 2, 0.18)

    track /= np.max(np.abs(track)) * 1.1
    wav_path = path("tools", "_offbeat_tmp.wav")
    write_wav(wav_path, track)

    ogg_path = path("music", "offbeat.ogg")
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found: install it, or convert tools/_offbeat_tmp.wav to music/offbeat.ogg yourself.")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path,
                    "-c:a", "libvorbis", "-q:a", "5", ogg_path], check=True)
    os.remove(wav_path)
    print("wrote", ogg_path)


# ---------- sound effects ----------
def tone(freqs, length, decay):
    n = int(length * SR)
    t = np.arange(n) / SR
    out = sum(np.sin(2 * np.pi * f * t) for f in freqs) / len(freqs)
    return out * env(n, decay)


def make_sounds():
    rng = np.random.default_rng(3)
    write_wav(path("sounds", "perfect.wav"), 0.6 * tone([880, 1320, 1760], 0.25, 12))
    write_wav(path("sounds", "good.wav"), 0.5 * tone([660, 990], 0.18, 16))
    n = int(0.2 * SR)
    buzz = np.sign(np.sin(2 * np.pi * 95 * np.arange(n) / SR)) * 0.5 + rng.uniform(-0.3, 0.3, n)
    write_wav(path("sounds", "miss.wav"), 0.4 * buzz * env(n, 14))
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    chirp = np.sin(2 * np.pi * np.cumsum(300 + 900 * t / 0.09) / SR)
    write_wav(path("sounds", "jump.wav"), 0.35 * chirp * env(n, 25))
    print("wrote sounds/*.wav")


# ---------- sprites ----------
def make_images():
    pygame.init()
    surf = pygame.Surface((40, 60), pygame.SRCALPHA)
    pink, cyan, skin, dark = (255, 79, 216), (80, 230, 255), (230, 170, 130), (30, 20, 50)
    pygame.draw.rect(surf, dark, (12, 44, 7, 16), border_radius=3)       # legs
    pygame.draw.rect(surf, dark, (21, 44, 7, 16), border_radius=3)
    pygame.draw.rect(surf, pink, (9, 20, 22, 26), border_radius=6)       # torso
    pygame.draw.rect(surf, skin, (2, 22, 8, 16), border_radius=4)        # arms
    pygame.draw.rect(surf, skin, (30, 22, 8, 16), border_radius=4)
    pygame.draw.circle(surf, skin, (20, 11), 10)                         # head
    pygame.draw.rect(surf, cyan, (10, 5, 20, 4))                         # headband
    pygame.draw.circle(surf, dark, (24, 11), 2)                          # eye (facing right)
    pygame.image.save(surf, path("images", "nova.png"))
    print("wrote images/nova.png")


if __name__ == "__main__":
    make_images()
    make_sounds()
    make_song()
