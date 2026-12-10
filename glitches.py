"""The Glitches: one base class, four subclasses, each with its own move on the beat.

Every Glitch only acts inside on_beat(), so a player who listens can read them.
Before a strike they WIND UP for one beat (they flash and show "!"): hit them with a
PERFECT on the beat they swing and you COUNTER them.
"""
import math

from pgzero.actor import Actor
from pgzero.rect import Rect

import settings
from bullets import EnemyBullet


class Glitch:
    kind = "blip"
    spawn_time = 0.5          # one beat of "materialising": can't move, can't hurt you
    weight = 1.0              # how much knockback it takes (bosses are heavy)

    def __init__(self, x, bottom=settings.GROUND_Y, spawn_time=None):
        self.x, self.bottom = float(x), float(bottom)
        self.tx = self.x                  # where the current step is heading
        self.vx = self.vy = 0.0
        self.hp = settings.GLITCH_HP.get(self.kind, 1)
        self.max_hp = self.hp
        self.flash = 0.0                  # white hit-flash
        self.charge = 0.0                 # white warning flash
        self.hop = 0.0                    # little bounce while stepping
        self.windup = False               # True = it strikes on the next beat
        self.swing = 0.0                  # >0: the swing is coming down right now
        self.swing_done = False
        self.stun_beats = 0
        self.landed_now = False
        self.spawning = self.spawn_time if spawn_time is None else spawn_time
        self.dead = False
        self.actor = Actor(self.kind, midbottom=(self.x, self.bottom))

    # ---------- helpers ----------
    @property
    def harmless(self):
        return self.spawning > 0 or self.stun_beats > 0

    @property
    def colour(self):
        return settings.GLITCH_COLOURS[self.kind]

    @property
    def airborne(self):
        return self.vx != 0 or self.vy != 0 or self.bottom < settings.GROUND_Y

    def direction_to(self, fighter):
        return 1 if fighter.actor.x > self.x else -1

    def distance_to(self, fighter):
        return abs(fighter.actor.x - self.x)

    def step(self, fighter, tiles=1):
        self.tx = self.x + self.direction_to(fighter) * settings.TILE * tiles
        self.tx = max(30, min(settings.WIDTH - 30, self.tx))
        self.hop = 1.0

    def start_windup(self, game):
        self.windup = True
        self.charge = game.clock.spb
        game.play("windup")

    # ---------- the rhythm ----------
    def on_beat(self, beat, game):
        if self.spawning > 0 or self.airborne:
            return
        if self.stun_beats > 0:
            self.stun_beats -= 1
            return
        if self.windup:
            self.swing = settings.SWING_DELAY      # lands a moment after the beat: counter window
            return
        self.act(beat, game)

    def act(self, beat, game):
        """Override in each subclass: what this Glitch does on a beat."""

    def strike(self, game):
        """The swing after a windup: hurts if the fighter is still in reach."""
        reach = settings.GLITCH_REACH.get(self.kind, 60)
        f = game.fighter
        self.hop = 1.0
        self.tx = self.x + self.direction_to(f) * 14
        if self.distance_to(f) <= reach + 10 and abs(f.body.bottom - self.bottom) < 90:
            game.hurt(self)

    def on_death(self, game):
        """Override for death effects (the Splitter splits)."""

    # ---------- getting hit ----------
    def hit(self, damage):
        """Returns True if this hit killed it."""
        self.hp -= damage
        self.flash = 0.1
        return self.hp <= 0

    def cancel_swing(self):
        self.windup = False
        self.swing = 0.0

    def knockback(self, direction, speed, lift):
        if speed > 300:
            self.cancel_swing()           # a big hit interrupts its swing
        self.vx = direction * speed * self.weight
        self.vy = lift * self.weight
        if self.vy < 0:
            self.bottom -= 1

    # ---------- per frame ----------
    def update(self, dt):
        self.spawning = max(0.0, self.spawning - dt)
        self.flash = max(0.0, self.flash - dt)
        self.charge = max(0.0, self.charge - dt)
        self.hop = max(0.0, self.hop - dt / 0.15)
        self.landed_now = False
        if self.swing > 0:
            self.swing -= dt
            if self.swing <= 0:
                self.swing_done = True    # the game calls strike() this frame

        if self.airborne:
            self.vy += settings.GRAVITY * dt
            self.x += self.vx * dt
            self.bottom += self.vy * dt
            if self.x < 30 or self.x > settings.WIDTH - 30:       # bounce off the walls
                self.x = max(30, min(settings.WIDTH - 30, self.x))
                self.vx = -self.vx * 0.5
            if self.bottom >= settings.GROUND_Y:
                self.bottom, self.vx, self.vy = settings.GROUND_Y, 0.0, 0.0
                self.landed_now = True
            self.tx = self.x
        else:
            move = 420 * dt
            self.x = self.tx if abs(self.tx - self.x) <= move else self.x + math.copysign(move, self.tx - self.x)

        lift = 10 * math.sin(math.pi * self.hop)
        self.actor.midbottom = (self.x, self.bottom - lift)
        blink = int(self.spawning * 20) % 2 == 0 if self.spawning else False
        white = self.flash > 0 or blink or (self.charge > 0 and int(self.charge * 16) % 2 == 0)
        self.actor.image = self.kind + ("_flash" if white else "")

    def draw(self, screen):
        self.actor.draw()
        if self.windup:
            screen.draw.text("!", midbottom=(self.x, self.actor.top - 4), fontsize=44,
                             color=settings.GOLD, owidth=1, ocolor=settings.RED)
        elif self.stun_beats > 0:
            screen.draw.text("@ @", midbottom=(self.x, self.actor.top - 4), fontsize=24, color=settings.WHITE)
        if self.hp < self.max_hp:
            self.draw_hp(screen)

    def draw_hp(self, screen):
        w = 40
        left = self.x - w / 2
        top = self.actor.top - 8
        screen.draw.filled_rect(Rect(int(left), int(top), w, 4), (60, 50, 80))
        screen.draw.filled_rect(Rect(int(left), int(top), int(w * max(0, self.hp) / self.max_hp), 4), self.colour)


