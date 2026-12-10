"""The AI rival: she watches how you fight, names your style, and learns how to beat it.

    Telemetry  ->  StyleModel (trained classifier)  ->  Strategist (learning)  ->  AIController
    what you do     "you're a RUSHDOWN player, 72%"     "COUNTER worked best"     presses buttons

* Telemetry keeps a sliding window of your last few seconds and turns it into 8 numbers.
* StyleModel is a nearest-centroid classifier trained offline (tools/train_style_model.py)
  on thousands of seconds of scripted players; it outputs a probability for each style.
* Strategist is a multi-armed bandit per style: it tries counter-strategies, scores each by
  (damage dealt - damage taken), and keeps using what works. It remembers between matches.
* AIController plays with a human-like reaction delay: it only "sees" you as you were
  `react` frames ago, and it presses the same buttons a player would.
"""
import json
import math
import os
import random
from collections import deque

import settings
from fighter import Intent

FEATURES = ("attack_rate", "distance", "jump_rate", "block_ratio", "low_ratio", "throw_rate",
            "approach", "idle_ratio")


class Telemetry:
    """A sliding window over what one fighter (the subject) has been doing."""

    def __init__(self, subject_side, window=settings.TELEMETRY_WINDOW):
        self.side = subject_side
        self.size = int(window * 60)
        self.frames = deque(maxlen=self.size)     # (distance, approaching, idle, blocking, threatened)
        self.events = deque()                     # (tick, kind)

    def on_event(self, kind, fighter, detail, tick):
        if fighter.side != self.side:
            return
        if kind == "move":
            self.events.append((tick, "low" if detail in ("low", "sweep") else "throw" if detail == "throw" else "attack"))
        elif kind == "jump":
            self.events.append((tick, "jump"))

    def sample(self, me, other, tick):
        toward = 1 if other.x > me.x else -1
        moving = abs(me.vx) > 5 and not me.airborne
        approaching = moving and (me.vx > 0) == (toward > 0)
        idle = me.state in ("idle", "crouch") and not moving
        threatened = other.attacking_threat and abs(other.x - me.x) < 200
        blocking = me.state == "blockstun" or (threatened and me.held_back)
        self.frames.append((abs(other.x - me.x), approaching, idle, blocking, threatened))
        while self.events and tick - self.events[0][0] > self.size:
            self.events.popleft()

    @property
    def ready(self):
        return len(self.frames) >= self.size * 0.5

    def features(self):
        n = max(1, len(self.frames))
        secs = n / 60
        kinds = [k for _, k in self.events]
        attacks = sum(1 for k in kinds if k in ("attack", "low", "throw"))
        lows = sum(1 for k in kinds if k == "low")
        threatened = sum(1 for f in self.frames if f[4])
        return [
            attacks / secs / 3.0,
            sum(f[0] for f in self.frames) / n / 400.0,
            kinds.count("jump") / secs / 1.5,
            (sum(1 for f in self.frames if f[3]) / threatened) if threatened > 5 else 0.3,
            lows / attacks if attacks else 0.0,
            kinds.count("throw") / secs,
            sum(1 for f in self.frames if f[1]) / n,
            sum(1 for f in self.frames if f[2]) / n,
        ]


class StyleModel:
    """Nearest-centroid classifier with softmax confidence. Trained by tools/train_style_model.py."""

    def __init__(self, path=settings.MODEL_FILE):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, path)) as f:
            data = json.load(f)
        self.mean, self.std = data["mean"], data["std"]
        self.centroids = data["centroids"]
        self.temperature = data.get("temperature", 1.0)
        self.accuracy = data.get("cv_accuracy")

    def normalise(self, x):
        return [(v - m) / s for v, m, s in zip(x, self.mean, self.std)]

    def predict(self, x):
        z = self.normalise(x)
        d = {style: math.dist(z, c) for style, c in self.centroids.items()}
        e = {style: math.exp(-dist / self.temperature) for style, dist in d.items()}
        total = sum(e.values())
        return {style: v / total for style, v in e.items()}


class Strategist:
    """One multi-armed bandit per style: which strategy beats this kind of player?"""

    def __init__(self, explore, memory_path=None):
        self.explore = explore
        self.memory_path = memory_path
        self.q = {s: {t: 0.0 for t in settings.STRATEGIES} for s in settings.STYLES}
        self.n = {s: {t: 0 for t in settings.STRATEGIES} for s in settings.STYLES}
        for style, plan in settings.COUNTER_PLAN.items():
            self.q[style][plan] = 0.3                      # the designer's hint: try this first
        if memory_path:
            self.load()

    def choose(self, style):
        if random.random() < self.explore:
            return random.choice(settings.STRATEGIES)
        row = self.q[style]
        return max(row, key=row.get)

    def update(self, style, strategy, reward):
        self.n[style][strategy] += 1
        k = self.n[style][strategy]
        self.q[style][strategy] += (reward - self.q[style][strategy]) / min(k + 1, 8)

    def load(self):
        try:
            with open(self.memory_path) as f:
                data = json.load(f)
            for s in settings.STYLES:
                for t in settings.STRATEGIES:
                    self.q[s][t] = data["q"][s][t]
                    self.n[s][t] = data["n"][s][t]
        except (OSError, KeyError, ValueError):
            pass

    def save(self):
        if not self.memory_path:
            return
        os.makedirs(os.path.dirname(self.memory_path), exist_ok=True)
        with open(self.memory_path, "w") as f:
            json.dump({"q": self.q, "n": self.n}, f, indent=1)


