"""BeatClock: turns "how far into the song are we" into beats and judgements.

The whole game asks this one object what time it is, so the music, the
enemies and the judging can never drift apart from each other.
"""
import time

import pygame
from pgzero import music

import settings


class BeatClock:
    def __init__(self, bpm=settings.BPM, offset=settings.AUDIO_OFFSET):
        self.bpm = bpm
        self.spb = 60.0 / bpm          # seconds per beat (0.5 s at 120 BPM)
        self.offset = offset
        self._start = None
        self._last_beat = -1

    # ---------- song control ----------
    def start(self, song=settings.SONG):
        music.play_once(song)
        self._start = time.perf_counter()
        self._last_beat = -1

    def stop(self):
        music.stop()
        self._start = None

    @property
    def running(self):
        return self._start is not None

    # ---------- time ----------
    def song_time(self, at=None):
        """Seconds into the song as heard, at real time `at` (default: now)."""
        if self._start is None:
            return 0.0
        now = time.perf_counter() if at is None else at
        return now - self._start - self.offset

    def resync(self):
        """perf_counter is smooth, the mixer knows where the song really is.
        If they drift apart by more than 40 ms, trust the mixer."""
        pos = pygame.mixer.music.get_pos()
        if self._start is None or pos < 0:
            return
        raw = time.perf_counter() - self._start
        if abs(raw - pos / 1000.0) > 0.04:
            self._start = time.perf_counter() - pos / 1000.0

    def beat_number(self, t=None):
        t = self.song_time() if t is None else t
        return int(t // self.spb)

    def phase(self, t=None):
        """0.0 right on a beat, rising to 1.0 just before the next one."""
        t = self.song_time() if t is None else t
        return (t % self.spb) / self.spb

    def new_beat(self):
        """True exactly once per beat; call every frame from update()."""
        b = self.beat_number()
        if self.song_time() >= 0 and b != self._last_beat:
            self._last_beat = b
            return True
        return False

    # ---------- judging ----------
    def judge(self, at=None):
        """Grade an input made at real time `at`.

        Returns (tier, error): error is signed seconds, negative = early.
        Same 6-line idea as the slide, plus the sign so we can calibrate.
        """
        t = self.song_time(at)
        nearest = round(t / self.spb) * self.spb
        error = t - nearest
        for name, window in settings.TIERS:
            if abs(error) <= window:
                return name, error
        return "MISS", error
