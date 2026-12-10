"""OFFBEAT, a rhythm beat-'em-up in Pygame Zero.

Neon City lost the beat. Pick a fighter and punch on it to bring the music back:
PERFECT hits are crits, hitting an enemy on the beat it swings is a COUNTER,
punch-punch-kick on three beats in a row is a FINISHER, and the Bass Boss waits at the drop.

Run:  pgzrun main.py     (or: python main.py)
"""
import json
import os
import random
import time

import pgzrun  # noqa: F401  (lets `python main.py` work too)
import pygame
from pgzero.actor import Actor
from pgzero.rect import Rect

import settings
from beat import BeatClock
from boss import BassBoss
from bullets import Shockwave
from effects import Effects
from fighter import Fighter
from glitches import Bouncer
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
        colours = tuple(tuple(int(c * 0.55) for c in col)
                        for col in (settings.NEON_PINK, settings.NEON_CYAN, settings.GOLD))
        for rect, group in self.windows:
            screen.draw.filled_rect(rect, colours[group] if group < layers_on else (34, 20, 60))


def card_rect(i):
    """Fighter-select card i (0..2): also the mouse hover area."""
    return Rect(60 + i * 290, 92, 260, 340)


class Game:
    def __init__(self):
        self.clock = BeatClock()
        self.layers = Layers()
        self.city = City()
        self.platforms = [Actor("platform", topleft=p) for p in settings.PLATFORMS]
        self.best = load_highscore()
        self.choice = "nova"
        self.hover = None
        self.reset()
        self.state = "MENU"
        self.state_time = time.perf_counter()

    def reset(self):
        self.fighter = Fighter(self.choice)
        self.glitches = []
        self.enemy_bullets = []
        self.shockwaves = []
        self.effects = Effects()
        self.power = PowerBar()
        self.spawner = Spawner()
        self.notes = []                 # (song time, note index): kill melody, quantised to the beat
        self.kill_streak = 0
        self.pulse = 0.0
        self.hitstop = 0.0
        self.chain = []                 # [(beat, attack)] of on-beat hits in a row
        self.boss = None
        self.boss_defeated = False
        self.dash_hits = set()
        self.dash_mult = 1.0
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

    def popup(self, text, pos, colour=settings.WHITE, size=32, life=0.6):
        self.effects.popup(text, pos, colour, size, life)

    # ---------- state changes ----------
    def set_state(self, state):
        self.state = state
        self.state_time = time.perf_counter()

    def to_select(self):
        self.layers.stop()
        self.clock.stop()
        self.set_state("SELECT")

    def start(self):
        self.reset()
        self.play("select")
        self.set_state("PLAY")
        self.layers.start()
        self.clock.start()

    def finish(self, won):
        if self.state != "PLAY":
            return
        self.won = won
        self.layers.stop()
        self.clock.stop()
        if self.power.score > self.best:
            self.best = self.power.score
            self.new_best = True
            save_highscore(self.best)
        self.set_state("RESULTS")

    def to_menu(self):
        self.layers.stop()
        self.clock.stop()
        self.set_state("MENU")

    # ---------- the fight ----------
    def update_chain(self, attack, tier, at):
        """Punch, punch, kick on three beats in a row = FINISHER. Returns True when it fires."""
        if tier == "MISS":
            self.chain = []
            return False
        beat = round(self.clock.song_time(at) / self.clock.spb)
        if self.chain and self.chain[-1][0] != beat - 1:
            self.chain = []
        self.chain.append((beat, attack))
        moves = tuple(a for _, a in self.chain[-3:])
        if moves == settings.CHAIN:
            self.chain = []
            return True
        if moves != settings.CHAIN[:len(moves)]:      # wrong order: keep only this hit if it starts a chain
            self.chain = [(beat, attack)] if attack == settings.CHAIN[0] else []
        return False

    def attack(self, kind, at):
        f = self.fighter
        if f.dash_time > 0 or not f.start_attack(kind, at):
            return
        tier, error = self.clock.judge(at)
        started_flex = self.power.register_attack(tier, error)
        if tier == "MISS":
            self.kill_streak = 0
        finisher = self.update_chain(kind, tier, at)
        crit = tier == "PERFECT" or self.power.flex
        move = settings.ATTACKS[kind]
        box = f.hitbox(kind)
        hit_any = False

        for b in self.enemy_bullets:                    # punch a shot back on the beat
            if not b.reflected and tier != "MISS" and box.inflate(24, 24).collidepoint(b.pos):
                b.reflect(f.facing)
                hit_any = True
                self.play("reflect")
                self.popup("RETURN!", b.pos, settings.GOLD, 30)

        for g in list(self.glitches):
            if g.dead or g.spawning > 0 or not g.actor.colliderect(box):
                continue
            hit_any = True
            damage, label, stop = f.stats["power"], None, 0.0
            if g.windup and tier == "PERFECT":
                damage *= settings.COUNTER_MULT
                g.cancel_swing()
                g.stun_beats = settings.COUNTER_STUN_BEATS
                label, stop = ("COUNTER!", settings.GOLD, 48), settings.HITSTOP_BIG
                self.power.counters += 1
                self.power.add_points(100)
                self.play("counter")
            elif crit:
                damage *= settings.CRIT_MULT
                label, stop = ("CRIT", settings.GOLD, 28), settings.HITSTOP
                self.play("crit")
            else:
                self.play(move["sound"])
            if finisher:
                damage += settings.FINISHER_DAMAGE
                stop = settings.HITSTOP_BIG
            boost = (1.5 if crit else 1.0) * (1.8 if finisher else 1.0)
            lift = move["lift"] * (1.4 if crit else 1.0) * (2.6 if finisher else 1.0)
            g.knockback(f.facing, move["knock"] * boost, lift)
            self.hitstop = max(self.hitstop, stop)
            self.effects.kick(6 if crit else 3)
            self.damage(g, damage, label)

        if finisher:
            self.power.finishers += 1
            self.play("crit")
            self.effects.kick(12)
            self.popup("FINISHER!", (f.actor.x, f.actor.top - 50), settings.NEON_PINK, 56, 0.9)
        if not hit_any:
            self.play("whiff")
        if tier == "PERFECT":
            self.play("perfect")
        elif tier == "MISS":
            self.play("miss")
        self.popup(tier, (f.actor.x, f.actor.top - 6), settings.JUDGE_COLOURS[tier], 24, 0.4)
        if started_flex:
            self.start_flex()

    def special(self, at):
        f = self.fighter
        if f.dash_time > 0:
            return
        if not self.power.special_ready:
            self.popup("land PERFECT hits to charge", (f.actor.x, f.actor.top - 10), settings.GREY, 22, 0.6)
            return
        self.power.special = 0.0
        tier, _ = self.clock.judge(at)
        mult = 1.5 if tier == "PERFECT" else 1.0
        f.start_special()
        self.play("special")
        self.hitstop = settings.HITSTOP_BIG
        self.effects.kick(12)
        self.effects.burst(f.actor.center, f.stats["colour"], n=40, speed=420)
        self.popup(f.stats["special"] + "!", (WIDTH / 2, 150), f.stats["colour"], 60, 1.0)

        if f.name == "nova":                    # launch everyone close
            for g in list(self.glitches):
                if not g.dead and abs(g.x - f.actor.x) < 160 and abs(g.bottom - f.actor.bottom) < 170:
                    g.knockback(1 if g.x > f.actor.x else -1, 150, -950)
                    self.damage(g, int(5 * mult), None)
        elif f.name == "krush":                 # shockwaves both ways
            self.play("slam")
            for d in (-1, 1):
                self.shockwaves.append(Shockwave(f.actor.x + d * 30, d, "player", speed=720))
            for g in list(self.glitches):
                if not g.dead and abs(g.x - f.actor.x) < 100:
                    self.damage(g, int(4 * mult), None)
        else:                                   # Blitz: the dash hits whatever it passes
            self.dash_hits = set()
            self.dash_mult = mult

    def start_flex(self):
        f = self.fighter
        if f.hearts < f.max_hearts:
            f.hearts += 1
            self.popup("+1 HEART", (f.actor.x, f.actor.top - 30), settings.NEON_PINK, 32, 1.0)
        self.play("flex")
        self.effects.kick(12)
        self.effects.burst(self.fighter.actor.center, settings.GOLD, n=40, speed=420)
        self.popup("FLEX MODE!", (WIDTH / 2, HEIGHT / 2 - 40), settings.GOLD, 80, 1.2)

    def damage(self, g, amount, label):
        if g.dead:
            return
        self.power.add_hit()
        self.effects.burst(g.actor.center, g.colour, n=6, speed=180)
        self.popup(str(amount), (g.x + random.randint(-12, 12), g.actor.top - 4), settings.WHITE, 26, 0.5)
        if label:
            self.popup(label[0], (g.x, g.actor.top - 34), label[1], label[2], 0.7)
        if g.hit(amount):
            self.kill(g)

    def kill(self, g):
        if g.dead:
            return
        g.dead = True
        if g is self.boss:
            self.boss_defeated = True
            self.power.add_points(settings.POINTS_BOSS)
            self.play("counter")
            self.play("boss_roar")
            self.effects.kick(22)
            self.hitstop = 0.35
            for _ in range(4):
                self.effects.burst(g.actor.center, random.choice((settings.GOLD, settings.NEON_PINK, settings.NEON_CYAN)),
                                   n=30, speed=520)
            self.popup("BASS BOSS DOWN!", (WIDTH / 2, 200), settings.GOLD, 72, 2.0)
            return
        self.power.add_kill()
        self.play("kill")
        self.effects.kick(5)
        self.effects.burst(g.actor.center, g.colour, n=24, speed=340)
        # the city sings back: each kill in a chain plays the next note, landing on the beat grid
        self.notes.append((self.clock.next_grid(2), self.kill_streak % 8))
        self.kill_streak += 1
        g.on_death(self)

    def hurt(self, source=None):
        if self.state != "PLAY" or not self.fighter.hurt():
            return
        self.power.got_hurt()
        self.kill_streak = 0
        self.chain = []
        self.play("hurt")
        self.effects.kick(12)
        self.effects.burst(self.fighter.actor.center, settings.NEON_PINK, n=20)
        if self.fighter.dead:
            self.finish(won=False)

    def spawn_boss(self):
        if self.boss is not None:
            return
        x = 760 if self.fighter.actor.x < WIDTH / 2 else 200
        self.boss = BassBoss(x)
        self.glitches.append(self.boss)
        self.play("boss_roar")
        self.effects.kick(16)

    def jump(self):
        if self.fighter.jump():
            self.play("jump")

    def nudge_offset(self, seconds):
        self.clock.offset = round(self.clock.offset + seconds, 3)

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
            self.start_flex()
        elif key == keys.K_7:  # noqa: F821  special ready
            self.power.special = 1.0
        elif key == keys.K_8:  # noqa: F821  bring in the Bass Boss
            self.spawn_boss()
        elif key == keys.K_0:  # noqa: F821  end the song now (win)
            self.finish(won=True)

    # ---------- per frame ----------
    def update(self, dt):
        if self.state != "PLAY":
            return
        for beat in self.clock.new_beats():
            self.pulse = 1.0
            self.power.on_beat()
            self.spawner.on_beat(beat, self)
            for g in list(self.glitches):
                if not g.dead:
                    g.on_beat(beat, self)
        if self.state != "PLAY":
            return

        self.update_layers(dt)
        self.effects.update(dt)
        t = self.clock.song_time()
        while self.notes and self.notes[0][0] <= t:
            self.play(f"note_{self.notes.pop(0)[1]}")
        self.pulse = max(0.0, self.pulse - dt * 4)
        self.banner_time = max(0.0, self.banner_time - dt)
        if t > settings.SONG_LENGTH + 0.5:
            self.finish(won=True)
            return

        if self.hitstop > 0:                    # the crunch: everything freezes for a moment
            self.hitstop -= dt
            return
        self.update_fight(dt)

    def update_fight(self, dt):
        f = self.fighter
        f.update(dt, keyboard, self.platforms)  # noqa: F821
        for g in self.glitches:
            g.update(dt)

        if f.dash_time > 0:                     # Blitz's lightning dash
            for g in list(self.glitches):
                if not g.dead and g not in self.dash_hits and g.actor.colliderect(f.body.inflate(40, 0)):
                    self.dash_hits.add(g)
                    g.knockback(f.facing, 300, -500)
                    self.damage(g, int(4 * self.dash_mult), None)

        for g in self.glitches:                 # things that hurt you
            if g.swing_done:
                g.swing_done = False
                if g.windup and not g.dead and g.stun_beats == 0:
                    g.windup = False
                    g.strike(self)
            if g.dead or g.harmless:
                continue
            if isinstance(g, Bouncer) and g.landed_now and g.leaping and abs(g.x - f.actor.x) < 45 \
                    and f.actor.bottom > settings.GROUND_Y - 40:
                self.hurt(g)
            if g is self.boss and g.charging > 0 and g.actor.colliderect(f.body):
                self.hurt(g)

        for b in self.enemy_bullets:
            b.update(dt)
            if b.reflected:
                for g in self.glitches:
                    if not g.dead and g.actor.collidepoint(b.pos):
                        b.dead = True
                        self.damage(g, 3, ("RETURNED!", settings.GOLD, 26))
                        break
            elif f.body.collidepoint(b.pos):
                b.dead = True
                self.hurt()

        for w in self.shockwaves:
            w.update(dt)
            if w.owner == "boss":
                if f.actor.bottom >= settings.GROUND_Y - 4 and w.rect.colliderect(f.body):
                    self.hurt()
            else:
                for g in list(self.glitches):
                    if not g.dead and g not in w.already_hit and g.actor.colliderect(w.rect):
                        w.already_hit.add(g)
                        g.knockback(w.direction, 200, -600)
                        self.damage(g, 4, None)

        self.enemy_bullets = [b for b in self.enemy_bullets if not b.dead]
        self.shockwaves = [w for w in self.shockwaves if not w.dead]
        self.glitches = [g for g in self.glitches if not g.dead]
        if self.boss is not None and self.boss.dead and self.boss in self.glitches:
            self.glitches.remove(self.boss)

    def update_layers(self, dt):
        self.layers.set_combo(self.power.combo, self.power.flex)
        for name in self.layers.names:
            now_on = self.layers.is_on(name)
            if now_on != self.layers_on[name]:
                self.layers_on[name] = now_on
                text, colour = (f"{name} IS BACK!", settings.NEON_CYAN) if now_on else (f"{name} LOST", settings.GREY)
                self.popup(text, (WIDTH / 2, 120), colour, 44, 1.2)
        self.layers.update(dt)


