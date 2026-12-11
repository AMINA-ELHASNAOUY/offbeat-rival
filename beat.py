"""BeatClock: turns "how far into the song are we" into beats and judgements.

The whole game asks this one object what time it is, so the music, the
Glitches and the judging can never drift apart from each other.
"""
import time

import settings


class BeatClock:
    def __init__(self, bpm=settings.BPM, offset=settings.AUDIO_OFFSET):
        self.bpm = bpm
        self.spb = 60.0 / bpm          # seconds per beat (0.5 s at 120 BPM)
        self.offset = offset
        self._start = None
        self._last_beat = -1

    def start(self):
        """Call in the same frame the song starts playing."""
        self._start = time.perf_counter()
        self._last_beat = -1

    def stop(self):
        self._start = None

    @staticmethod
    def now():
        """Real time, the same clock key presses are stamped with."""
        return time.perf_counter()

    # ---------- time ----------
    def song_time(self, at=None):
        """Seconds into the song as heard, at real time `at` (default: now)."""
        if self._start is None:
            return 0.0
        now = time.perf_counter() if at is None else at
        return now - self._start - self.offset - settings.FIRST_BEAT

    def beat_number(self, t=None):
        t = self.song_time() if t is None else t
        return int(t // self.spb)

    def phase(self, t=None):
        """0.0 right on a beat, rising to 1.0 just before the next one."""
        t = self.song_time() if t is None else t
        return (t % self.spb) / self.spb

    def new_beats(self):
        """Beat numbers that started since the last call (usually 0 or 1 of them).
        Returning a list means a slow frame never skips a beat."""
        if self._start is None or self.song_time() < 0:
            return []
        now = self.beat_number()
        fresh = list(range(self._last_beat + 1, now + 1))
        self._last_beat = now
        return fresh

    def next_grid(self, division=2):
        """Song time of the next 1/division beat (2 = eighth notes); used to quantise kill notes."""
        step = self.spb / division
        t = self.song_time()
        return (int(t // step) + 1) * step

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
