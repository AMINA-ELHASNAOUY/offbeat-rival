"""Headless match runner: the real game rules, no window, as fast as the CPU allows.

Used to train the AI's style classifier and to test the game. Scripted players here
imitate the six play styles the rival learns to recognise.
"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.display.init()
if pygame.display.get_surface() is None:      # don't replace a real game window
    pygame.display.set_mode((8, 8))
from pgzero import loaders  # noqa: E402

loaders.set_root(os.path.join(ROOT, "main.py"))

import settings  # noqa: E402
from fighter import Fighter, Intent  # noqa: E402
from match import Match  # noqa: E402


class SimClock:
    """A beat clock driven by the simulation's tick counter instead of real time."""

    def __init__(self):
        self.t = 0.0
        self.spb = 60.0 / settings.BPM

    def now(self):
        return self.t

    def song_time(self, at=None):
        return self.t if at is None else at

    def phase(self, t=None):
        t = self.t if t is None else t
        return (t % self.spb) / self.spb

    def judge(self, at=None):
        t = self.song_time(at)
        error = t - round(t / self.spb) * self.spb
        for name, window in settings.TIERS:
            if abs(error) <= window:
                return name, error
        return "MISS", error


class StyleBot:
    """A scripted player with one play style (plus randomness), used to make training data."""

    def __init__(self, style, rng):
        self.style = style
        self.rng = rng
        self.cool = 0
        self.mode = style
        self.mode_timer = 0
        self.press_jitter = rng.uniform(0.0, 0.25)

    def read(self, me, opp, match):
        r = self.rng.random
        it = Intent()
        if match.phase != "fight":
            return it
        clock = match.clock
        toward = 1 if opp.x > me.x else -1
        dist = abs(opp.x - me.x)
        style = self.style
        if style == "BALANCED":
            self.mode_timer -= 1
            if self.mode_timer <= 0:
                self.mode = self.rng.choice(["RUSHDOWN", "TURTLE", "JUMPER", "LOW SPAM", "KEEPAWAY", "MID"])
                self.mode_timer = self.rng.randint(40, 110)
            style = self.mode
        self.cool -= 1
        press = lambda b: it.buttons.append((b, clock.now()))  # noqa: E731
        threat = opp.attacking_threat and dist < 200
        if style == "RUSHDOWN":
            it.dx = toward if dist > 60 else 0
            if dist < 100 and self.cool <= 0 and r() < 0.35:
                press(self.rng.choice(["punch", "punch", "kick", "throw"]))
                self.cool = self.rng.randint(6, 14)
            if threat and r() < 0.1:
                it.dx = -toward
        elif style == "TURTLE":
            it.dx = -toward if (threat or r() < 0.7) else 0
            it.down = r() < 0.35
            if dist > 260:
                it.dx = toward if r() < 0.3 else 0
            if dist < 95 and opp.in_recovery and self.cool <= 0:
                press("punch")
                self.cool = 20
        elif style == "JUMPER":
            it.dx = toward if dist > 140 else (-toward if r() < 0.3 else 0)
            if not me.airborne and self.cool <= 0 and r() < 0.12:
                it.jump = True
                it.dx = toward if r() < 0.8 else -toward
                self.cool = self.rng.randint(15, 35)
            if me.airborne and me.vy > 0 and dist < 130 and r() < 0.3:
                press("kick")
        elif style == "LOW SPAM":
            it.dx = toward if dist > 90 and r() < 0.6 else 0
            it.down = dist < 140 or r() < 0.6
            if dist < 110 and self.cool <= 0 and r() < 0.35:
                it.down = True
                press("kick" if r() < 0.4 else "punch")
                self.cool = self.rng.randint(8, 16)
        elif style == "KEEPAWAY":
            if dist < 300:
                it.dx = -toward
            elif dist > 380:
                it.dx = toward if r() < 0.3 else 0
            if dist < 120 and self.cool <= 0 and r() < 0.3:
                press("kick")
                self.cool = 25
            if dist < 150 and not me.airborne and r() < 0.02:
                it.jump, it.dx = True, -toward
        else:  # MID: plain footsies
            it.dx = toward if dist > 120 else (-toward if dist < 80 else 0)
            if dist < 105 and self.cool <= 0 and r() < 0.2:
                press(self.rng.choice(["punch", "kick", "punch"]))
                self.cool = self.rng.randint(10, 25)
            if threat and r() < 0.5:
                it.dx = -toward
        if me.meter >= settings.SPECIAL_COST and r() < 0.004:
            press("special")
        return it


def run_match(ctrl_a, ctrl_b, names=("nova", "krush"), seconds=None, on_tick=None, seed=0):
    random.seed(seed)
    clock = SimClock()
    fighters = [Fighter(names[0], 0), Fighter(names[1], 1)]
    match = Match(fighters, [ctrl_a, ctrl_b], clock, host=None, mode="sim")
    limit = int((seconds or 9999) * 60)
    while match.phase != "over" and match.ticks < limit:
        clock.t += settings.TICK
        match.step()
        if on_tick:
            on_tick(match)
    return match
