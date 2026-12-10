"""Beat Coins: they burst out of good plays, and golden notes float in on the beat.

Coins bounce on the floor for a few seconds; walk over them to collect them.
A golden note is worth much more if you grab it ON the beat.
Spend coins BACKSTAGE between arcade fights.
"""
import math
import random

import pygame

import settings


class Coin:
    def __init__(self, x, y, value=1):
        self.x, self.y = x, y
        self.vx = random.uniform(-220, 220)
        self.vy = random.uniform(-620, -380)
        self.value = value
        self.life = settings.COIN_LIFE
        self.spin = random.uniform(0, 6.28)

    def update(self, dt):
        self.life -= dt
        self.spin += dt * 9
        self.vy += settings.GRAVITY * 0.7 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < settings.WALL_L - 20 or self.x > settings.WALL_R + 20:
            self.vx = -self.vx
            self.x = max(settings.WALL_L - 20, min(settings.WALL_R + 20, self.x))
        floor = settings.GROUND_Y - 10
        if self.y > floor:
            self.y = floor
            self.vy = -self.vy * 0.45 if abs(self.vy) > 120 else 0
            self.vx *= 0.7

    def draw(self, screen):
        if self.life < 1.5 and int(self.life * 10) % 2:
            return                                         # blink before vanishing
        w = max(3, int(13 * abs(math.cos(self.spin))))
        screen.draw.filled_circle((self.x, self.y), 14, (150, 100, 10))
        r = (int(self.x - w), int(self.y - 13), 2 * w, 26)
        pygame.draw.ellipse(screen.surface, settings.COIN, r)


class GoldenNote:
    """Floats down over a few beats. Touch it on the beat for the big reward."""

    def __init__(self, x):
        self.x, self.y = x, 150
        self.life = 6.0
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        self.life -= dt
        self.y = min(settings.GROUND_Y - 70, self.y + 55 * dt)

    def draw(self, screen, beat_phase):
        pulse = 1 + 0.25 * max(0.0, 1 - beat_phase * 4)
        bob = math.sin(self.t * 4) * 6
        x, y = self.x, self.y + bob
        screen.draw.filled_circle((x, y), int(34 * pulse), (255, 230, 140))
        screen.draw.filled_circle((x, y), int(30 * pulse), (90, 60, 10))
        screen.draw.filled_circle((x, y), int(25 * pulse), settings.COIN)
        for dx in (7, 8):                                                     # a music note
            screen.draw.line((x + dx, y + 8), (x + dx, y - 20), (60, 30, 0))
        screen.draw.filled_circle((x, y + 8), 8, (60, 30, 0))
        screen.draw.line((x + 8, y - 20), (x + 17, y - 12), (60, 30, 0))


class CoinField:
    def __init__(self):
        self.coins = []
        self.notes = []
        self.collected = 0          # this fight

    def burst(self, x, y, amount):
        for _ in range(amount):
            self.coins.append(Coin(x, y))

    def spawn_note(self):
        if not self.notes:
            self.notes.append(GoldenNote(random.randint(settings.WALL_L + 80, settings.WALL_R - 80)))

    def update(self, dt, fighter, radius, clock, game):
        """Moves everything; `fighter` is the human player who can collect."""
        cx, cy = fighter.x, fighter.y - 60
        for c in self.coins:
            c.update(dt)
            if math.hypot(c.x - cx, c.y - cy) < radius:
                c.life = 0
                self.collected += c.value
                game.got_coins(c.value, (c.x, c.y), quiet=True)
        self.coins = [c for c in self.coins if c.life > 0]
        for n in self.notes:
            n.update(dt)
            if math.hypot(n.x - cx, n.y - (fighter.y - 80)) < radius + 32:
                n.life = 0
                tier, _ = clock.judge()
                on_beat = tier != "MISS"
                value = settings.GOLDEN_REWARD[0 if on_beat else 1]
                self.collected += value
                if on_beat:
                    fighter.meter = min(settings.METER_MAX, fighter.meter + settings.GOLDEN_METER)
                game.got_coins(value, (n.x, n.y), golden=True, on_beat=on_beat)
        self.notes = [n for n in self.notes if n.life > 0]

    def draw(self, screen, beat_phase):
        for n in self.notes:
            n.draw(screen, beat_phase)
        for c in self.coins:
            c.draw(screen)