game = Game()


# ===================== Pygame Zero hooks =====================
def update(dt):
    game.update(min(dt, 1 / 20))      # a slow frame never teleports anything


def on_mouse_move(pos):
    if game.state == "SELECT":
        game.hover = next((i for i in range(3) if card_rect(i).collidepoint(pos)), None)
        if game.hover is not None:
            game.choice = settings.FIGHTER_ORDER[game.hover]


def on_mouse_down(pos, button):
    at = time.perf_counter()
    if game.state == "MENU":
        game.to_select()
    elif game.state == "SELECT":
        for i in range(3):
            if card_rect(i).collidepoint(pos):
                game.choice = settings.FIGHTER_ORDER[i]
                game.start()
    elif game.state == "PLAY":
        if button == mouse.LEFT:  # noqa: F821
            game.attack("punch", at)
        elif button == mouse.RIGHT:  # noqa: F821
            game.attack("kick", at)
    elif game.state == "RESULTS" and at - game.state_time > 1.0:
        game.to_select()


def on_key_down(key):
    at = time.perf_counter()   # stamp the press before doing anything else
    if game.state == "MENU":
        if key in (keys.SPACE, keys.RETURN):  # noqa: F821
            game.to_select()
    elif game.state == "SELECT":
        order = settings.FIGHTER_ORDER
        i = order.index(game.choice)
        if key in (keys.LEFT, keys.A):  # noqa: F821
            game.choice = order[(i - 1) % 3]
            game.play("whiff")
        elif key in (keys.RIGHT, keys.D):  # noqa: F821
            game.choice = order[(i + 1) % 3]
            game.play("whiff")
        elif key in (keys.SPACE, keys.RETURN):  # noqa: F821
            game.start()
        elif key == keys.ESCAPE:  # noqa: F821
            game.to_menu()
    elif game.state == "PLAY":
        if key in (keys.SPACE, keys.UP, keys.W):  # noqa: F821
            game.jump()
        elif key == keys.J:  # noqa: F821
            game.attack("punch", at)
        elif key == keys.K:  # noqa: F821
            game.attack("kick", at)
        elif key == keys.L:  # noqa: F821
            game.special(at)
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
            game.to_select()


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
    {"MENU": draw_menu, "SELECT": draw_select, "PLAY": draw_play, "RESULTS": draw_results}[game.state]()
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


