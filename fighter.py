"""The player: three fighters with stats, poses, melee attacks and a special move."""
from pgzero.actor import Actor
from pgzero.rect import Rect

import settings


class Fighter:
    def __init__(self, name="nova", x=settings.WIDTH // 2):
        self.name = name
        self.stats = settings.FIGHTERS[name]
        self.actor = Actor(f"{name}_idle0_r", midbottom=(x, settings.GROUND_Y))
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.jumps_left = self.stats["jumps"]
        self.hearts = self.stats["hearts"]
        self.max_hearts = self.hearts
        self.invincible = 0.0
        self.pose = "idle0"
        self.pose_time = 0.0          # how long the current attack pose stays
        self.attack_ready = 0.0       # cooldown
        self.dash_time = 0.0          # Blitz's special
        self.anim = 0.0

    # ---------- state ----------
    @property
    def dead(self):
        return self.hearts <= 0

    @property
    def on_ground(self):
        return self.vy == 0 and self.jumps_left == self.stats["jumps"]

    def hitbox(self, attack):
        """The area an attack covers, in front of the fighter."""
        a = settings.ATTACKS[attack]
        body = self.body
        if self.facing > 0:
            left = body.centerx
        else:
            left = body.centerx - a["reach"]
        return Rect(int(left), int(body.centery - a["height"] / 2), a["reach"], a["height"])

    @property
    def body(self):
        """A tighter box than the sprite (the sprite has empty margins)."""
        return Rect(int(self.actor.x - 20), int(self.actor.bottom - 100), 40, 100)

    # ---------- actions ----------
    def jump(self):
        if self.jumps_left <= 0:
            return False
        self.vy = -settings.JUMP_SPEED
        self.jumps_left -= 1
        return True

    def start_attack(self, attack, now):
        """Returns True if the attack starts (not on cooldown)."""
        if now < self.attack_ready:
            return False
        self.attack_ready = now + self.stats["cooldown"]
        self.pose = attack
        self.pose_time = settings.ATTACKS[attack]["pose_time"]
        return True

    def start_special(self):
        self.pose = "special"
        self.pose_time = 0.45
        self.invincible = max(self.invincible, 0.5)
        if self.name == "nova":
            self.vy = -700
        elif self.name == "blitz":
            self.dash_time = 0.22

    def hurt(self):
        """Returns True if the hit counted (not during invincibility)."""
        if self.invincible > 0:
            return False
        self.hearts -= 1
        self.invincible = settings.INVINCIBLE
        self.vy = -420
        self.pose, self.pose_time = "hurt", 0.3
        return True

    # ---------- per frame ----------
    def update(self, dt, keyboard, platforms):
        self.invincible = max(0.0, self.invincible - dt)
        self.pose_time = max(0.0, self.pose_time - dt)
        self.anim += dt

        if self.dash_time > 0:                         # Blitz's lightning dash moves on its own
            self.dash_time -= dt
            self.actor.x += self.facing * 1500 * dt
        else:
            self.vx = 0
            if keyboard.left or keyboard.a:
                self.vx, self.facing = -self.stats["speed"], -1
            if keyboard.right or keyboard.d:
                self.vx, self.facing = self.stats["speed"], 1
            if self.pose_time > 0 and self.pose in ("punch", "kick"):
                self.vx *= 0.3                         # plant your feet when you hit
            self.actor.x += self.vx * dt
        self.actor.x = max(30, min(settings.WIDTH - 30, self.actor.x))

        # gravity, with one-way platforms (hold DOWN / S to drop through)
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
            self.jumps_left = self.stats["jumps"]

        # pick the pose to show
        if self.pose_time <= 0:
            if not landed:
                self.pose = "jump"
            elif self.vx:
                self.pose = "run" if int(self.anim * 8) % 2 else "idle0"
            else:
                self.pose = "idle0" if int(self.anim * 2) % 2 == 0 else "idle1"
        self.actor.image = f"{self.name}_{self.pose}_{'r' if self.facing > 0 else 'l'}"

    def draw(self):
        if self.invincible > 0 and self.pose != "special" and int(self.invincible * 14) % 2:
            return                                     # blink while invincible
        self.actor.draw()