# How each strategy plays: preferred distance, chance to block, throw, go low, jump in, anti-air
# guard = chance to hold block *before* an attack comes (jabs are faster than reactions)
STRATEGY_STYLE = {
    "PRESSURE": dict(dist=70, block=0.45, guard=0.15, throw=0.2, low=0.3, jump=0.45, aa=0.3, punish=0.6, rush=1.6),
    "COUNTER": dict(dist=120, block=0.95, guard=0.75, throw=0.05, low=0.2, jump=0.02, aa=0.5, punish=0.95, rush=0.6),
    "GRAPPLER": dict(dist=60, block=0.55, guard=0.3, throw=0.55, low=0.45, jump=0.15, aa=0.3, punish=0.6, rush=1.2),
    "ANTI-AIR": dict(dist=150, block=0.65, guard=0.4, throw=0.1, low=0.2, jump=0.0, aa=0.97, punish=0.7, rush=0.8),
    "LOW GUARD": dict(dist=110, block=0.8, guard=0.65, throw=0.1, low=0.3, jump=0.35, aa=0.3, punish=0.7, rush=0.9),
    "BALANCED": dict(dist=100, block=0.6, guard=0.4, throw=0.2, low=0.3, jump=0.08, aa=0.5, punish=0.7, rush=1.0),
}


