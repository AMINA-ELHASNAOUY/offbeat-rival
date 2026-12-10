"""The Beat Lock: a puzzle you solve with rhythm, backstage between fights.

The speaker plays a pattern over 8 beats (LISTEN). Then you play it back on the next
8 beats (YOUR TURN) by pressing J on exactly those notes. Every note right and no
extra presses = the lock opens. Patterns get longer and syncopated each fight.
"""
import random

import settings


class BeatLock:
    SLOTS_PER_BEAT = 2        # eighth notes

    def __init__(self, level, clock, rng=None):
        beats, hits, reward = settings.LOCKS[min(level, len(settings.LOCKS) - 1)]
        self.clock = clock
        self.beats = beats
        self.slots = beats * self.SLOTS_PER_BEAT
        self.reward = reward
        rng = rng or random.Random()
        # level 0 uses only on-beat notes; later levels add off-beat (syncopated) notes
        pool = list(range(0, self.slots, 2)) if level == 0 else list(range(self.slots))
        pool = [s for s in pool if s < self.slots - 1]
        self.pattern = sorted(rng.sample(pool, hits))
        if 0 not in self.pattern and level == 0:
            self.pattern[0] = 0
            self.pattern = sorted(set(self.pattern))
        self.tries = settings.LOCK_TRIES
        self.state = "ready"          # ready -> listen -> repeat -> solved / failed
        self.start = 0.0
        self.hit = set()
        self.mistakes = []            # slot indexes pressed wrongly
        self.played = set()

    @property
    def slot_len(self):
        return self.clock.spb / self.SLOTS_PER_BEAT

    def begin(self):
        """Starts listening at the next bar line, so the pattern lines up with the music."""
        bar = self.clock.spb * 4
        t = self.clock.song_time()
        self.start = (int(t // bar) + 1) * bar
        self.state = "listen"
        self.hit, self.mistakes, self.played = set(), [], set()

    def position(self):
        """(phase, slot) where phase is listen / repeat, slot is the current eighth note."""
        t = self.clock.song_time() - self.start
        if t < 0:
            return "countdown", -1
        slot = int(t / self.slot_len)
        if slot < self.slots:
            return "listen", slot
        if slot < 2 * self.slots:
            return "repeat", slot - self.slots
        return "done", -1

    def update(self, game):
        if self.state not in ("listen", "repeat"):
            return
        phase, slot = self.position()
        if phase == "listen" and slot in self.pattern and slot not in self.played:
            self.played.add(slot)
            game.play(f"note_{self.pattern.index(slot) % 8}", 0.9)
        if phase == "repeat":
            self.state = "repeat"
        if phase == "done":
            self.finish(game)

    def press(self, at, game):
        if self.state not in ("listen", "repeat"):
            return
        t = self.clock.song_time(at) - self.start - self.beats * self.clock.spb
        if t < -settings.LOCK_WINDOW:
            return                                   # still listening: ignore
        slot = round(t / self.slot_len)
        error = t - slot * self.slot_len
        ok = slot in self.pattern and slot not in self.hit and abs(error) <= settings.LOCK_WINDOW
        if ok:
            self.hit.add(slot)
            game.play(f"note_{self.pattern.index(slot) % 8}", 1.0)
        else:
            self.mistakes.append(max(0, min(self.slots - 1, slot)))
            game.play("miss", 0.6)

    def finish(self, game):
        if len(self.hit) == len(self.pattern) and not self.mistakes:
            self.state = "solved"
            game.play("counter")
        else:
            self.tries -= 1
            self.state = "failed" if self.tries <= 0 else "ready"
            game.play("hurt", 0.6)
