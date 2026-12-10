"""PowerBar: combo, multiplier, score, FLEX MODE and the final rank (slide 6)."""
import settings


class PowerBar:
    def __init__(self):
        self.combo = 0
        self.max_combo = 0
        self.score = 0
        self.flex_beats = 0
        self.special = 0.0        # 0..1; full = the fighter's special move is ready
        self.counters = 0
        self.finishers = 0
        self.counts = {"PERFECT": 0, "GOOD": 0, "MISS": 0}
        self.errors = []          # signed timing errors, for calibration

    # ---------- attacks ----------
    def register_attack(self, tier, error):
        """Returns True when this attack triggers FLEX MODE."""
        self.counts[tier] += 1
        self.errors.append(error)
        if tier == "MISS":
            self.combo = 0
            return False
        if tier == "PERFECT":
            self.special = min(1.0, self.special + settings.POWER_PER_PERFECT)
            self.combo += 1
            self.max_combo = max(self.max_combo, self.combo)
            if self.combo % settings.FLEX_AT == 0:
                self.flex_beats = settings.FLEX_BEATS
                return True
        return False

    def got_hurt(self):
        self.combo //= 2          # hurts, but you don't lose everything

    def add_hit(self):
        self.score += settings.POINTS_PER_HIT * self.multiplier

    def add_kill(self):
        self.score += settings.POINTS_PER_KILL * self.multiplier

    def on_beat(self):
        if self.flex_beats > 0:
            self.flex_beats -= 1

    # ---------- read-outs ----------
    @property
    def flex(self):
        return self.flex_beats > 0

    @property
    def multiplier(self):
        if self.flex or self.combo >= settings.COMBO_X4:
            return 4
        return 2 if self.combo >= settings.COMBO_X2 else 1

    @property
    def special_ready(self):
        return self.special >= 1.0

    def add_points(self, points):
        self.score += points * self.multiplier

    @property
    def total(self):
        return sum(self.counts.values())

    @property
    def accuracy(self):
        if not self.total:
            return 0.0
        return (self.counts["PERFECT"] + 0.5 * self.counts["GOOD"]) / self.total

    @property
    def rank(self):
        a = self.accuracy
        return "S" if a >= 0.95 else "A" if a >= 0.85 else "B" if a >= 0.70 else "C"

    @property
    def mean_error_ms(self):
        hits = [e for e in self.errors if abs(e) <= settings.TIERS[-1][1]]
        return 1000 * sum(hits) / len(hits) if hits else 0.0
