"""OFFBEAT, a rhythm brawler in Pygame Zero.

Week 1 build: window, fighter, gravity and double jump, and a beat clock
that plays the song and judges every jump as PERFECT / GOOD / MISS.

Run:  pgzrun main.py     (or: python main.py)
"""
import time

import pgzrun  # noqa: F401  (lets `python main.py` work too)

import settings
from beat import BeatClock
from fighter import Fighter

TITLE = settings.TITLE
WIDTH = settings.WIDTH
HEIGHT = settings.HEIGHT


class Popup:
    """A judgement word that floats up and fades out."""

    def __init__(self, text, pos, colour):
        self.text, self.x, self.y, self.colour = text, pos[0], pos[1], colour
        self.age = 0.0

    def update(self, dt):
        self.age += dt
        self.y -= 60 * dt

    @property
    def alive(self):
        return self.age < 0.6


class Game:
    def __init__(self):
        self.clock = BeatClock()
        self.reset()
        self.state = "MENU"

    def reset(self):
        self.fighter = Fighter()
        self.popups = []
        self.pulse = 0.0
        self.counts = {"PERFECT": 0, "GOOD": 0, "MISS": 0}
        self.errors = []   # signed timing errors, for calibration

    # ---------- state changes ----------
    def start(self):
        self.reset()
        self.state = "PLAY"
        self.clock.start()

    def finish(self):
        self.clock.stop()
        self.state = "RESULTS"

    def to_menu(self):
        self.clock.stop()
        self.state = "MENU"

    # ---------- results maths ----------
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

    # ---------- input ----------
    def jump(self, at):
        if not self.fighter.jump():
            return
        tier, error = self.clock.judge(at)
        self.counts[tier] += 1
        self.errors.append(error)
        self.popups.append(Popup(tier + "!", self.fighter.actor.midtop, settings.JUDGE_COLOURS[tier]))
        getattr(sounds, tier.lower()).play()  # noqa: F821  (Pygame Zero built-in)
        sounds.jump.play()  # noqa: F821

    def nudge_offset(self, seconds):
        self.clock.offset = round(self.clock.offset + seconds, 3)

    # ---------- per frame ----------
    def update(self, dt):
        if self.state != "PLAY":
            return
        self.clock.resync()
        if self.clock.new_beat():
            self.pulse = 1.0
        self.pulse = max(0.0, self.pulse - dt * 4)
        self.fighter.update(dt, keyboard)  # noqa: F821
        for p in self.popups:
            p.update(dt)
        self.popups = [p for p in self.popups if p.alive]
        if self.clock.song_time() > settings.SONG_LENGTH + 0.5:
            self.finish()


game = Game()


# ===================== Pygame Zero hooks =====================
def update(dt):
    game.update(dt)


def on_key_down(key):
    at = time.perf_counter()   # stamp the press before doing anything else
    if game.state == "MENU":
        if key in (keys.SPACE, keys.RETURN):  # noqa: F821
            game.start()
    elif game.state == "PLAY":
        if key in (keys.SPACE, keys.UP, keys.W):  # noqa: F821
            game.jump(at)
        elif key == keys.LEFTBRACKET:  # noqa: F821
            game.nudge_offset(-0.01)
        elif key == keys.RIGHTBRACKET:  # noqa: F821
            game.nudge_offset(+0.01)
        elif key == keys.ESCAPE:  # noqa: F821
            game.to_menu()
    elif game.state == "RESULTS":
        if key in (keys.SPACE, keys.RETURN):  # noqa: F821
            game.to_menu()


