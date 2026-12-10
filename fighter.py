"""The player: moving, gravity, double jump, one-way platforms and hearts (HW3 gravity & jump)."""
from pgzero.actor import Actor

import settings


class Fighter:
    def __init__(self, image="nova", x=settings.WIDTH // 2):
        self.image = image
        self.actor = Actor(image, midbottom=(x, settings.GROUND_Y))
        self.vx = 0.0
        self.vy = 0.0
        self.jumps_left = settings.MAX_JUMPS
        self.hearts = settings.HEARTS
        self.invincible = 0.0
        self.aim = (x + 100, settings.GROUND_Y - 30)

    @property
    def gun(self):
        """Where bullets come out."""
        return (self.actor.x, self.actor.y - 6)

    @property
    def dead(self):
        return self.hearts <= 0

    def jump(self):
        """Returns True if a jump actually happened (so the game can judge it)."""
        if self.jumps_left <= 0:
            return False
        self.vy = -settings.JUMP_SPEED
        self.jumps_left -= 1
        return True

    def hurt(self):
        """Returns True if the hit counted (not during invincibility)."""
        if self.invincible > 0:
            return False
        self.hearts -= 1
        self.invincible = settings.INVINCIBLE
        self.vy = -420
        return True

    def update(self, dt, keyboard, platforms):
        self.invincible = max(0.0, self.invincible - dt)

        self.vx = 0
        if keyboard.left or keyboard.a:
            self.vx = -settings.MOVE_SPEED
        if keyboard.right or keyboard.d:
            self.vx = settings.MOVE_SPEED
        self.actor.x += self.vx * dt
        half = self.actor.width / 2
        self.actor.x = max(half, min(settings.WIDTH - half, self.actor.x))

        # gravity, with one-way platforms: you land on them only while falling,
        # and holding DOWN / S drops you through.
        old_bottom = self.actor.bottom
        self.vy += settings.GRAVITY * dt
        self.actor.y += self.vy * dt
        landed = False
        if self.vy > 0 and not (keyboard.down or keyboard.s):
            for p in platforms:
                if p.left - 10 < self.actor.x < p.right + 10 and old_bottom <= p.top <= self.actor.bottom:
                    self.actor.bottom = p.top
                    landed = True
                    break
        if self.actor.bottom >= settings.GROUND_Y:
            self.actor.bottom = settings.GROUND_Y
            landed = True
        if landed:
            self.vy = 0
            self.jumps_left = settings.MAX_JUMPS

        self.actor.image = self.image + ("_flash" if self.invincible > 0 and int(self.invincible * 12) % 2 else "")

    def draw(self):
        self.actor.draw()
