"""The player: moving, gravity and the double jump (HW3 gravity & jump)."""
from pgzero.actor import Actor

import settings


class Fighter:
    def __init__(self, image="nova", x=settings.WIDTH // 4):
        self.actor = Actor(image, midbottom=(x, settings.GROUND_Y))
        self.vx = 0.0
        self.vy = 0.0
        self.jumps_left = settings.MAX_JUMPS
        self.facing = 1

    @property
    def on_ground(self):
        return self.actor.bottom >= settings.GROUND_Y and self.vy >= 0

    def jump(self):
        """Returns True if a jump actually happened (so the game can judge it)."""
        if self.jumps_left <= 0:
            return False
        self.vy = -settings.JUMP_SPEED
        self.jumps_left -= 1
        return True

    def update(self, dt, keyboard):
        # left / right
        self.vx = 0
        if keyboard.left or keyboard.a:
            self.vx = -settings.MOVE_SPEED
            self.facing = -1
        if keyboard.right or keyboard.d:
            self.vx = settings.MOVE_SPEED
            self.facing = 1
        self.actor.x += self.vx * dt
        half = self.actor.width / 2
        self.actor.x = max(half, min(settings.WIDTH - half, self.actor.x))

        # gravity
        self.vy += settings.GRAVITY * dt
        self.actor.y += self.vy * dt
        if self.actor.bottom >= settings.GROUND_Y:
            self.actor.bottom = settings.GROUND_Y
            self.vy = 0
            self.jumps_left = settings.MAX_JUMPS

    def draw(self):
        self.actor.draw()
