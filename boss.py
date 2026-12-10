"""The Bass Boss: arrives at the drop and fights in an 8-beat pattern.

    beat 0  winds up (flash + "!")      beat 4  winds up again
    beat 1  SLAM: shockwaves both ways   beat 5  CHARGE across the floor
    beat 2-3 stomps toward you           beat 6  catches its breath (hit it!)
                                         beat 7  stomps

COUNTER its windup with a PERFECT hit to cancel the attack and stun it.
"""
import settings
from bullets import Shockwave
from glitches import Glitch


class BassBoss(Glitch):
    kind = "bassboss"
    weight = 0.08
    spawn_time = 1.0

    def __init__(self, x):
        super().__init__(x, bottom=-30, spawn_time=self.spawn_time)
        self.hp = self.max_hp = settings.BOSS_HP
        self.vy = 10                   # fall in from the sky
        self.charging = 0.0
        self.beat_count = 0
        self.next_move = None

    @property
    def harmless(self):
        return self.spawning > 0

    def on_beat(self, beat, game):
        if self.spawning > 0 or self.bottom < settings.GROUND_Y:
            return
        if self.stun_beats > 0:
            self.stun_beats -= 1
            self.windup = False
            return
        step = self.beat_count % 8
        self.beat_count += 1
        if step in (0, 4):
            self.next_move = "slam" if step == 0 else "charge"
            self.start_windup(game)
        elif step in (1, 5) and self.windup:
            self.swing = settings.SWING_DELAY      # lands a moment after the beat: counter window
        elif step in (2, 3, 7):
            self.step(game.fighter, tiles=2)

    def strike(self, game):
        if self.next_move == "slam":
            self.slam(game)
        else:
            self.charging = 0.45
            self.vx = self.direction_to(game.fighter) * 900
            game.play("kick_hit")

    def slam(self, game):
        self.hop = 1.0
        for d in (-1, 1):
            game.shockwaves.append(Shockwave(self.x + d * 70, d, "boss"))
        game.play("slam")
        game.effects.kick(14)
        game.effects.burst((self.x, settings.GROUND_Y), self.colour, n=30, speed=380)

    def update(self, dt):
        if self.swing > 0:
            self.swing -= dt
            if self.swing <= 0:
                self.swing_done = True
        if self.charging > 0:
            self.charging -= dt
            self.x = max(90, min(settings.WIDTH - 90, self.x + self.vx * dt))
            if self.charging <= 0:
                self.vx = 0
            self.tx = self.x
            self.actor.midbottom = (self.x, self.bottom)
            self.flash = max(0.0, self.flash - dt)
            self.charge = max(0.0, self.charge - dt)
            self.actor.image = self.kind + ("_flash" if self.flash > 0 else "")
            return
        swing = self.swing
        super().update(dt)
        self.swing = swing                 # already counted down above
        self.x = max(90, min(settings.WIDTH - 90, self.x))

    def knockback(self, direction, speed, lift):
        self.tx = max(90, min(settings.WIDTH - 90, self.x + direction * 18))   # barely moves

    def draw_hp(self, screen):
        pass                            # the boss has its own big bar in the HUD
