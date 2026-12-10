"""Projectiles: the Shooter's shots (which you can punch back) and floor shockwaves."""
import math

from pgzero.rect import Rect

import settings


class EnemyBullet:
    radius = 8

    def __init__(self, x, y, target):
        angle = math.atan2(target[1] - y, target[0] - x)
        self.x, self.y = x, y
        self.vx = math.cos(angle) * settings.ENEMY_BULLET_SPEED
        self.vy = math.sin(angle) * settings.ENEMY_BULLET_SPEED
        self.reflected = False        # punched back: now it hurts Glitches
        self.dead = False

    @property
    def pos(self):
        return (self.x, self.y)

    def reflect(self, direction):
        self.reflected = True
        self.vx = direction * settings.ENEMY_BULLET_SPEED * 2.2
        self.vy = -40

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not (-20 < self.x < settings.WIDTH + 20 and -20 < self.y < settings.GROUND_Y + 4):
            self.dead = True

    def draw(self, screen):
        outer, inner = ((140, 100, 20), settings.GOLD) if self.reflected else ((120, 30, 60), settings.RED)
        screen.draw.filled_circle(self.pos, self.radius + 4, outer)
        screen.draw.filled_circle(self.pos, self.radius, inner)
        screen.draw.filled_circle(self.pos, 3, settings.WHITE)


class Shockwave:
    """Runs along the floor. The Bass Boss's hurt you (jump!); Krush's hurt Glitches."""

    def __init__(self, x, direction, owner, speed=settings.SHOCKWAVE_SPEED):
        self.x = float(x)
        self.direction = direction
        self.owner = owner            # "boss" or "player"
        self.speed = speed
        self.life = 1.6
        self.already_hit = set()
        self.dead = False

    @property
    def rect(self):
        return Rect(int(self.x - 22), settings.GROUND_Y - 34, 44, 34)

    def update(self, dt):
        self.x += self.direction * self.speed * dt
        self.life -= dt
        if self.life <= 0 or not (-40 < self.x < settings.WIDTH + 40):
            self.dead = True

    def draw(self, screen):
        colour = settings.NEON_PINK if self.owner == "boss" else settings.GOLD
        for i, h in enumerate((34, 24, 14)):
            x = self.x - self.direction * i * 16
            screen.draw.filled_rect(Rect(int(x - 6), settings.GROUND_Y - h, 12, h), colour)