class Blip(Glitch):
    """Steps toward you every beat; next to you, it winds up and punches."""
    kind = "blip"

    def act(self, beat, game):
        if self.distance_to(game.fighter) <= settings.GLITCH_REACH["blip"]:
            self.start_windup(game)
        else:
            self.step(game.fighter)


class Bouncer(Glitch):
    """Flashes, then jumps at you every 2 beats. Its landing hurts. Hit it mid-air."""
    kind = "bouncer"
    leaping = False

    def update(self, dt):
        super().update(dt)
        if not self.airborne and not self.landed_now:
            self.leaping = False

    def knockback(self, direction, speed, lift):
        self.leaping = False
        super().knockback(direction, speed, lift)

    def act(self, beat, game):
        if beat % 2 == 1:
            self.charge = game.clock.spb * 0.9
        else:
            air_time = 2 * settings.BOUNCER_JUMP / settings.GRAVITY
            self.vy = -settings.BOUNCER_JUMP
            self.leaping = True
            dist = min(self.distance_to(game.fighter), settings.TILE * 4)
            self.vx = self.direction_to(game.fighter) * dist / air_time
            self.bottom -= 1


class Shooter(Glitch):
    """Charges on beat 3, fires on beat 4. Punch the shot on the beat to send it back."""
    kind = "shooter"

    def act(self, beat, game):
        if beat % 4 == 3:
            self.charge = game.clock.spb
        elif beat % 4 == 0:
            game.enemy_bullets.append(EnemyBullet(self.x, self.actor.top + 8, game.fighter.body.center))
            game.play("shoot")
            self.hop = 1.0
        elif self.distance_to(game.fighter) > 320:
            self.step(game.fighter)
        elif self.distance_to(game.fighter) < 160:
            self.tx = max(30, min(settings.WIDTH - 30, self.x - self.direction_to(game.fighter) * settings.TILE))
            self.hop = 1.0


class Splitter(Glitch):
    """Big and slow, a long-reach swing, and it splits into 2 Blips when destroyed."""
    kind = "splitter"
    weight = 0.6

    def act(self, beat, game):
        if self.distance_to(game.fighter) <= settings.GLITCH_REACH["splitter"]:
            self.start_windup(game)
        elif beat % 2 == 0:
            self.step(game.fighter)

    def on_death(self, game):
        for dx in (-30, 30):
            blip = Blip(self.x + dx, self.bottom, spawn_time=0.25)
            blip.vx, blip.vy = dx * 6, -450
            blip.bottom -= 1
            game.glitches.append(blip)


KINDS = {"blip": Blip, "bouncer": Bouncer, "shooter": Shooter, "splitter": Splitter}
