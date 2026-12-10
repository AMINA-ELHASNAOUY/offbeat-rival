"""Game feel: particles, floating words and screen shake."""
import math
import random

import settings


class Particle:
    def __init__(self, x, y, colour, speed=260, life=0.5, size=4):
        angle = random.uniform(0, 2 * math.pi)
        v = random.uniform(0.3, 1.0) * speed
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * v, math.sin(angle) * v - 80
        self.colour, self.life, self.max_life, self.size = colour, life, life, size

    def update(self, dt):
        self.life -= dt
        self.vy += 900 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, screen):
        r = max(1, int(self.size * self.life / self.max_life))
        screen.draw.filled_circle((self.x, self.y), r, self.colour)


class Popup:
    """A word that floats up and fades out (PERFECT!, +50, BASS IS BACK...)."""

    def __init__(self, text, pos, colour, size=32, life=0.6):
        self.text, self.x, self.y = text, pos[0], pos[1]
        self.colour, self.size, self.life = colour, size, life

    def update(self, dt):
        self.life -= dt
        self.y -= 60 * dt

    def draw(self, screen):
        screen.draw.text(self.text, center=(self.x, self.y), fontsize=self.size,
                         color=self.colour, owidth=0.8, ocolor=(0, 0, 0))


class Effects:
    def __init__(self):
        self.particles = []
        self.popups = []
        self.shake = 0.0

    def burst(self, pos, colour, n=14, speed=260):
        self.particles += [Particle(pos[0], pos[1], colour, speed) for _ in range(n)]

    def popup(self, text, pos, colour=settings.WHITE, size=32, life=0.6):
        self.popups.append(Popup(text, pos, colour, size, life))

    def kick(self, amount):
        self.shake = max(self.shake, amount)

    def update(self, dt):
        for p in self.particles + self.popups:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        self.popups = [p for p in self.popups if p.life > 0]
        self.shake = max(0.0, self.shake - dt * 40)

    def draw(self, screen):
        for p in self.particles:
            p.draw(screen)
        for p in self.popups:
            p.draw(screen)

    def apply_shake(self, screen):
        """Nudge the finished frame; called last in draw()."""
        if self.shake > 0.5:
            s = int(self.shake)
            screen.surface.scroll(random.randint(-s, s), random.randint(-s, s))
