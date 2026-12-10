"""The Glitches: one base class, four subclasses, each with its own move on the beat.

Every Glitch only acts inside on_beat(), so a player who listens can read them.
They also flash white one beat BEFORE a big move (jump / shot), as a fair warning.
"""
import math

from pgzero.actor import Actor
from pgzero.rect import Rect

import settings
from bullets import EnemyBullet


class Glitch:
    kind = "blip"
    spawn_time = 0.5          # one beat of "materialising": can't move, can't hurt you

    def __init__(self, x, bottom=settings.GROUND_Y, spawn_time=None):
        self.x, self.bottom = float(x), float(bottom)
        self.tx = self.x                  # where the current step is heading
        self.vx = self.vy = 0.0
        self.hp = settings.GLITCH_HP[self.kind]
        self.max_hp = self.hp
        self.flash = 0.0                  # white hit-flash
        self.charge = 0.0                 # white warning before a big move
        self.hop = 0.0                    # little bounce while stepping
        self.spawning = self.spawn_time if spawn_time is None else spawn_time
        self.dead = False
        self.actor = Actor(self.kind, midbottom=(self.x, self.bottom))

    # ---------- helpers ----------
    @property
    def harmless(self):
        return self.spawning > 0

    @property
    def colour(self):
        return settings.GLITCH_COLOURS[self.kind]

    @property
    def on_ground(self):
        return self.bottom >= settings.GROUND_Y and self.vy >= 0

    def direction_to(self, fighter):
        return 1 if fighter.actor.x > self.x else -1

    def step(self, fighter, tiles=1):
        self.tx = self.x + self.direction_to(fighter) * settings.TILE * tiles
        self.tx = max(20, min(settings.WIDTH - 20, self.tx))
        self.hop = 1.0

    # ---------- the rhythm ----------
    def on_beat(self, beat, game):
        if not self.harmless:
            self.act(beat, game)

    def act(self, beat, game):
        """Override in each subclass: what this Glitch does on a beat."""

    def on_death(self, game):
        """Override for death effects (the Splitter splits)."""

    # ---------- per frame ----------
    def update(self, dt):
        self.spawning = max(0.0, self.spawning - dt)
        self.flash = max(0.0, self.flash - dt)
        self.charge = max(0.0, self.charge - dt)
        self.hop = max(0.0, self.hop - dt / 0.15)

        if self.vx or self.vy or self.bottom < settings.GROUND_Y:      # airborne physics
            self.vy += settings.GRAVITY * dt
            self.x += self.vx * dt
            self.bottom += self.vy * dt
            self.x = max(20, min(settings.WIDTH - 20, self.x))
            if self.bottom >= settings.GROUND_Y:
                self.bottom, self.vx, self.vy = settings.GROUND_Y, 0.0, 0.0
            self.tx = self.x
        else:                                                          # tween the step
            move = 420 * dt
            self.x = self.tx if abs(self.tx - self.x) <= move else self.x + math.copysign(move, self.tx - self.x)

        lift = 10 * math.sin(math.pi * self.hop)
        self.actor.midbottom = (self.x, self.bottom - lift)
        blink = int(self.spawning * 20) % 2 == 0 if self.spawning else False
        white = self.flash > 0 or blink or (self.charge > 0 and int(self.charge * 16) % 2 == 0)
        self.actor.image = self.kind + ("_flash" if white else "")

    def hit(self, damage=1):
        """Returns True if this hit killed it."""
        self.hp -= damage
        self.flash = 0.08
        return self.hp <= 0

    def draw(self, screen):
        self.actor.draw()
        if self.hp < self.max_hp:                      # HP pips once damaged
            w = 6
            left = self.x - (self.max_hp * (w + 2)) / 2
            for i in range(self.max_hp):
                colour = self.colour if i < self.hp else (60, 50, 80)
                screen.draw.filled_rect(Rect(int(left + i * (w + 2)), int(self.actor.top - 10), w, 4), colour)


class Blip(Glitch):
    """Steps 1 tile toward you every beat."""
    kind = "blip"

    def act(self, beat, game):
        self.step(game.fighter)


class Bouncer(Glitch):
    """Jumps every 2 beats. Hit it mid-air. Flashes the beat before it jumps."""
    kind = "bouncer"

    def act(self, beat, game):
        if beat % 2 == 1:
            self.charge = game.clock.spb * 0.9
        elif self.on_ground:
            air_time = 2 * settings.BOUNCER_JUMP / settings.GRAVITY
            self.vy = -settings.BOUNCER_JUMP
            self.vx = self.direction_to(game.fighter) * settings.TILE * 3 / air_time
            self.bottom -= 1


class Shooter(Glitch):
    """Fires at you on every 4th beat; charges (flashes) on the beat before."""
    kind = "shooter"

    def act(self, beat, game):
        if beat % 4 == 3:
            self.charge = game.clock.spb
        elif beat % 4 == 0:
            game.enemy_bullets.append(EnemyBullet(self.x, self.actor.top + 6, game.fighter.actor.center))
            game.play("shoot")
            self.hop = 1.0
        elif abs(game.fighter.actor.x - self.x) > 320:
            self.step(game.fighter)


class Splitter(Glitch):
    """Slow (every 2 beats), and splits into 2 Blips when destroyed."""
    kind = "splitter"

    def act(self, beat, game):
        if beat % 2 == 0:
            self.step(game.fighter)

    def on_death(self, game):
        for dx in (-28, 28):
            blip = Blip(self.x + dx, self.bottom, spawn_time=0.25)
            blip.vx, blip.vy = dx * 6, -450
            blip.bottom -= 1
            game.glitches.append(blip)


KINDS = {"blip": Blip, "bouncer": Bouncer, "shooter": Shooter, "splitter": Splitter}
