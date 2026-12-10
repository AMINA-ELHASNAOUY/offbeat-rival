"""OFFBEAT, a rhythm brawler in Pygame Zero.

Neon City lost the beat. Shoot on the beat to bring the music back:
the bass returns at combo 10, the lead melody at 25, FLEX MODE at 50.

Run:  pgzrun main.py     (or: python main.py)
"""
import json
import math
import os
import random
import time

import pgzrun  # noqa: F401  (lets `python main.py` work too)
import pygame
from pgzero.actor import Actor
from pgzero.rect import Rect

import settings
from beat import BeatClock
from bullets import PlayerBullet
from effects import Effects
from fighter import Fighter
from layers import Layers
from powerbar import PowerBar
from spawner import Spawner

TITLE = settings.TITLE
WIDTH = settings.WIDTH
HEIGHT = settings.HEIGHT
HERE = os.path.dirname(os.path.abspath(__file__))


def load_highscore():
    try:
        with open(os.path.join(HERE, settings.HIGHSCORE_FILE)) as f:
            return int(json.load(f).get("best", 0))
    except (OSError, ValueError):
        return 0


def save_highscore(score):
    try:
        with open(os.path.join(HERE, settings.HIGHSCORE_FILE), "w") as f:
            json.dump({"best": score}, f)
    except OSError:
        pass


class City:
    """Background skyline. Its windows light up as each music layer comes back."""

    def __init__(self):
        rnd = random.Random(4)
        self.buildings, self.windows = [], []
        x = 0
        while x < WIDTH:
            w, h = rnd.randint(60, 120), rnd.randint(120, 330)
            self.buildings.append(Rect(x, settings.GROUND_Y - h, w, h))
            for wy in range(settings.GROUND_Y - h + 14, settings.GROUND_Y - 20, 22):
                for wx in range(x + 10, x + w - 14, 18):
                    if rnd.random() < 0.6:
                        self.windows.append((Rect(wx, wy, 8, 10), rnd.randint(0, 2)))
            x += w + rnd.randint(4, 20)

    def draw(self, screen, layers_on):
        for b in self.buildings:
            screen.draw.filled_rect(b, (24, 12, 48))
        colours = tuple(tuple(int(c * 0.7) for c in col) for col in (settings.NEON_PINK, settings.NEON_CYAN, settings.GOLD))
        for rect, group in self.windows:
            lit = group < layers_on
            screen.draw.filled_rect(rect, colours[group] if lit else (34, 20, 60))