def sprite(name, center, scale=1):
    img = getattr(images, name)  # noqa: F821  (Pygame Zero built-in)
    if scale != 1:
        img = pygame.transform.scale(img, (int(img.get_width() * scale), int(img.get_height() * scale)))
    screen.blit(img, img.get_rect(center=center).topleft)  # noqa: F821


def draw_menu():
    d = screen.draw  # noqa: F821
    shade(Rect(60, 40, WIDTH - 120, 440))
    sprite("krush_idle0_r", (118, 390), 1.3)
    sprite("blitz_punch_l", (842, 390), 1.3)
    panel("OFFBEAT", (WIDTH / 2, 115), settings.NEON_PINK, 120)
    panel("Neon City lost the beat. Fight on it to bring the music back.", (WIDTH / 2, 190), settings.WHITE, 28)
    if int(time.perf_counter() * 2) % 2 == 0:
        panel("> PRESS SPACE OR CLICK <", (WIDTH / 2, 255), settings.GOLD, 42)
    rows = (
        "J / left click: PUNCH      K / right click: KICK      L: SPECIAL",
        "A/D move · SPACE jump · S drop through platforms",
        "PERFECT = CRIT · hit their swing = COUNTER · J J K in a row = FINISHER",
        "combo 10: BASS returns · 25: LEAD returns · 50: FLEX MODE",
    )
    for i, row in enumerate(rows):
        d.text(row, center=(WIDTH / 2, 312 + i * 30), fontsize=23, color=settings.WHITE, owidth=0.6, ocolor=(0, 0, 0))
    panel(f"BEST {game.best:06d}", (WIDTH / 2, 505), settings.NEON_CYAN, 28)


