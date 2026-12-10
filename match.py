"""A best-of-3 match between two fighters: hit detection, blocking rules, throws, rounds.

The match does not draw anything and does not know who is human: it only asks each
controller for an Intent every tick. That is what lets the same code run the real game,
2-player versus, and thousands of headless training matches for the AI.
"""
import random

import settings


class Match:
    def __init__(self, fighters, controllers, clock, host=None, mode="arcade"):
        self.fighters = fighters
        self.controllers = controllers
        self.clock = clock
        self.host = host                      # the game: sounds, popups, shake (None when headless)
        self.mode = mode
        self.round_no = 1
        self.wins = [0, 0]
        self.waves = []
        self.freeze = 0
        self.ticks = 0
        self.winner = None                    # side index once the match is over
        self.round_winner = None
        self.streak = [0, 0]                  # on-beat attacks in a row (drives the music layers)
        self.combo_shown = [0, 0]
        self.combo_timer = [0, 0]
        self.stats = [dict(attacks=0, on_beat=0, hits=0, blocked=0, damage=0, max_combo=0, throws=0,
                           specials=0, counters=0, techs=0) for _ in range(2)]
        self.start_round()

    # ---------- flow ----------
    def start_round(self):
        for f in self.fighters:
            f.reset_round()
        self.waves = []
        self.timer = settings.ROUND_SECONDS * 60
        self.phase, self.phase_timer = "intro", 100
        self.round_winner = None
        self.say("round", f"ROUND {self.round_no}")

    def say(self, kind, text):
        if self.host:
            self.host.announce(kind, text)

    def event(self, kind, fighter, detail="", **info):
        side = fighter.side
        if kind == "move":
            self.stats[side]["attacks"] += 1
            if detail == "throw":
                self.stats[side]["throws"] += 1
            if detail == "special":
                self.stats[side]["specials"] += 1
        for c in self.controllers:
            if hasattr(c, "on_event"):
                c.on_event(kind, fighter, detail, self)
        if self.host:
            self.host.on_event(kind, fighter, detail, info)

    def judge_press(self, fighter, press_time):
        tier, _ = self.clock.judge(press_time)
        on_beat = tier != "MISS"
        side = fighter.side
        self.streak[side] = self.streak[side] + 1 if on_beat else 0
        if on_beat:
            self.stats[side]["on_beat"] += 1
            fighter.meter = min(settings.METER_MAX, fighter.meter + 2)
            self.event("onbeat", fighter, tier)
        return on_beat

    def spawn_wave(self, f):
        self.waves.append(dict(x=f.x + f.facing * 50, dir=f.facing, owner=f, frames=80))
        self.event("wave", f)

    # ---------- the tick ----------
    def step(self):
        self.ticks += 1
        for s in range(2):
            self.combo_timer[s] = max(0, self.combo_timer[s] - 1)
        if self.phase == "intro":
            self.phase_timer -= 1
            if self.phase_timer == 40:
                self.say("fight", "FIGHT!")
            if self.phase_timer <= 0:
                self.phase = "fight"
        if self.freeze > 0:
            self.freeze -= 1
            return
        a, b = self.fighters
        fighting = self.phase == "fight"
        intents = []
        for i, f in enumerate(self.fighters):
            other = self.fighters[1 - i]
            intent = self.controllers[i].read(f, other, self)
            if not fighting and self.phase != "over" and f.state not in ("ko", "win"):
                intent.buttons, intent.jump, intent.dx = [], False, 0
            if self.phase in ("ko", "over"):
                intent.buttons, intent.jump, intent.dx = [], False, 0
            intents.append(intent)
        a.step(intents[0], b, self)
        b.step(intents[1], a, self)
        if fighting:
            self.resolve(a, b, intents[1])
            self.resolve(b, a, intents[0])
            self.update_waves(intents)
        self.separate()
        if fighting:
            self.timer -= 1
            self.check_end()
        elif self.phase in ("ko", "timeup"):
            self.phase_timer -= 1
            if self.phase_timer == 60 and self.round_winner is not None:
                w = self.fighters[self.round_winner]
                if not w.airborne and w.state in ("idle", "walk", "crouch", "attack"):
                    w.state = "win"
            if self.phase_timer <= 0:
                self.next_round()

    def separate(self):
        a, b = self.fighters
        for f in self.fighters:
            f.x = max(settings.WALL_L, min(settings.WALL_R, f.x))
        if a.state in ("knockdown", "ko") or b.state in ("knockdown", "ko"):
            return
        gap = abs(a.x - b.x)
        if gap < 66 and abs(a.y - b.y) < 90:
            push = (66 - gap) / 2
            d = 1 if a.x < b.x else -1 if a.x > b.x else (1 if a.side == 0 else -1)
            a.x -= d * push
            b.x += d * push
            for f in self.fighters:
                if f.x < settings.WALL_L or f.x > settings.WALL_R:     # cornered: push the other one
                    over = (settings.WALL_L - f.x) if f.x < settings.WALL_L else (settings.WALL_R - f.x)
                    for g in self.fighters:
                        g.x += over
        for f in self.fighters:
            f.x = max(settings.WALL_L, min(settings.WALL_R, f.x))

    # ---------- hits ----------
    def resolve(self, att, dfn, dfn_intent):
        box = att.active_hitbox()
        if box is None or dfn.invuln > 0 or dfn.state in ("knockdown", "getup", "ko"):
            return
        if not box.colliderect(dfn.hurtbox()):
            return
        m = att.move
        att.connected = True
        if m["level"] == "throw":
            self.resolve_throw(att, dfn)
            return
        low_ok = dfn_intent.down
        level_ok = m["level"] == "mid" or (m["level"] == "low" and low_ok) or (m["level"] == "overhead" and not low_ok)
        if dfn.can_block() and not dfn.airborne and dfn.wants_block(dfn_intent, att) and level_ok:
            self.block(att, dfn, m, low_ok)
        else:
            self.hit(att, dfn, m)

    def block(self, att, dfn, m, low):
        dfn.state, dfn.timer = "blockstun", m["blockstun"]
        dfn.blocking_low = low
        dfn.vx = att.facing * m["knock"] * 0.7
        att.meter = min(settings.METER_MAX, att.meter + 2)
        dfn.meter = min(settings.METER_MAX, dfn.meter + 3)
        self.stats[dfn.side]["blocked"] += 1
        self.freeze = settings.HITSTOP_LIGHT
        self.event("block", dfn, att.move_name, attacker=att)

    def hit(self, att, dfn, m, damage_override=None):
        counter = dfn.state == "attack" and not dfn.in_recovery
        scale = max(0.4, 1 - settings.COMBO_SCALING * dfn.combo)
        dmg = damage_override or m["damage"] * att.stats["power"] * (settings.ON_BEAT_DAMAGE if att.on_beat else 1)
        dmg = max(1, round(dmg * scale * (1.2 if counter else 1)))
        dfn.hp -= dmg
        dfn.combo += 1
        att.meter = min(settings.METER_MAX, att.meter + (10 if att.on_beat else 6))
        dfn.meter = min(settings.METER_MAX, dfn.meter + 4)
        if m.get("knockdown") or dfn.airborne or dfn.hp <= 0:
            dfn.airborne, dfn.launched = True, True
            dfn.vy = -560 if dfn.vy >= -300 else dfn.vy
            dfn.vx = att.facing * m["knock"] * 0.8
            dfn.state, dfn.timer = "hitstun", 999
        else:
            dfn.state, dfn.timer = "hitstun", m["hitstun"] + (4 if counter else 0)
            dfn.vx = att.facing * m["knock"]
        if dfn.move:
            dfn.move, dfn.move_name = None, ""
        st = self.stats[att.side]
        st["hits"] += 1
        st["damage"] += dmg
        st["max_combo"] = max(st["max_combo"], dfn.combo)
        if counter:
            st["counters"] += 1
        self.combo_shown[att.side] = dfn.combo
        self.combo_timer[att.side] = 70
        self.freeze = settings.HITSTOP_HEAVY if dmg >= 9 or counter else settings.HITSTOP_LIGHT
        self.event("hit", att, att.move_name or "wave", damage=dmg, counter=counter, target=dfn,
                   on_beat=att.on_beat, combo=dfn.combo)
        if dfn.hp <= 0:
            self.ko(dfn)

    def resolve_throw(self, att, dfn):
        if dfn.airborne or dfn.state in ("hitstun", "blockstun"):
            return
        teched = any(b[0] == "throw" and dfn.tick - b[1] <= settings.THROW_TECH_WINDOW for b in dfn.buffer)
        if teched:
            for f, d in ((att, -att.facing), (dfn, att.facing)):
                f.state, f.timer, f.vx = "blockstun", 14, d * 420
                f.move, f.move_name = None, ""
            self.stats[dfn.side]["techs"] += 1
            self.event("tech", dfn)
            return
        att.facing = -att.facing                 # throw her over your shoulder
        self.hit(att, dfn, att.move)
        dfn.vx = att.facing * 380

    def update_waves(self, intents):
        for w in self.waves:
            w["x"] += w["dir"] * settings.WAVE_SPEED * settings.TICK
            w["frames"] -= 1
            dfn = self.fighters[1 - w["owner"].side]
            if dfn.invuln or dfn.airborne or dfn.state in ("knockdown", "getup", "ko") or abs(w["x"] - dfn.x) > 34:
                continue
            w["frames"] = 0
            m = settings.SPECIALS["krush"]
            intent = intents[dfn.side]
            if dfn.can_block() and dfn.wants_block(intent, w["owner"]) and intent.down:
                w["owner"].on_beat = False
                self.block(w["owner"], dfn, m, True)
            else:
                self.hit(w["owner"], dfn, m)
        self.waves = [w for w in self.waves if w["frames"] > 0 and settings.WALL_L - 40 < w["x"] < settings.WALL_R + 40]

    # ---------- rounds ----------
    def ko(self, loser):
        if self.phase != "fight":
            return
        loser.state = "ko"
        loser.airborne, loser.vy = True, -520
        self.round_winner = 1 - loser.side
        self.wins[self.round_winner] += 1
        self.phase, self.phase_timer = "ko", 170
        self.say("ko", "K.O.!")

    def check_end(self):
        if self.phase != "fight" or self.timer > 0:
            return
        a, b = self.fighters
        ra, rb = a.hp / a.stats["hp"], b.hp / b.stats["hp"]
        self.round_winner = None if abs(ra - rb) < 1e-6 else (0 if ra > rb else 1)
        if self.round_winner is not None:
            self.wins[self.round_winner] += 1
        else:                                    # a draw: both fighters take the round
            self.wins = [w + 1 for w in self.wins]
        self.phase, self.phase_timer = "timeup", 150
        self.say("ko", "TIME!")

    def next_round(self):
        if max(self.wins) >= settings.ROUNDS_TO_WIN:
            if self.wins[0] != self.wins[1]:
                self.winner = 0 if self.wins[0] > self.wins[1] else 1
            else:                                # still level: whoever dealt more damage
                self.winner = 0 if self.stats[0]["damage"] >= self.stats[1]["damage"] else 1
            self.phase = "over"
            w = self.fighters[self.winner]
            w.state = "win"
            self.event("match_over", w)
            return
        self.round_no += 1
        self.start_round()

    @property
    def seconds_left(self):
        return max(0, (self.timer + 59) // 60)


class Rng:
    """Seeded randomness for anything that must be repeatable in tests."""
    rnd = random.Random(1)