class Game:
    def __init__(self):
        self.clock = BeatClock()
        self.layers = Layers()
        self.city = City()
        self.platforms = [Actor("platform", topleft=p) for p in settings.PLATFORMS]
        self.best = load_highscore()
        self.reset()
        self.state = "MENU"
        self.state_time = time.perf_counter()

    def reset(self):
        self.fighter = Fighter()
        self.glitches = []
        self.bullets = []
        self.enemy_bullets = []
        self.effects = Effects()
        self.power = PowerBar()
        self.spawner = Spawner()
        self.notes = []                 # (song time, note index): kill melody, quantised to the beat
        self.kill_streak = 0
        self.last_shot = 0.0
        self.pulse = 0.0
        self.banner_text = ("", "")
        self.banner_time = 0.0
        self.layers_on = {name: name == "DRUMS" for name in self.layers.names}
        self.won = False
        self.new_best = False

    # ---------- small helpers used by other classes ----------
    def play(self, name):
        getattr(sounds, name).play()  # noqa: F821  (Pygame Zero built-in)

    def banner(self, title, subtitle):
        self.banner_text = (title, subtitle)
        self.banner_time = 2.0

    # ---------- state changes ----------
    def start(self):
        self.reset()
        self.state = "PLAY"
        pygame.mouse.set_visible(False)
        self.layers.start()
        self.clock.start()

    def finish(self, won):
        self.won = won
        self.layers.stop()
        self.clock.stop()
        pygame.mouse.set_visible(True)
        if self.power.score > self.best:
            self.best = self.power.score
            self.new_best = True
            save_highscore(self.best)
        self.state = "RESULTS"
        self.state_time = time.perf_counter()

    def to_menu(self):
        self.layers.stop()
        self.clock.stop()
        pygame.mouse.set_visible(True)
        self.state = "MENU"

    # ---------- actions ----------
    def shoot(self, at):
        if at - self.last_shot < settings.SHOT_COOLDOWN:
            return
        self.last_shot = at
        tier, error = self.clock.judge(at)
        started_flex = self.power.register_shot(tier, error)
        if tier == "MISS":
            self.kill_streak = 0

        gx, gy = self.fighter.gun
        ax, ay = self.fighter.aim
        base = math.atan2(ay - gy, ax - gx)
        spread = math.radians(settings.FAN_DEGREES)
        angles = (base - spread, base, base + spread) if tier == "PERFECT" else (base,)
        for a in angles:
            self.bullets.append(PlayerBullet(gx, gy, a, tier, pierce=self.power.flex))

        self.play("shoot")
        self.play(tier.lower())
        self.effects.popup(tier + "!", (self.fighter.actor.x, self.fighter.actor.top - 14),
                           settings.JUDGE_COLOURS[tier], size=28, life=0.45)
        if started_flex:
            self.play("flex")
            self.effects.kick(12)
            self.effects.burst(self.fighter.actor.center, settings.GOLD, n=40, speed=420)
            self.effects.popup("FLEX MODE!", (WIDTH / 2, HEIGHT / 2 - 40), settings.GOLD, size=80, life=1.2)

    def jump(self, at):
        if not self.fighter.jump():
            return
        self.play("jump")
        tier, _ = self.clock.judge(at)
        if tier == "PERFECT":                 # on-beat jumps look cool, but never punish a dodge
            self.effects.burst(self.fighter.actor.midbottom, settings.NEON_CYAN, n=8, speed=150)

    def hurt(self):
        if not self.fighter.hurt():
            return
        self.power.got_hurt()
        self.kill_streak = 0
        self.play("hurt")
        self.effects.kick(10)
        self.effects.burst(self.fighter.actor.center, settings.NEON_PINK, n=20)
        if self.fighter.dead:
            self.finish(won=False)

    def kill(self, g):
        g.dead = True
        self.power.add_kill()
        self.play("kill")
        self.effects.kick(4)
        self.effects.burst(g.actor.center, g.colour, n=22, speed=320)
        self.effects.popup(f"+{settings.POINTS_PER_KILL * self.power.multiplier}", g.actor.midtop, settings.WHITE, 24)
        # the city sings back: each kill in a chain plays the next note, landing on the beat grid
        self.notes.append((self.clock.next_grid(2), self.kill_streak % 8))
        self.kill_streak += 1
        g.on_death(self)

    # ---------- per frame ----------
    def update(self, dt):
        if self.state != "PLAY":
            return
        for beat in self.clock.new_beats():
            self.pulse = 1.0
            self.power.on_beat()
            self.spawner.on_beat(beat, self)
            for g in list(self.glitches):
                g.on_beat(beat, self)

        self.update_layers(dt)
        self.fighter.update(dt, keyboard, self.platforms)  # noqa: F821
        for g in self.glitches:
            g.update(dt)
        self.update_bullets(dt)

        if self.state != "PLAY":            # we may have just died
            return
        t = self.clock.song_time()
        while self.notes and self.notes[0][0] <= t:
            self.play(f"note_{self.notes.pop(0)[1]}")

        self.effects.update(dt)
        self.pulse = max(0.0, self.pulse - dt * 4)
        self.banner_time = max(0.0, self.banner_time - dt)
        if t > settings.SONG_LENGTH + 0.5:
            self.finish(won=True)

    def update_layers(self, dt):
        self.layers.set_combo(self.power.combo, self.power.flex)
        for name in self.layers.names:
            now_on = self.layers.is_on(name)
            if now_on != self.layers_on[name]:
                self.layers_on[name] = now_on
                text, colour = (f"{name} IS BACK!", settings.NEON_CYAN) if now_on else (f"{name} LOST", settings.GREY)
                self.effects.popup(text, (WIDTH / 2, 120), colour, size=44, life=1.2)
        self.layers.update(dt)

    def update_bullets(self, dt):
        for b in self.bullets:
            b.update(dt)
            for g in self.glitches:
                if g.dead or g in b.already_hit or not g.actor.collidepoint(b.pos):
                    continue
                self.power.add_hit()
                self.effects.burst(b.pos, g.colour, n=5, speed=150)
                if g.hit(1):
                    self.kill(g)
                if b.pierce:
                    b.already_hit.add(g)
                else:
                    b.dead = True
                    break

        for b in self.enemy_bullets:
            b.update(dt)
            if self.fighter.actor.collidepoint(b.pos):
                b.dead = True
                self.hurt()

        for g in self.glitches:
            if not g.harmless and not g.dead and g.actor.colliderect(self.fighter.actor):
                self.hurt()

        self.bullets = [b for b in self.bullets if not b.dead]
        self.enemy_bullets = [b for b in self.enemy_bullets if not b.dead]
        self.glitches = [g for g in self.glitches if not g.dead]

    def demo_key(self, key):
        """Presentation shortcuts (settings.DEMO_KEYS): show every feature in a short demo."""
        spawn = {keys.K_1: "blip", keys.K_2: "bouncer", keys.K_3: "shooter", keys.K_4: "splitter"}  # noqa: F821
        if key in spawn:
            self.spawner.spawn(spawn[key], self)
        elif key == keys.K_5:  # noqa: F821  +10 combo: hear the next music layer come back
            self.power.combo += 10
            self.power.max_combo = max(self.power.max_combo, self.power.combo)
        elif key == keys.K_6:  # noqa: F821  FLEX MODE now
            self.power.combo = max(self.power.combo, settings.FLEX_AT)
            self.power.flex_beats = settings.FLEX_BEATS
            self.play("flex")
            self.effects.kick(12)
            self.effects.popup("FLEX MODE!", (WIDTH / 2, HEIGHT / 2 - 40), settings.GOLD, size=80, life=1.2)
        elif key == keys.K_0:  # noqa: F821  end the song now (win)
            self.finish(won=True)

    def nudge_offset(self, seconds):
        self.clock.offset = round(self.clock.offset + seconds, 3)