def stat_bar(label, value, x, y, colour):
    d = screen.draw  # noqa: F821
    d.text(label, midleft=(x, y), fontsize=20, color=settings.GREY)
    d.rect(Rect(x + 70, y - 6, 150, 12), settings.GREY)
    d.filled_rect(Rect(x + 72, y - 4, int(146 * value), 8), colour)


def draw_select():
    panel("CHOOSE YOUR FIGHTER", (WIDTH / 2, 50), settings.NEON_PINK, 60)
    t = time.perf_counter()
    for i, name in enumerate(settings.FIGHTER_ORDER):
        st = settings.FIGHTERS[name]
        r = card_rect(i)
        chosen = name == game.choice
        shade(r, 220 if chosen else 170)
        screen.draw.rect(r, st["colour"] if chosen else (70, 50, 100))  # noqa: F821
        if chosen:
            screen.draw.rect(r.inflate(4, 4), st["colour"])  # noqa: F821
            pose = ("idle0", "punch", "kick", "special")[int(t * 2.5) % 4]
        else:
            pose = "idle0" if int(t * 2) % 2 == 0 else "idle1"
        sprite(f"{name}_{pose}_r", (r.centerx, r.y + 105), 1.45)
        panel(st["title"], (r.centerx, r.y + 205), st["colour"], 44)
        screen.draw.text(st["tagline"], center=(r.centerx, r.y + 232), fontsize=22, color=settings.WHITE)  # noqa: F821
        stat_bar("SPEED", st["speed"] / 400, r.x + 20, r.y + 258, st["colour"])
        stat_bar("POWER", st["power"] / 2, r.x + 20, r.y + 278, st["colour"])
        stat_bar("HEARTS", st["hearts"] / 4, r.x + 20, r.y + 298, st["colour"])
        screen.draw.text(f"L: {st['special']}", center=(r.centerx, r.y + 322), fontsize=20,  # noqa: F821
                         color=settings.GOLD)
    panel("A/D or mouse to choose · SPACE or click to fight", (WIDTH / 2, 470), settings.WHITE, 28)