class AIController:
    human = False

    def __init__(self, level=2, learn=True, memory=True, model=None, fixed_strategy=None):
        self.level = settings.AI_LEVELS[level]
        here = os.path.dirname(os.path.abspath(__file__))
        mem = os.path.join(here, settings.MEMORY_FILE) if memory else None
        self.model = model or StyleModel()
        self.strategist = Strategist(self.level["explore"] if learn else 0.0, mem)
        self.learn = learn
        self.fixed = fixed_strategy
        self.telemetry = None
        self.read = self._read
        self.probs = {s: 1 / len(settings.STYLES) for s in settings.STYLES}
        self.style = "BALANCED"
        self.strategy = fixed_strategy or "BALANCED"
        self.history = deque(maxlen=60)          # delayed view of the opponent
        self.blocking_for = None
        self.block_decision = {}
        self.wait = 0
        self.guarding = 0
        self.guard_low = False
        self.dmg_dealt = self.dmg_taken = 0
        self.last_read = self.last_adapt = 0
        self.log = []                              # rows for the match log (read by the game)
        self.jam_until = 0                         # SIGNAL JAMMER bonus: her read is scrambled until this tick
        self.pending = None

    # ---------- learning ----------
    def on_event(self, kind, fighter, detail, match):
        if self.telemetry:
            self.telemetry.on_event(kind, fighter, detail, match.ticks)

    def think(self, me, opp, match):
        t = match.ticks
        if self.telemetry is None:
            self.side = me.side
            self.telemetry = Telemetry(opp.side)
            self.hp_seen = (me.hp, opp.hp)
        self.telemetry.sample(opp, me, t)
        # damage bookkeeping for the reward
        my_hp, opp_hp = self.hp_seen
        if me.hp < my_hp:
            self.dmg_taken += my_hp - me.hp
        if opp.hp < opp_hp:
            self.dmg_dealt += opp_hp - opp.hp
        self.hp_seen = (me.hp, opp.hp)

        if t < self.jam_until:                     # jammed: she sees noise instead of you
            if t % 15 == 0:
                noise = [random.random() for _ in settings.STYLES]
                self.probs = {st: v / sum(noise) for st, v in zip(settings.STYLES, noise)}
                self.style = random.choice(settings.STYLES)
            return
        if t - self.last_read >= settings.READ_EVERY * 60 and self.telemetry.ready:
            self.last_read = t
            self.probs = self.model.predict(self.telemetry.features())
            self.style = max(self.probs, key=self.probs.get)
        if t - self.last_adapt >= settings.ADAPT_EVERY * 60 and self.telemetry.ready and not self.fixed:
            self.last_adapt = t
            reward = (self.dmg_dealt - self.dmg_taken) / 20.0
            if self.learn:
                self.strategist.update(self.style, self.strategy, reward)
            self.dmg_dealt = self.dmg_taken = 0
            self.strategy = self.strategist.choose(self.style)
            self.log.append(dict(t=round(t / 60, 1), style=self.style, conf=round(self.probs[self.style], 2),
                                 strategy=self.strategy, reward=round(reward, 2),
                                 **{f: round(v, 3) for f, v in zip(FEATURES, self.telemetry.features())}))

    # ---------- playing ----------
    def snapshot(self, opp):
        return dict(x=opp.x, airborne=opp.airborne, vy=opp.vy, vx=opp.vx,
                    threat=opp.attacking_threat, recovery=opp.in_recovery and not opp.connected,
                    level=opp.move["level"] if opp.move else None, move=opp.move_name,
                    state=opp.state, down=opp.crouching)

    def _read(self, me, opp, match):
        self.history.append(self.snapshot(opp))
        intent = Intent()
        if match.phase != "fight":
            return intent
        self.think(me, opp, match)
        seen = self.history[max(0, len(self.history) - 1 - self.level["react"])]
        st = STRATEGY_STYLE[self.strategy]
        dist = abs(seen["x"] - me.x)
        toward = 1 if seen["x"] > me.x else -1
        rnd = random.random
        now = match.clock.now()

        press = lambda b: intent.buttons.append((b, now))  # noqa: E731
        if me.state == "blockstun":
            intent.dx, intent.down = -toward, me.blocking_low
            return intent
        if me.state == "attack" and me.connected:            # chain: jab -> kick -> special
            if me.move_name == "jab" and rnd() < 0.5:
                press("kick")
            elif me.move_name == "low" and rnd() < 0.35:
                intent.down = True
                press("kick")
            elif me.move_name == "kick" and me.meter >= settings.SPECIAL_COST and rnd() < 0.3:
                press("special")
            return intent
        if me.state == "jump":
            if me.vy > -200 and dist < 130 and rnd() < 0.35:
                press("kick")
            return intent
        if not me.actionable:
            return intent
        self.wait -= 1
        self.guarding -= 1

        # she saw an attack coming: block it (low attacks need a crouch-block)
        if seen["threat"] and dist < 210:
            key = (match.round_no, seen["move"], int(match.ticks / 20))
            if key not in self.block_decision:
                self.block_decision[key] = rnd() < st["block"] * self.level["block"] / 0.6
            if self.block_decision[key]:
                intent.dx = -toward
                intent.down = seen["level"] == "low" or (self.strategy == "LOW GUARD" and seen["level"] != "overhead")
                return intent

        # anti-air: she saw you jump at her
        if seen["airborne"] and dist < 230 and (seen["vx"] * toward < 0 or dist < 120) and rnd() < st["aa"] * 0.25:
            if me.name == "nova" and me.meter >= settings.SPECIAL_COST and dist < 150:
                press("special")
            elif dist < 140:
                press("kick" if rnd() < 0.6 else "punch")
            else:
                intent.dx = -toward
            return intent

        # punish an attack that missed
        if seen["recovery"] and dist < 125 and rnd() < st["punish"] * 0.35:
            press("punch" if dist < 95 else "kick")
            return intent

        # specials from range
        if me.meter >= settings.SPECIAL_COST and rnd() < 0.02 * st["rush"]:
            if me.name == "krush" and dist > 200 or me.name == "blitz" and 180 < dist < 520:
                press("special")
                return intent

        # attack, preferably on the beat: she fights to the music, so you can read her
        if dist < 108 and self.wait <= 0 and rnd() < 0.14 * (0.5 + self.level["aggression"]) * st["rush"]:
            phase = match.clock.phase()
            if phase < 0.1 or phase > 0.9 or rnd() < 0.35:
                self.wait = random.randint(5, 16)
                self.guarding = 0
                if dist < 72 and rnd() < st["throw"] * (1.6 if seen["state"] in ("idle", "crouch") else 0.6):
                    press("throw")
                elif rnd() < st["low"]:
                    intent.down = True
                    press("kick" if rnd() < 0.35 else "punch")
                else:
                    press("punch" if rnd() < 0.6 else "kick")
                return intent

        # guard: up close, hold block in advance
        if dist < 135 and self.guarding <= -12:
            if rnd() < st["guard"] * self.level["block"] / 0.6:
                self.guarding = random.randint(14, 30)
                self.guard_low = self.strategy == "LOW GUARD" or (seen["down"] and rnd() < 0.6)
        if self.guarding > 0:
            intent.dx, intent.down = -toward, self.guard_low
            return intent

        # footsies: walk to her favourite distance; jump in on runners
        want = st["dist"]
        if dist > want + 25:
            intent.dx = toward
        elif dist < want - 25 and dist < 200:
            intent.dx = -toward
        retreating = seen["vx"] * toward > 0 and not seen["airborne"]
        if 150 < dist < 320 and rnd() < st["jump"] * (0.06 if retreating else 0.02):
            intent.jump, intent.dx = True, toward
        return intent