def lerp_colour(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw():
    screen.fill(lerp_colour(settings.BG_DARK, settings.BG_PULSE, game.pulse))  # noqa: F821
    {"MENU": draw_menu, "PLAY": draw_play, "RESULTS": draw_results}[game.state]()


def draw_floor():
    screen.draw.filled_rect(  # noqa: F821
        Rect(0, settings.GROUND_Y, WIDTH, HEIGHT - settings.GROUND_Y), settings.FLOOR)  # noqa: F821
    screen.draw.line((0, settings.GROUND_Y), (WIDTH, settings.GROUND_Y), settings.NEON_PINK)  # noqa: F821


def draw_menu():
    draw_floor()
    d = screen.draw  # noqa: F821
    d.text("OFFBEAT", center=(WIDTH / 2, 150), fontsize=110, color=settings.NEON_PINK,
           owidth=1, ocolor=settings.NEON_CYAN)
    d.text("Neon City lost the beat.", center=(WIDTH / 2, 230), fontsize=34, color=settings.WHITE)
    blink = int(time.perf_counter() * 2) % 2 == 0
    if blink:
        d.text("> PRESS SPACE <", center=(WIDTH / 2, 310), fontsize=40, color=settings.GOLD)
    d.text("A / D or arrows: move     SPACE / W / UP: jump on the beat     [ ]: audio offset     ESC: quit",
           center=(WIDTH / 2, 420), fontsize=22, color=settings.GREY)


def draw_beat_ring():
    """The ring shrinks onto the fighter and lands on every beat."""
    phase = game.clock.phase()
    radius = 34 + 90 * (1 - phase)
    centre = game.fighter.actor.center
    colour = settings.GOLD if phase > 0.8 or phase < 0.1 else settings.NEON_CYAN
    screen.draw.circle(centre, radius, colour)  # noqa: F821
    screen.draw.circle(centre, radius + 1, colour)  # noqa: F821


def draw_beat_track():
    """Notes slide in from both sides and meet in the middle on the beat."""
    cx, y, gap = WIDTH / 2, settings.GROUND_Y + 38, 110
    beats_now = game.clock.song_time() / game.clock.spb
    screen.draw.circle((cx, y), 16, settings.WHITE)  # noqa: F821
    first = int(beats_now)
    for b in range(first, first + 5):
        dist = (b - beats_now) * gap
        if dist < -4:
            continue
        colour = settings.GOLD if b % 4 == 0 else settings.NEON_PINK
        for x in (cx - dist, cx + dist):
            screen.draw.filled_circle((x, y), 9, colour)  # noqa: F821


def draw_hud():
    d = screen.draw  # noqa: F821
    c = game.counts
    d.text(f"PERFECT {c['PERFECT']}   GOOD {c['GOOD']}   MISS {c['MISS']}",
           topleft=(16, 12), fontsize=28, color=settings.WHITE)
    beat = max(0, game.clock.beat_number())
    d.text(f"{settings.BPM} BPM   bar {beat // 4 + 1}  beat {beat % 4 + 1}",
           topright=(WIDTH - 16, 12), fontsize=28, color=settings.NEON_CYAN)
    d.text(f"offset {game.clock.offset * 1000:+.0f} ms   avg error {game.mean_error_ms:+.0f} ms",
           topright=(WIDTH - 16, 42), fontsize=20, color=settings.GREY)


def draw_play():
    draw_floor()
    draw_beat_track()
    draw_beat_ring()
    game.fighter.draw()
    for p in game.popups:
        screen.draw.text(p.text, center=(p.x, p.y), fontsize=32, color=p.colour)  # noqa: F821
    draw_hud()


def draw_results():
    d = screen.draw  # noqa: F821
    c = game.counts
    d.text("RESULTS", center=(WIDTH / 2, 90), fontsize=70, color=settings.NEON_PINK)
    d.text(f"ACCURACY  {game.accuracy * 100:.0f}%", center=(WIDTH / 2, 190), fontsize=40, color=settings.WHITE)
    d.text(f"PERFECT {c['PERFECT']}    GOOD {c['GOOD']}    MISS {c['MISS']}",
           center=(WIDTH / 2, 245), fontsize=30, color=settings.WHITE)
    d.text(f"RANK  {game.rank}", center=(WIDTH / 2, 320), fontsize=80, color=settings.GOLD)
    err = game.mean_error_ms
    if abs(err) > 20:
        hint = f"You hit {abs(err):.0f} ms {'late' if err > 0 else 'early'} on average: " \
               f"try offset {game.clock.offset * 1000 + err:+.0f} ms"
        d.text(hint, center=(WIDTH / 2, 400), fontsize=24, color=settings.GREY)
    d.text("SPACE: back to menu", center=(WIDTH / 2, 470), fontsize=26, color=settings.NEON_CYAN)


pgzrun.go()