def draw_beat_ring():
    """A ring that closes on the fighter and lands on every beat."""
    phase = game.clock.phase()
    radius = 48 + 70 * (1 - phase)
    centre = game.fighter.body.center
    colour = settings.GOLD if phase > 0.85 or phase < 0.1 else (90, 70, 140)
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
    p, f = game.power, game.fighter
    for i in range(f.max_hearts):
        draw_heart(28 + i * 34, 22, 22, settings.NEON_PINK if i < f.hearts else (70, 50, 90))
    d.text(f"SCORE {p.score:06d}", topleft=(16, 46), fontsize=30, color=settings.WHITE, owidth=0.8, ocolor=(0, 0, 0))
    d.text(f.stats["title"], topleft=(16, 74), fontsize=22, color=f.stats["colour"])

    x = WIDTH / 2 - 135                        # music layers: "bring the beat back"
    for name in game.layers.names:
        on = game.layers_on[name]
        box = Rect(int(x), 12, 84, 26)
        d.filled_rect(box, settings.NEON_CYAN if on else (40, 30, 60))
        d.text(name, center=box.center, fontsize=20, color=(10, 5, 25) if on else settings.GREY)
        x += 92

    d.text(f"COMBO {p.combo}  x{p.multiplier}", topright=(WIDTH - 16, 10), fontsize=30,
           color=settings.GOLD if p.flex else settings.WHITE, owidth=0.8, ocolor=(0, 0, 0))
    bar = Rect(WIDTH - 196, 42, 180, 12)       # special move charge
    ready = p.special_ready
    colour = f.stats["colour"] if not ready or int(time.perf_counter() * 6) % 2 else settings.WHITE
    d.rect(bar, colour)
    d.filled_rect(Rect(bar.x + 2, bar.y + 2, int(176 * p.special), 8), colour)
    d.text("L: READY!" if ready else "SPECIAL", topright=(bar.x - 8, 38), fontsize=20, color=colour)

    # chain hint: J J K
    done = len(game.chain)
    for i, move in enumerate(settings.CHAIN):
        box = Rect(WIDTH - 110 + i * 32, 62, 28, 24)
        lit = i < done
        d.filled_rect(box, settings.NEON_PINK if lit else (40, 30, 60))
        d.text("J" if move == "punch" else "K", center=box.center, fontsize=22,
               color=(10, 5, 25) if lit else settings.GREY)
    d.text("FINISHER", topright=(WIDTH - 116, 66), fontsize=18, color=settings.GREY)

    if game.boss is not None and not game.boss.dead:
        b = game.boss
        r = Rect(WIDTH / 2 - 200, 62, 400, 14)
        d.text("BASS BOSS", midbottom=(WIDTH / 2, 60), fontsize=22, color=settings.NEON_PINK)
        d.filled_rect(r, (40, 30, 60))
        d.filled_rect(Rect(r.x, r.y, int(r.width * max(0, b.hp) / b.max_hp), r.height), settings.NEON_PINK)
        d.rect(r, settings.WHITE)

    if settings.DEMO_KEYS:
        d.text("DEMO KEYS: 1-4 spawn · 5 +10 combo · 6 FLEX · 7 special · 8 boss · 0 end",
               bottomleft=(10, HEIGHT - 6), fontsize=17, color=settings.GREY)
    d.text(f"offset {game.clock.offset * 1000:+.0f} ms", bottomright=(WIDTH - 10, HEIGHT - 6),
           fontsize=17, color=settings.GREY)


