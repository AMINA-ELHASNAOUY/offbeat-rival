"""Generate every OFFBEAT asset, so the repo needs no downloaded files.

Run once from the project root:
    python tools/make_assets.py

Creates:
    images/   fighter, 4 Glitches (+ white "_flash" frames), floating platform
    sounds/   stem_drums / stem_bass / stem_lead .ogg: the 2-minute 120 BPM song,
              split into 3 layers that the game fades in and out with your combo
    sounds/   note_0..7 (kill melody), shoot, perfect, good, miss, jump, hurt, kill, flex, spawn

Needs: pygame, numpy, and ffmpeg on PATH (to encode the long stems as .ogg).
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
SPB = 60 / BPM
SONG_SECONDS = 120
rng = np.random.default_rng(7)


def path(*parts):
    p = os.path.join(ROOT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def write_wav(filename, samples):
    data = (np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(filename, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def write_ogg(name, samples):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found: install it (brew install ffmpeg) and run again.")
    tmp = path("tools", f"_{name}.wav")
    write_wav(tmp, samples)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp,
                    "-c:a", "libvorbis", "-q:a", "4", path("sounds", f"{name}.ogg")], check=True)
    os.remove(tmp)
    print("wrote sounds/%s.ogg" % name)


def env(n, decay):
    return np.exp(-np.arange(n) / SR * decay)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


# ---------------- instruments ----------------
def kick():
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    freq = 45 + 85 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * env(n, 14)


def snare():
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    return 0.55 * rng.uniform(-1, 1, n) * env(n, 22) + 0.35 * np.sin(2 * np.pi * 190 * t) * env(n, 30)


def hat(length=0.05):
    n = int(length * SR)
    noise = rng.uniform(-1, 1, n)
    noise = noise - np.concatenate(([0], noise[:-1]))
    return 0.25 * noise * env(n, 70)


def bass(freq, length):
    n = int(length * SR)
    t = np.arange(n) / SR
    w = np.sign(np.sin(2 * np.pi * freq * t)) * 0.6 + np.sin(2 * np.pi * freq * t) * 0.4
    fade = np.minimum(1, (n - np.arange(n)) / (0.01 * SR))
    return w * env(n, 6) * fade


def pluck(freq, length, bright=1.0):
    n = int(length * SR)
    t = np.arange(n) / SR
    w = np.sin(2 * np.pi * freq * t) + 0.5 * bright * np.sin(2 * np.pi * 2 * freq * t) \
        + 0.25 * bright * np.sin(2 * np.pi * 3 * freq * t)
    attack = np.minimum(1, np.arange(n) / (0.004 * SR))
    return w / 1.75 * env(n, 9) * attack


def add(track, clip, at, gain=1.0):
    i = int(round(at * SR))
    if i >= len(track):
        return
    j = min(len(track), i + len(clip))
    track[i:j] += clip[: j - i] * gain


# Chords, 1 bar each: Am, F, C, G (MIDI note numbers)
CHORDS = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
BASS_ROOTS = [45, 41, 36, 43]


def section(t):
    """Matches settings.SECTIONS so the music and the spawns tell the same story."""
    for start, name in ((90, "drop"), (80, "build"), (65, "bridge"), (45, "verse2"),
                        (30, "chorus"), (10, "verse1"), (0, "intro")):
        if t >= start:
            return name


def make_stems():
    n = SONG_SECONDS * SR
    drums, bass_t, lead = np.zeros(n), np.zeros(n), np.zeros(n)
    k, s = kick(), snare()
    beats = int(SONG_SECONDS / SPB)
    for b in range(beats):
        t = b * SPB
        sec = section(t)
        bar = b // 4
        chord = CHORDS[bar % 4]
        root = BASS_ROOTS[bar % 4]

        # ---- drums: the beat never leaves you ----
        add(drums, k, t, 0.9)
        if sec != "intro":
            add(drums, hat(), t + SPB / 2, 0.8)
            if b % 4 in (1, 3):
                add(drums, s, t, 0.7)
        if sec in ("build", "drop"):
            add(drums, hat(0.03), t + SPB / 4, 0.5)
            add(drums, hat(0.03), t + 3 * SPB / 4, 0.5)
        if sec == "build" and b % 4 == 3:             # snare roll into the next bar
            for i in range(4):
                add(drums, s, t + i * SPB / 4, 0.3 + 0.1 * i)

        # ---- bass: comes back at combo 10 ----
        if sec != "intro":
            add(bass_t, bass(midi(root), SPB / 2 * 0.9), t, 0.30)
            add(bass_t, bass(midi(root + 12), SPB / 2 * 0.9), t + SPB / 2, 0.20)

        # ---- lead: arpeggio, comes back at combo 25 ----
        if sec != "intro":
            pattern = (0, 1, 2, 1) if sec in ("verse1", "verse2", "bridge") else (0, 1, 2, 3)
            for i, p in enumerate(pattern):
                note = chord[p % 3] + 12 + (12 if p == 3 else 0)
                add(lead, pluck(midi(note), SPB / 4 * 1.6, 1.3 if sec == "drop" else 1.0),
                    t + i * SPB / 4, 0.22)

    peak = max(np.max(np.abs(drums + bass_t + lead)), 1e-6) * 1.05
    write_ogg("stem_drums", drums / peak)
    write_ogg("stem_bass", bass_t / peak)
    write_ogg("stem_lead", lead / peak)


# ---------------- sound effects ----------------
def tone(freqs, length, decay):
    t = np.arange(int(length * SR)) / SR
    return sum(np.sin(2 * np.pi * f * t) for f in freqs) / len(freqs) * env(len(t), decay)


def make_sfx():
    # kill melody: A minor pentatonic, two octaves; chained kills climb it
    for i, m in enumerate([69, 72, 74, 76, 79, 81, 84, 86]):
        write_wav(path("sounds", f"note_{i}.wav"), 0.55 * pluck(midi(m), 0.45, 1.2))
    write_wav(path("sounds", "perfect.wav"), 0.45 * tone([880, 1320, 1760], 0.2, 14))
    write_wav(path("sounds", "good.wav"), 0.35 * tone([660, 990], 0.15, 18))
    n = int(0.2 * SR)
    buzz = np.sign(np.sin(2 * np.pi * 95 * np.arange(n) / SR)) * 0.5 + rng.uniform(-0.3, 0.3, n)
    write_wav(path("sounds", "miss.wav"), 0.35 * buzz * env(n, 14))
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    write_wav(path("sounds", "jump.wav"),
              0.3 * np.sin(2 * np.pi * np.cumsum(300 + 900 * t / 0.09) / SR) * env(n, 25))
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    write_wav(path("sounds", "shoot.wav"),
              0.25 * np.sign(np.sin(2 * np.pi * np.cumsum(1400 - 900 * t / 0.08) / SR)) * env(n, 35))
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    write_wav(path("sounds", "hurt.wav"),
              0.5 * (np.sin(2 * np.pi * np.cumsum(400 - 300 * t / 0.25) / SR) + rng.uniform(-0.4, 0.4, n)) * env(n, 10))
    n = int(0.3 * SR)
    write_wav(path("sounds", "kill.wav"), 0.5 * rng.uniform(-1, 1, n) * env(n, 16))
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    riser = sum(np.sin(2 * np.pi * np.cumsum(midi(m) * (1 + t)) / SR) for m in (57, 64, 69, 76)) / 4
    write_wav(path("sounds", "flex.wav"), 0.5 * riser * np.minimum(1, (n - np.arange(n)) / (0.1 * SR)))
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    write_wav(path("sounds", "spawn.wav"),
              0.25 * np.sin(2 * np.pi * np.cumsum(200 + 1200 * t / 0.3) / SR) * np.minimum(1, (n - np.arange(n)) / (0.05 * SR)))
    print("wrote sounds/*.wav")


# ---------------- sprites ----------------
def save(surf, name):
    pygame.image.save(surf, path("images", f"{name}.png"))
    flash = surf.copy()
    flash.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)   # white silhouette, same alpha
    pygame.image.save(flash, path("images", f"{name}_flash.png"))


def eye(surf, x, y, r=4):
    pygame.draw.circle(surf, (255, 255, 255), (x, y), r)
    pygame.draw.circle(surf, (20, 10, 30), (x, y), r // 2)


def make_images():
    pygame.init()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import sprites
    for name, img in sprites.fighter_images():
        pygame.image.save(img, path("images", f"{name}.png"))
    for name, img in sprites.glitch_images().items():
        pygame.image.save(img, path("images", f"{name}.png"))
        pygame.image.save(sprites.flash(img), path("images", f"{name}_flash.png"))
    s = pygame.Surface((180, 14), pygame.SRCALPHA)                # PLATFORM
    pygame.draw.rect(s, (60, 25, 100), (0, 0, 180, 14), border_radius=4)
    pygame.draw.line(s, (80, 230, 255), (4, 1), (175, 1), 2)
    pygame.image.save(s, path("images", "platform.png"))
    print("wrote images/*.png")


def make_brawl_sfx():
    """Hit sounds for the brawler: punch, kick, crit, counter, specials, boss."""
    def thump(freq, length, decay, noise, gain):
        n = int(length * SR)
        t = np.arange(n) / SR
        body = np.sin(2 * np.pi * np.cumsum(freq * (1 + 2 * np.exp(-t * 40))) / SR)
        return gain * (body * (1 - noise) + rng.uniform(-1, 1, n) * noise) * env(n, decay)

    write_wav(path("sounds", "punch.wav"), thump(140, 0.12, 30, 0.45, 0.7))
    write_wav(path("sounds", "kick_hit.wav"), thump(90, 0.18, 22, 0.35, 0.8))
    write_wav(path("sounds", "whiff.wav"), 0.2 * hat(0.08) * 3)
    crit = thump(110, 0.25, 14, 0.4, 0.7)
    crit[: int(0.2 * SR)] += 0.3 * tone([1320, 1760], 0.2, 14)
    write_wav(path("sounds", "crit.wav"), crit)
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    clang = sum(np.sin(2 * np.pi * f * t) for f in (523, 784, 1046, 1568)) / 4 * env(n, 7)
    write_wav(path("sounds", "counter.wav"), 0.6 * clang + thump(80, 0.5, 10, 0.3, 0.5))
    write_wav(path("sounds", "slam.wav"), thump(50, 0.7, 6, 0.5, 0.9))
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    write_wav(path("sounds", "special.wav"),
              0.5 * np.sin(2 * np.pi * np.cumsum(300 + 1500 * t / 0.4) / SR) * env(n, 5) + thump(120, 0.4, 12, 0.3, 0.4))
    write_wav(path("sounds", "windup.wav"), 0.25 * tone([220, 233], 0.25, 8))
    write_wav(path("sounds", "reflect.wav"), 0.5 * tone([1760, 2637], 0.25, 12))
    write_wav(path("sounds", "select.wav"), 0.4 * tone([660, 990, 1320], 0.3, 10))
    write_wav(path("sounds", "boss_roar.wav"), thump(45, 1.2, 3, 0.6, 0.9))
    print("wrote brawl sounds")


if __name__ == "__main__":
    make_images()
    make_sfx()
    make_brawl_sfx()
    if "--no-music" not in sys.argv:
        make_stems()
