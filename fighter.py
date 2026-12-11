"""A fighter as a frame-data state machine.

Every fighter (human or AI) is driven the same way: once per 1/60 s tick it receives an
Intent (which way the stick is held, crouch, jump, buttons pressed) and updates its state.
The AI gets no shortcuts: it presses the same "buttons" a player does.

States: idle, walk, crouch, jump, attack, hitstun, blockstun, knockdown, getup, thrown, ko, win
"""
from dataclasses import dataclass, field

from pgzero.actor import Actor
from pgzero.rect import Rect

import settings

ACTIONABLE = ("idle", "walk", "crouch")


@dataclass
class Intent:
    dx: int = 0                    # -1 left, 0, +1 right (screen directions)
    down: bool = False             # crouch / crouch-block
    jump: bool = False             # pressed this tick
    buttons: list = field(default_factory=list)   # [(name, press_time)]: punch kick throw special


class Fighter:
    def __init__(self, name, side, shadow=False):
        self.name = name
        self.side = side                       # 0 = left (player 1), 1 = right
        self.stats = dict(settings.FIGHTERS[name])      # a copy: bonuses can change it
        self.beat_bonus = settings.ON_BEAT_DAMAGE
        self.prefix = "shadow_" if shadow else ""
        self.skin = self.stats["skin"]
        self.actor = Actor(f"{self.prefix}{self.skin}_idle_0_r")
        self.meter = 0
        self.reset_round()

    def reset_round(self):
        self.x = 300 if self.side == 0 else settings.WIDTH - 300
        self.y = settings.GROUND_Y
        self.vx = self.vy = 0.0
        self.facing = 1 if self.side == 0 else -1
        self.hp = self.stats["hp"]
        self.state = "idle"
        self.timer = 0                         # frames left in hitstun / blockstun / knockdown...
        self.move = None                       # current attack (dict) and its name
        self.move_name = ""
        self.move_frame = 0
        self.connected = False                 # current attack already hit or was blocked
        self.on_beat = False
        self.invuln = 0
        self.airborne = False
        self.launched = False                  # airborne because she was hit: lands in a knockdown
        self.combo = 0                         # hits taken in the current combo (for damage scaling)
        self.buffer = []                       # [(button, tick, press_time)]
        self.held_back = False
        self.blocking_pose = False
        self.tick = 0
        self.anim = 0

    # ---------- geometry ----------
    @property
    def crouching(self):
        return self.state in ("crouch",) or (self.move_name in ("low", "sweep") and self.state == "attack") \
            or (self.state == "blockstun" and self.blocking_low)

    blocking_low = False

    def hurtbox(self):
        if self.state in ("knockdown", "ko"):
            return Rect(int(self.x - 50), int(self.y - 30), 100, 30)
        if self.crouching:
            return Rect(int(self.x - 26), int(self.y - 80), 52, 80)
        return Rect(int(self.x - 24), int(self.y - 122), 48, 122)

    def active_hitbox(self):
        """The attack's hitbox during its active frames, else None."""
        if self.state != "attack" or self.connected or not self.move:
            return None
        start = self.startup
        if not (start <= self.move_frame < start + self.move["active"]):
            return None
        bx, top, w, h = self.move["box"]
        if w == 0:
            return None
        left = self.x + bx if self.facing > 0 else self.x - bx - w
        return Rect(int(left), int(self.y - top), w, h)

    @property
    def startup(self):
        return max(2, self.move["startup"] - self.stats["quick"]) if self.move else 0

    @property
    def total_frames(self):
        rec = self.move["recovery"] * (settings.ON_BEAT_RECOVERY if self.on_beat else 1.0)
        return self.startup + self.move["active"] + int(rec)

    @property
    def in_recovery(self):
        return self.state == "attack" and self.move_frame >= self.startup + self.move["active"]

    @property
    def attacking_threat(self):
        """Startup or active frames of an attack: what a defender reacts to."""
        return self.state == "attack" and not self.in_recovery

    @property
    def actionable(self):
        return self.state in ACTIONABLE

    # ---------- input ----------
    def feed(self, intent):
        for name, t in intent.buttons:
            self.buffer.append((name, self.tick, t))
        self.buffer = [b for b in self.buffer if self.tick - b[1] <= settings.INPUT_BUFFER]

    def take(self, *names):
        for b in self.buffer:
            if b[0] in names:
                self.buffer.remove(b)
                return b
        return None

    # ---------- starting moves ----------
    def start_move(self, name, press_time, match):
        special = name == "special"
        move = settings.SPECIALS[self.name] if special else settings.MOVES[name]
        if special:
            if self.meter < settings.SPECIAL_COST:
                return False
            self.meter -= settings.SPECIAL_COST
        self.state = "attack"
        self.move, self.move_name = move, name
        self.move_frame = 0
        self.connected = False
        self.on_beat = match.judge_press(self, press_time)
        if special and move.get("rise"):
            self.vy = move["rise"]
            self.airborne = True
        if special and move.get("invincible"):
            self.invuln = move["invincible"]
        match.event("move", self, name)
        return True

    def try_actions(self, intent, match):
        """Called when she can act: buttons first (buffered), then movement."""
        if self.airborne:
            b = self.take("punch", "kick")
            if b and self.state == "jump":
                return self.start_move("air", b[2], match)
            return False
        b = self.take("special")
        if b and self.meter >= settings.SPECIAL_COST:
            return self.start_move("special", b[2], match)
        b = self.take("throw")
        if b:
            return self.start_move("throw", b[2], match)
        b = self.take("punch")
        if b:
            return self.start_move("low" if intent.down else "jab", b[2], match)
        b = self.take("kick")
        if b:
            return self.start_move("sweep" if intent.down else "kick", b[2], match)
        return False

    # ---------- getting hit ----------
    def wants_block(self, intent, attacker):
        away = 1 if self.x > attacker.x else -1
        return intent.dx == away

    def can_block(self):
        return self.state in ACTIONABLE or self.state == "blockstun"

    # ---------- the tick ----------
    def step(self, intent, opponent, match):
        self.tick += 1
        self.anim += 1
        self.feed(intent)
        self.invuln = max(0, self.invuln - 1)
        dt = settings.TICK
        self.held_back = self.wants_block(intent, opponent)
        self.blocking_pose = False

        if self.state in ("ko", "win"):
            self.fall(dt)
            return

        if self.state in ("hitstun", "blockstun"):
            self.timer -= 1
            if self.airborne:
                self.fall(dt)
            else:
                self.x += self.vx * dt
                self.vx *= 0.86
            if self.timer <= 0 and not self.airborne:
                self.state = "crouch" if intent.down else "idle"
                self.combo = 0 if self.state != "hitstun" else self.combo
            return

        if self.state == "knockdown":
            self.timer -= 1
            self.x += self.vx * dt
            self.vx *= 0.85
            if self.timer <= 0:
                self.state, self.timer = "getup", 10
                self.invuln = settings.WAKEUP_INVINCIBLE
            return

        if self.state == "getup":
            self.timer -= 1
            if self.timer <= 0:
                self.state = "idle"
                self.combo = 0
            return

        if self.state == "thrown":
            return                                  # the match moves her

        if self.state == "attack":
            self.move_frame += 1
            m = self.move
            if m.get("dash") and self.startup <= self.move_frame < self.startup + m["active"] and not self.connected:
                self.vx = self.facing * m["dash"]
            elif not self.airborne:
                self.vx = 0
            if m.get("wave") and self.move_frame == self.startup:
                match.spawn_wave(self)
            self.x += self.vx * dt
            if self.airborne:
                self.fall(dt)
            if self.connected and self.move_frame >= self.startup:     # chain into the next move
                for name in m.get("cancel", ()):
                    key = {"jab": "punch", "low": "punch", "kick": "kick", "sweep": "kick", "special": "special"}[name]
                    b = next((x for x in self.buffer if x[0] == key), None)
                    if not b:
                        continue
                    if name in ("low", "sweep") and not intent.down or name in ("jab", "kick") and intent.down:
                        continue
                    if name == "special" and self.meter < settings.SPECIAL_COST:
                        continue
                    self.buffer.remove(b)
                    self.start_move(name, b[2], match)
                    return
            if self.move_frame >= self.total_frames and not self.airborne:
                self.state = "crouch" if intent.down else "idle"
                self.move, self.move_name = None, ""
            return

        # ---- actionable: idle / walk / crouch / jump ----
        if not self.airborne:
            self.facing = 1 if opponent.x > self.x else -1
        if self.try_actions(intent, match):
            return
        if self.airborne:
            self.fall(dt)
            return
        if intent.jump:
            self.airborne = True
            self.state = "jump"
            self.vy = -self.stats["jump"]
            self.vx = intent.dx * self.stats["walk"] * 0.95
            match.event("jump", self, "")
            return
        if intent.down:
            self.state = "crouch"
            self.vx = 0
        elif intent.dx:
            self.state = "walk"
            back = intent.dx != self.facing
            self.vx = intent.dx * self.stats["walk"] * (0.75 if back else 1.0)
            self.x += self.vx * dt
        else:
            self.state = "idle"
            self.vx = 0
        self.blocking_pose = self.held_back and opponent.attacking_threat and abs(opponent.x - self.x) < 230

    def fall(self, dt):
        self.vy += settings.GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y >= settings.GROUND_Y:
            self.y = settings.GROUND_Y
            self.vy = 0
            self.airborne = False
            if self.launched or self.state == "ko":
                self.launched = False
                if self.state != "ko":
                    self.state, self.timer = "knockdown", settings.KNOCKDOWN_FRAMES
                self.vx *= 0.5
            elif self.state == "jump":
                self.state = "idle"
                self.vx = 0
            elif self.state == "attack" and self.move_name == "air":
                self.move_frame = max(self.move_frame, self.total_frames - self.move["recovery"])
                self.connected = True          # no more air hits once landed
            elif self.state == "attack":
                self.vx = 0

    # ---------- drawing ----------
    def pose(self):
        s = self.state
        if s == "attack":
            if self.move_frame < self.startup and self.move_name in ("kick", "sweep", "special"):
                return {"kick": "idle1", "sweep": "crouch", "special": "crouch"}[self.move_name]
            return self.move["pose"]
        if s == "hitstun" or s == "thrown":
            return "hurt"
        if s == "blockstun":
            return "crouch_block" if self.blocking_low else "block"
        if s in ("knockdown", "ko"):
            return "down" if not self.airborne else "hurt"
        if s == "getup":
            return "crouch"
        if s == "win":
            return "flex"
        if s == "jump" or self.airborne:
            return "jump"
        if s == "crouch":
            return "crouch_block" if self.blocking_pose else "crouch"
        if self.blocking_pose:
            return "block"
        if s == "walk":
            return "run" if (self.anim // 9) % 2 else "idle0"
        return "idle0" if (self.anim // 30) % 2 == 0 else "idle1"

    def art(self):
        """(animation row, frame) from the imported sprite sheet for the current state."""
        n = settings.SKIN_FRAMES[self.skin]
        s = self.state
        if s == "attack" and self.move:
            anim = "attack1" if self.move_name in ("jab", "low", "throw") else "attack2"
            k = int(n[anim] * self.move_frame / max(1, self.total_frames))
            return anim, min(n[anim] - 1, k)
        if s in ("hitstun", "thrown", "blockstun"):
            return "hit", (self.anim // 5) % n["hit"]
        if s in ("knockdown", "ko"):
            return "death", (2 if self.airborne else n["death"] - 1)
        if s == "getup":
            return "death", 2
        if self.airborne or s == "jump":
            return "jump", 0
        if s == "crouch":
            return "crouch", 0
        if s == "walk":
            return "run", (self.anim // 5) % n["run"]
        return "idle", (self.anim // 6) % n["idle"]

    def draw(self):
        anim, k = self.art()
        d = "r" if self.facing > 0 else "l"
        self.actor.image = f"{self.prefix}{self.skin}_{anim}_{k}_{d}"
        self.actor.midbottom = (self.x, self.y + 14)
        if self.invuln > 0 and self.state in ("getup", "idle", "walk", "crouch") and self.invuln % 4 < 2:
            return
        self.actor.draw()
