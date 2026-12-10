"""Bullets for both sides. Collisions are point-in-Rect checks (course: Rect collisions)."""
import math

import settings


class Bullet:
    radius = settings.BULLET_RADIUS
    colour = settings.WHITE

    def __init__(self, x, y, angle, speed):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.dead = False

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not (-20 < self.x < settings.WIDTH + 20 and -20 < self.y < settings.GROUND_Y + 4):
            self.dead = True

    @property
    def pos(self):
        return (self.x, self.y)


class PlayerBullet(Bullet):
    def __init__(self, x, y, angle, tier, pierce=False):
        super().__init__(x, y, angle, settings.BULLET_SPEED)
        self.tier = tier
        self.pierce = pierce
        self.already_hit = set()       # a piercing shot hits each Glitch once
        self.colour = settings.GOLD if pierce or tier == "PERFECT" else settings.NEON_CYAN

    def draw(self, screen):
        tail = (self.x - self.vx * 0.02, self.y - self.vy * 0.02)
        screen.draw.line(tail, self.pos, self.colour)
        screen.draw.filled_circle(self.pos, self.radius + (2 if self.pierce else 0), self.colour)


class EnemyBullet(Bullet):
    radius = 7

    def __init__(self, x, y, target):
        angle = math.atan2(target[1] - y, target[0] - x)
        super().__init__(x, y, angle, settings.ENEMY_BULLET_SPEED)

    def draw(self, screen):
        screen.draw.filled_circle(self.pos, self.radius + 3, (120, 30, 60))
        screen.draw.filled_circle(self.pos, self.radius, settings.RED)
        screen.draw.filled_circle(self.pos, 3, settings.WHITE)