def draw_banner():
    if game.banner_time <= 0:
        return
    title, sub = game.banner_text
    k = min(1.0, game.banner_time)
    screen.draw.text(title, center=(WIDTH / 2, 190), fontsize=64,  # noqa: F821
                     color=lerp_colour(settings.BG_DARK, settings.NEON_PINK, k))
    screen.draw.text(sub, center=(WIDTH / 2, 235), fontsize=28,  # noqa: F821
                     color=lerp_colour(settings.BG_DARK, settings.WHITE, k))


def draw_play():
    draw_beat_track()
    draw_banner()
    for w in game.shockwaves:
        w.draw(screen)  # noqa: F821
    for g in game.glitches:
        g.draw(screen)  # noqa: F821
    draw_beat_ring()
    game.fighter.draw()
    for b in game.enemy_bullets:
        b.draw(screen)  # noqa: F821
    game.effects.draw(screen)  # noqa: F821
    draw_hud()


def draw_results():
    p = game.power
    shade(Rect(60, 24, WIDTH - 120, 420))
    if game.boss_defeated:
        title, colour = "BEAT RESTORED!", settings.GOLD
    elif game.won:
        title, colour = "SURVIVED! The Bass Boss got away...", settings.NEON_CYAN
    else:
        title, colour = "THE CITY WENT SILENT", settings.NEON_PINK
    panel(title, (WIDTH / 2, 70), colour, 56 if len(title) < 24 else 44)
    panel(f"SCORE {p.score:06d}" + ("   NEW BEST!" if game.new_best else f"   BEST {game.best:06d}"),
          (WIDTH / 2, 135), settings.WHITE, 36)
    panel(f"ACCURACY {p.accuracy * 100:.0f}%     MAX COMBO {p.max_combo}", (WIDTH / 2, 180), settings.WHITE, 30)
    panel(f"COUNTERS {p.counters}     FINISHERS {p.finishers}", (WIDTH / 2, 220), settings.GOLD, 30)
    c = p.counts
    panel(f"PERFECT {c['PERFECT']}    GOOD {c['GOOD']}    MISS {c['MISS']}", (WIDTH / 2, 258), settings.NEON_CYAN, 26)
    panel(f"TIMING RANK {p.rank}", (WIDTH / 2, 330), settings.GOLD, 72)
    err = p.mean_error_ms
    if abs(err) > 20:
        screen.draw.text(f"You hit {abs(err):.0f} ms {'late' if err > 0 else 'early'} on average: "  # noqa: F821
                         f"try offset {game.clock.offset * 1000 + err:+.0f} ms with [ ]",
                         center=(WIDTH / 2, 405), fontsize=24, color=settings.WHITE, owidth=0.6, ocolor=(0, 0, 0))
    panel("SPACE / CLICK: fight again", (WIDTH / 2, 505), settings.NEON_CYAN, 26)


pgzrun.go()