game = Game()


# ===================== Pygame Zero hooks =====================
def update(dt):
    game.update(min(dt, 1 / 20))      # a slow frame never teleports anything


def on_mouse_move(pos):
    game.fighter.aim = pos


def on_mouse_down(pos, button):
    at = time.perf_counter()
    if game.state == "PLAY" and button == mouse.LEFT:  # noqa: F821
        game.fighter.aim = pos
        game.shoot(at)
    elif game.state == "MENU":
        game.start()
    elif game.state == "RESULTS" and at - game.state_time > 1.0:
        game.to_menu()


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
        elif settings.DEMO_KEYS:
            game.demo_key(key)
    elif game.state == "RESULTS" and at - game.state_time > 1.0:
        if key in (keys.SPACE, keys.RETURN):  # noqa: F821
            game.to_menu()


# ===================== drawing =====================
def lerp_colour(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def layers_lit():
    return sum(1 for on in game.layers_on.values() if on) if game.state == "PLAY" else 3


def draw():
    peak = settings.BG_FLEX if game.power.flex and game.state == "PLAY" else settings.BG_PULSE
    screen.fill(lerp_colour(settings.BG_DARK, peak, game.pulse))  # noqa: F821
    game.city.draw(screen, layers_lit())  # noqa: F821
    draw_floor()
    {"MENU": draw_menu, "PLAY": draw_play, "RESULTS": draw_results}[game.state]()
    game.effects.apply_shake(screen)  # noqa: F821


def draw_floor():
    screen.draw.filled_rect(Rect(0, settings.GROUND_Y, WIDTH, HEIGHT - settings.GROUND_Y), settings.FLOOR)  # noqa: F821
    screen.draw.line((0, settings.GROUND_Y), (WIDTH, settings.GROUND_Y), settings.NEON_PINK)  # noqa: F821
    for p in game.platforms:
        p.draw()


def draw_heart(x, y, size, colour):
    surf = screen.surface  # noqa: F821
    r = size // 4
    pygame.draw.circle(surf, colour, (x - r, y), r + 1)
    pygame.draw.circle(surf, colour, (x + r, y), r + 1)
    pygame.draw.polygon(surf, colour, [(x - 2 * r - 1, y + 1), (x + 2 * r + 1, y + 1), (x, y + 2 * r + 4)])


def shade(rect, alpha=190):
    """Dark see-through box so text stays readable over the city."""
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    layer.fill((8, 4, 20, alpha))
    screen.surface.blit(layer, rect.topleft)  # noqa: F821


def panel(text, center, colour, size):
    screen.draw.text(text, center=center, fontsize=size, color=colour, owidth=1, ocolor=(0, 0, 0))  # noqa: F821


def draw_menu():
    d = screen.draw  # noqa: F821
    shade(Rect(60, 50, WIDTH - 120, 420))
    panel("OFFBEAT", (WIDTH / 2, 120), settings.NEON_PINK, 120)
    panel("Neon City lost the beat. Shoot on it to bring the music back.", (WIDTH / 2, 200), settings.WHITE, 30)
    if int(time.perf_counter() * 2) % 2 == 0:
        panel("> PRESS SPACE OR CLICK <", (WIDTH / 2, 275), settings.GOLD, 42)
    rows = (
        "MOUSE aim   ·   CLICK shoot on the beat   ·   A/D move   ·   SPACE jump   ·   S drop down",
        "combo 10: BASS comes back   ·   25: LEAD comes back   ·   50: FLEX MODE",
        "[ ] audio offset   ·   ESC menu",
    )
    for i, row in enumerate(rows):
        d.text(row, center=(WIDTH / 2, 345 + i * 28), fontsize=22, color=settings.WHITE, owidth=0.6, ocolor=(0, 0, 0))
    panel(f"BEST {game.best:06d}", (WIDTH / 2, 505), settings.NEON_CYAN, 28)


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


def draw_crosshair():
    """Your eyes are on the enemies, so the crosshair also shows the beat: it closes and turns gold."""
    phase = game.clock.phase()
    x, y = game.fighter.aim
    r = 10 + 18 * (1 - phase)
    near = phase > 0.8 or phase < 0.1
    colour = settings.GOLD if near else settings.WHITE
    d = screen.draw  # noqa: F821
    d.circle((x, y), r, colour)
    d.circle((x, y), 7, colour)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.line((x + dx * 3, y + dy * 3), (x + dx * 6, y + dy * 6), colour)


def draw_hud():
    d = screen.draw  # noqa: F821
    p = game.power
    for i in range(settings.HEARTS):
        draw_heart(28 + i * 34, 22, 22, settings.NEON_PINK if i < game.fighter.hearts else (70, 50, 90))
    d.text(f"SCORE {p.score:06d}", topleft=(16, 46), fontsize=30, color=settings.WHITE, owidth=0.8, ocolor=(0, 0, 0))

    # music layers: the heart of the "bring the beat back" idea
    x = WIDTH / 2 - 135
    for name in game.layers.names:
        on = game.layers_on[name]
        box = Rect(int(x), 12, 84, 26)
        d.filled_rect(box, settings.NEON_CYAN if on else (40, 30, 60))
        d.text(name, center=box.center, fontsize=20, color=(10, 5, 25) if on else settings.GREY)
        x += 92

    combo_colour = settings.GOLD if p.flex else settings.WHITE
    d.text(f"COMBO {p.combo}  x{p.multiplier}", topright=(WIDTH - 16, 10), fontsize=30,
           color=combo_colour, owidth=0.8, ocolor=(0, 0, 0))
    bar = Rect(WIDTH - 196, 42, 180, 12)
    d.rect(bar, settings.GOLD)
    d.filled_rect(Rect(bar.x + 2, bar.y + 2, int(176 * p.power), 8), settings.GOLD)
    d.text("FLEX!" if p.flex else "POWER", topright=(bar.x - 8, 38), fontsize=20, color=settings.GOLD)

    if settings.DEMO_KEYS:
        d.text("DEMO KEYS: 1-4 spawn · 5 +10 combo · 6 FLEX · 0 end", bottomleft=(10, HEIGHT - 6),
               fontsize=18, color=settings.GREY)
    beat = max(0, game.clock.beat_number())
    d.text(f"{settings.BPM} BPM · bar {beat // 4 + 1} · offset {game.clock.offset * 1000:+.0f} ms",
           bottomright=(WIDTH - 10, HEIGHT - 6), fontsize=18, color=settings.GREY)


def draw_banner():
    if game.banner_time <= 0:
        return
    title, sub = game.banner_text
    colour = lerp_colour(settings.BG_DARK, settings.NEON_PINK, min(1.0, game.banner_time))
    screen.draw.text(title, center=(WIDTH / 2, 190), fontsize=64, color=colour)  # noqa: F821
    screen.draw.text(sub, center=(WIDTH / 2, 235), fontsize=28,  # noqa: F821
                     color=lerp_colour(settings.BG_DARK, settings.WHITE, min(1.0, game.banner_time)))


def draw_play():
    draw_beat_track()
    draw_banner()
    for g in game.glitches:
        g.draw(screen)  # noqa: F821
    for b in game.enemy_bullets + game.bullets:
        b.draw(screen)  # noqa: F821
    game.fighter.draw()
    game.effects.draw(screen)  # noqa: F821
    draw_crosshair()
    draw_hud()


def draw_results():
    d = screen.draw  # noqa: F821
    p = game.power
    title = "BEAT RESTORED!" if game.won else "THE CITY WENT SILENT"
    shade(Rect(60, 30, WIDTH - 120, 400))
    panel(title, (WIDTH / 2, 80), settings.GOLD if game.won else settings.NEON_PINK, 64)
    panel(f"SCORE {p.score:06d}" + ("   NEW BEST!" if game.new_best else f"   BEST {game.best:06d}"),
          (WIDTH / 2, 150), settings.WHITE, 36)
    panel(f"ACCURACY {p.accuracy * 100:.0f}%     MAX COMBO {p.max_combo}", (WIDTH / 2, 200), settings.WHITE, 32)
    c = p.counts
    panel(f"PERFECT {c['PERFECT']}    GOOD {c['GOOD']}    MISS {c['MISS']}", (WIDTH / 2, 245), settings.NEON_CYAN, 28)
    panel(f"RANK {p.rank}", (WIDTH / 2, 320), settings.GOLD, 90)
    err = p.mean_error_ms
    if abs(err) > 20:
        d.text(f"You shot {abs(err):.0f} ms {'late' if err > 0 else 'early'} on average: "
               f"try offset {game.clock.offset * 1000 + err:+.0f} ms with [ ]",
               center=(WIDTH / 2, 395), fontsize=24, color=settings.WHITE, owidth=0.6, ocolor=(0, 0, 0))
    panel("SPACE / CLICK: back to menu", (WIDTH / 2, 505), settings.NEON_CYAN, 26)


pgzrun.go()
