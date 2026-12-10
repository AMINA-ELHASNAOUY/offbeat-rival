"""OFFBEAT: RIVAL, a 1v1 rhythm fighting game in Pygame Zero.

Your rival is an AI that watches how you fight, classifies your play style with a trained
model, and learns which strategy beats you. Attacks started on the beat hit harder.

Run:  pgzrun main.py     (or: python main.py)
"""
import csv
import json
import os
import random
import time

import pgzrun  # noqa: F401  (lets `python main.py` work too)
import pygame
from pgzero.rect import Rect

import settings
from ai import AIController
from beat import BeatClock
from controllers import KeyboardController
from effects import Effects
from fighter import Fighter
from layers import Layers
from match import Match

TITLE = settings.TITLE
WIDTH = settings.WIDTH
HEIGHT = settings.HEIGHT
HERE = os.path.dirname(os.path.abspath(__file__))
MENU_ITEMS = ("ARCADE", "VERSUS", "HOW TO PLAY")
# arcade ladder: (rival index into "the other two fighters" or None = your shadow, AI level)
LADDER = ((0, 2), (1, 3), (None, 4))


class City:
    """Background skyline. Its windows light up as each music layer comes back."""

    def __init__(self):
        rnd = random.Random(4)
        self.buildings, self.windows = [], []
        x = 0
        while x < WIDTH:
            w, h = rnd.randint(60, 120), rnd.randint(140, 360)
            self.buildings.append(Rect(x, settings.GROUND_Y - h, w, h))
            for wy in range(settings.GROUND_Y - h + 14, settings.GROUND_Y - 20, 22):
                for wx in range(x + 10, x + w - 14, 18):
                    if rnd.random() < 0.6:
                        self.windows.append((Rect(wx, wy, 8, 10), rnd.randint(0, 2)))
            x += w + rnd.randint(4, 20)

    def draw(self, screen, lit):
        for b in self.buildings:
            screen.draw.filled_rect(b, (22, 11, 44))
        cols = tuple(tuple(int(c * 0.45) for c in col) for col in (settings.NEON_PINK, settings.NEON_CYAN, settings.GOLD))
        for rect, g in self.windows:
            screen.draw.filled_rect(rect, cols[g] if g < lit else (32, 18, 56))


def menu_rect(i):
    return Rect(WIDTH // 2 - 150, 250 + i * 62, 300, 50)


def card_rect(i):
    return Rect(60 + i * 290, 92, 260, 330)


class Game:
    def __init__(self):
        self.clock = BeatClock()
        self.layers = Layers()
        self.city = City()
        self.effects = Effects()
        self.state = "MENU"
        self.menu_index = 0
        self.mode = "arcade"
        self.picks = ["nova", "krush"]
        self.picking = 0                       # which player is choosing on the select screen
        self.match = None
        self.controllers = [None, None]
        self.rung = 0
        self.show_ai = True
        self.show_boxes = False
        self.paused = False
        self.acc = 0.0
        self.pulse = 0.0
        self.announcement = ("", 0.0, "round")
        self.result = None
        self.state_time = time.perf_counter()

    # ---------- helpers used by the match ----------
    def play(self, name, volume=1.0):
        snd = getattr(sounds, name)  # noqa: F821  (Pygame Zero built-in)
        snd.set_volume(volume)
        snd.play()

    def announce(self, kind, text):
        self.announcement = (text, 1.4 if kind != "ko" else 2.4, kind)
        self.play({"round": "select", "fight": "flex", "ko": "boss_roar"}[kind], 0.7)
        if kind == "ko":
            self.effects.kick(18)

    def on_event(self, kind, fighter, detail, info):
        m = self.match
        human = m.controllers[fighter.side].human
        head = (fighter.x, fighter.y - 150)
        if kind == "onbeat" and human:
            self.effects.popup("ON BEAT" if detail == "GOOD" else "PERFECT BEAT", head, settings.GOLD, 24, 0.45)
        elif kind == "hit":
            target = info["target"]
            spot = ((fighter.x + target.x) / 2, target.y - 80)
            big = info["counter"] or info["on_beat"]
            self.play("counter" if info["counter"] else "crit" if info["on_beat"] else
                      "kick_hit" if detail in ("kick", "sweep", "air", "special") else "punch", 0.8)
            self.effects.burst(spot, settings.GOLD if big else fighter.stats["colour"], n=16 if big else 9,
                               speed=320 if big else 200)
            self.effects.popup(str(info["damage"]), (target.x, target.y - 140), settings.WHITE, 30, 0.5)
            if info["counter"]:
                self.effects.popup("COUNTER!", (target.x, target.y - 175), settings.GOLD, 44, 0.8)
            if detail == "throw":
                self.effects.popup("THROW!", (target.x, target.y - 175), settings.NEON_PINK, 40, 0.8)
            self.effects.kick(3 + info["damage"] * 0.6)
        elif kind == "block":
            self.play("whiff", 0.6)
            att = info["attacker"]
            self.effects.burst(((att.x + fighter.x) / 2, fighter.y - 80), settings.GREY, n=6, speed=140)
        elif kind == "tech":
            self.play("reflect")
            self.effects.popup("TECH!", head, settings.NEON_CYAN, 40, 0.8)
        elif kind == "wave":
            self.play("slam")
            self.effects.kick(10)
        elif kind == "jump":
            self.play("jump", 0.4)
        elif kind == "move" and detail == "special":
            self.play("special")
            self.effects.burst((fighter.x, fighter.y - 70), fighter.stats["colour"], n=24, speed=300)
            self.effects.popup(fighter.stats["special"] + "!", (fighter.x, fighter.y - 190), fighter.stats["colour"], 34, 0.9)
        elif kind == "match_over":
            self.play("select")

    # ---------- flow ----------
    def set_state(self, s):
        self.state = s
        self.state_time = time.perf_counter()

    def ladder_rival(self):
        others = [n for n in settings.FIGHTER_ORDER if n != self.picks[0]]
        idx, level = LADDER[self.rung]
        return (self.picks[0] if idx is None else others[idx]), level, idx is None

    def start_match(self):
        human = KeyboardController("solo" if self.mode == "arcade" else "p1")
        if self.mode == "arcade":
            rival, level, shadow = self.ladder_rival()
            fighters = [Fighter(self.picks[0], 0), Fighter(rival, 1, shadow=shadow)]
            self.controllers = [human, AIController(level=level)]
        else:
            fighters = [Fighter(self.picks[0], 0), Fighter(self.picks[1], 1)]
            self.controllers = [human, KeyboardController("p2")]
        self.effects = Effects()
        self.layers.start()
        self.clock.start()
        self.match = Match(fighters, self.controllers, self.clock, host=self, mode=self.mode)
        self.acc = 0.0
        self.paused = False
        self.set_state("FIGHT")

    def end_match(self):
        m = self.match
        self.layers.stop()
        ai = next((c for c in self.controllers if isinstance(c, AIController)), None)
        if ai:
            ai.strategist.save()
            self.save_log(ai)
        won = m.winner == 0
        self.result = dict(won=won, winner=m.fighters[m.winner], stats=m.stats, ai=ai)
        self.set_state("RESULT")

    def save_log(self, ai):
        if not ai.log:
            return
        os.makedirs(os.path.join(HERE, settings.LOG_DIR), exist_ok=True)
        name = time.strftime("match_%Y%m%d_%H%M%S.csv")
        with open(os.path.join(HERE, settings.LOG_DIR, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(ai.log[0].keys()))
            w.writeheader()
            w.writerows(ai.log)

    def after_result(self):
        r = self.result
        if self.mode == "arcade" and r["won"] and self.rung < len(LADDER) - 1:
            self.rung += 1
            self.set_state("LADDER")
        elif self.mode == "arcade" and r["won"]:
            self.set_state("CHAMPION")
        else:
            self.rung = 0
            self.set_state("MENU")

    def choose_menu(self, i):
        item = MENU_ITEMS[i]
        if item == "HOW TO PLAY":
            self.set_state("HOWTO")
            return
        self.mode = "arcade" if item == "ARCADE" else "versus"
        self.picking = 0
        self.rung = 0
        self.set_state("SELECT")

    def confirm_pick(self):
        self.play("select", 0.6)
        if self.mode == "versus" and self.picking == 0:
            self.picking = 1
            return
        if self.mode == "arcade":
            self.set_state("LADDER")
        else:
            self.start_match()

    # ---------- per frame ----------
    def update(self, dt):
        self.effects.update(dt)
        text, t, kind = self.announcement
        self.announcement = (text, max(0.0, t - dt), kind)
        if self.state != "FIGHT" or self.paused:
            return
        m = self.match
        self.acc += dt
        steps = 0
        while self.acc >= settings.TICK and steps < 4:
            self.acc -= settings.TICK
            steps += 1
            if m.phase == "ko" and m.phase_timer > 120 and m.ticks % 2:     # K.O. slow motion
                m.ticks += 1
                continue
            m.step()
        if m.clock.phase() < 0.12:
            self.pulse = 1.0
        self.pulse = max(0.0, self.pulse - dt * 4)
        humans = [i for i in range(2) if m.controllers[i].human]
        self.layers.set_combo(max(m.streak[i] for i in humans))
        self.layers.update(dt)
        if m.phase == "over":
            m.over_time = getattr(m, "over_time", 0.0) + dt
            if m.over_time > 2.5:
                self.end_match()


game = Game()


# ===================== Pygame Zero hooks =====================
def update(dt):
    game.update(min(dt, 1 / 15))


def on_key_down(key):
    at = time.perf_counter()
    g = game
    s = g.state
    if s == "FIGHT":
        if key == keys.ESCAPE:  # noqa: F821
            g.paused = not g.paused
            return
        if g.paused:
            if key == keys.Q:  # noqa: F821
                g.layers.stop()
                g.set_state("MENU")
            return
        if key == keys.TAB:  # noqa: F821
            g.show_ai = not g.show_ai
        elif key == keys.F2:  # noqa: F821
            g.show_boxes = not g.show_boxes
        elif key == keys.LEFTBRACKET:  # noqa: F821
            g.clock.offset = round(g.clock.offset - 0.01, 3)
        elif key == keys.RIGHTBRACKET:  # noqa: F821
            g.clock.offset = round(g.clock.offset + 0.01, 3)
        for c in g.controllers:
            if c.human and c.key_down(key, at):
                break
        return
    if s == "MENU":
        if key in (keys.W, keys.UP):  # noqa: F821
            g.menu_index = (g.menu_index - 1) % len(MENU_ITEMS)
        elif key in (keys.S, keys.DOWN):  # noqa: F821
            g.menu_index = (g.menu_index + 1) % len(MENU_ITEMS)
        elif key in (keys.RETURN, keys.SPACE, keys.J):  # noqa: F821
            g.choose_menu(g.menu_index)
    elif s == "HOWTO":
        g.set_state("MENU")
    elif s == "SELECT":
        order = settings.FIGHTER_ORDER
        p = g.picking
        i = order.index(g.picks[p])
        left = (keys.A,) if p == 0 and g.mode == "versus" else (keys.LEFT,) if p == 1 else (keys.A, keys.LEFT)  # noqa: F821
        right = (keys.D,) if p == 0 and g.mode == "versus" else (keys.RIGHT,) if p == 1 else (keys.D, keys.RIGHT)  # noqa: F821
        ok = (keys.J, keys.RETURN, keys.SPACE) if p == 0 else (keys.COMMA, keys.RETURN)  # noqa: F821
        if key in left:
            g.picks[p] = order[(i - 1) % 3]
            g.play("whiff", 0.5)
        elif key in right:
            g.picks[p] = order[(i + 1) % 3]
            g.play("whiff", 0.5)
        elif key in ok:
            g.confirm_pick()
        elif key == keys.ESCAPE:  # noqa: F821
            g.set_state("MENU")
    elif s == "LADDER" and time.perf_counter() - g.state_time > 0.6:
        g.start_match()
    elif s == "RESULT" and time.perf_counter() - g.state_time > 1.0:
        g.after_result()
    elif s == "CHAMPION" and time.perf_counter() - g.state_time > 1.5:
        g.rung = 0
        g.set_state("MENU")


def on_key_up(key):
    if game.state == "FIGHT":
        for c in game.controllers:
            if c.human:
                c.key_up(key)


def on_mouse_move(pos):
    g = game
    if g.state == "MENU":
        for i in range(len(MENU_ITEMS)):
            if menu_rect(i).collidepoint(pos):
                g.menu_index = i
    elif g.state == "SELECT":
        for i in range(3):
            if card_rect(i).collidepoint(pos):
                g.picks[g.picking] = settings.FIGHTER_ORDER[i]


def on_mouse_down(pos, button):
    g = game
    if g.state == "MENU":
        for i in range(len(MENU_ITEMS)):
            if menu_rect(i).collidepoint(pos):
                g.choose_menu(i)
    elif g.state == "SELECT":
        for i in range(3):
            if card_rect(i).collidepoint(pos):
                g.picks[g.picking] = settings.FIGHTER_ORDER[i]
                g.confirm_pick()
    elif g.state in ("HOWTO", "LADDER", "RESULT", "CHAMPION"):
        on_key_down(keys.RETURN)  # noqa: F821


# ===================== drawing =====================
def shade(rect, alpha=190):
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    layer.fill((8, 4, 20, alpha))
    screen.surface.blit(layer, rect.topleft)  # noqa: F821


def txt(text, pos, size, colour, anchor="center", outline=True):
    kw = {anchor: pos, "fontsize": size, "color": colour}
    if outline:
        kw.update(owidth=1, ocolor=(0, 0, 0))
    screen.draw.text(text, **kw)  # noqa: F821


def sprite(name, midbottom, scale=1.0):
    img = getattr(images, name)  # noqa: F821
    if scale != 1:
        img = pygame.transform.smoothscale(img, (int(img.get_width() * scale), int(img.get_height() * scale)))
    screen.blit(img, img.get_rect(midbottom=midbottom).topleft)  # noqa: F821


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw():
    screen.fill(lerp(settings.BG_DARK, settings.BG_PULSE, game.pulse))  # noqa: F821
    lit = 3
    if game.state == "FIGHT":
        lit = sum(1 for n in game.layers.names if game.layers.is_on(n))
    game.city.draw(screen, lit)  # noqa: F821
    screen.draw.filled_rect(Rect(0, settings.GROUND_Y, WIDTH, HEIGHT - settings.GROUND_Y), settings.FLOOR)  # noqa: F821
    screen.draw.line((0, settings.GROUND_Y), (WIDTH, settings.GROUND_Y), settings.NEON_PINK)  # noqa: F821
    {"MENU": draw_menu, "HOWTO": draw_howto, "SELECT": draw_select, "LADDER": draw_ladder,
     "FIGHT": draw_fight, "RESULT": draw_result, "CHAMPION": draw_champion}[game.state]()
    game.effects.apply_shake(screen)  # noqa: F821


def draw_menu():
    t = time.perf_counter()
    for i, (name, x, d) in enumerate((("nova", 120, "r"), ("krush", WIDTH - 120, "l"))):
        pose = ("idle0", "punch", "kick", "flex")[int(t * 1.6 + i * 1.3) % 4]
        sprite(f"{name}_{pose}_{d}", (x, settings.GROUND_Y + 2), 1.3)
    shade(Rect(190, 40, WIDTH - 380, 200), 170)
    txt("OFFBEAT", (WIDTH / 2, 98), 120, settings.NEON_PINK)
    txt("R I V A L", (WIDTH / 2, 162), 46, settings.NEON_CYAN)
    txt("She learns how you fight.", (WIDTH / 2, 212), 30, settings.WHITE)
    for i, item in enumerate(MENU_ITEMS):
        r = menu_rect(i)
        on = i == game.menu_index
        shade(r, 230 if on else 150)
        screen.draw.rect(r, settings.GOLD if on else (80, 60, 120))  # noqa: F821
        txt(item, r.center, 36, settings.GOLD if on else settings.WHITE)
    txt("W/S or mouse to choose · ENTER or click", (WIDTH / 2, 520), 22, settings.GREY, outline=False)


def draw_howto():
    shade(Rect(40, 20, WIDTH - 80, 500), 225)
    txt("HOW TO FIGHT", (WIDTH / 2, 55), 54, settings.NEON_PINK)
    rows = [
        ("MOVE", "A / D  (hold AWAY from her to BLOCK)"), ("JUMP · CROUCH", "W  ·  S  (hold S + away = low block)"),
        ("PUNCH · KICK", "J  ·  K      crouching: low punch · sweep"), ("THROW", "L up close (beats blocking; press L when grabbed to TECH)"),
        ("SPECIAL", "I with half a meter"), ("ON THE BEAT", "attacks started on the beat hit 30% harder and recover faster"),
        ("CHAINS", "jab > jab > kick > special, when the hit connects"),
        ("BLOCKING", "lows must be crouch-blocked, jump attacks must be stand-blocked"),
        ("THE RIVAL", "reads your style every second and changes strategy; she remembers you"),
        ("ALSO", "TAB: show/hide her read   F2: hitboxes   [ ]: audio offset   ESC: pause"),
    ]
    for i, (a, b) in enumerate(rows):
        y = 112 + i * 38
        txt(a, (250, y), 28, settings.GOLD, "midright")
        txt(b, (270, y), 25, settings.WHITE, "midleft", outline=False)
    txt("VERSUS: player 2 uses ARROWS + , . / ;", (WIDTH / 2, 500), 24, settings.NEON_CYAN, outline=False)


def stat_bar(label, value, x, y, colour):
    screen.draw.text(label, midleft=(x, y), fontsize=20, color=settings.GREY)  # noqa: F821
    screen.draw.rect(Rect(x + 70, y - 6, 150, 12), settings.GREY)  # noqa: F821
    screen.draw.filled_rect(Rect(x + 72, y - 4, int(146 * min(1, value)), 8), colour)  # noqa: F821


def draw_select():
    who = "PLAYER 2" if game.picking == 1 else "PLAYER 1" if game.mode == "versus" else ""
    txt(f"{who} CHOOSE YOUR FIGHTER".strip(), (WIDTH / 2, 50), 56, settings.NEON_PINK)
    t = time.perf_counter()
    for i, name in enumerate(settings.FIGHTER_ORDER):
        st = settings.FIGHTERS[name]
        r = card_rect(i)
        chosen = name == game.picks[game.picking]
        shade(r, 220 if chosen else 160)
        screen.draw.rect(r, st["colour"] if chosen else (70, 50, 100))  # noqa: F821
        if chosen:
            screen.draw.rect(r.inflate(4, 4), st["colour"])  # noqa: F821
        pose = ("idle0", "punch", "kick", "special", "flex")[int(t * 2.2) % 5] if chosen else "idle0"
        sprite(f"{name}_{pose}_r", (r.centerx, r.y + 178), 0.95)
        txt(st["title"], (r.centerx, r.y + 200), 42, st["colour"])
        screen.draw.text(st["tagline"], center=(r.centerx, r.y + 228), fontsize=21, color=settings.WHITE)  # noqa: F821
        stat_bar("SPEED", st["walk"] / 270, r.x + 20, r.y + 252, st["colour"])
        stat_bar("POWER", st["power"] / 1.25, r.x + 20, r.y + 272, st["colour"])
        stat_bar("HEALTH", st["hp"] / 120, r.x + 20, r.y + 292, st["colour"])
        screen.draw.text(f"I: {st['special']}", center=(r.centerx, r.y + 315), fontsize=20, color=settings.GOLD)  # noqa: F821
    hint = "A/D or mouse · J / ENTER / click to pick" if game.picking == 0 else "ARROWS · , or ENTER to pick"
    txt(hint, (WIDTH / 2, 470), 26, settings.WHITE)


def memory_size():
    try:
        with open(os.path.join(HERE, settings.MEMORY_FILE)) as f:
            data = json.load(f)
        return sum(sum(v.values()) for v in data["n"].values())
    except (OSError, KeyError, ValueError):
        return 0


def draw_ladder():
    rival, level, shadow = game.ladder_rival()
    st = settings.FIGHTERS[rival]
    shade(Rect(40, 30, WIDTH - 80, 440), 215)
    txt(f"ARCADE · FIGHT {game.rung + 1} OF {len(LADDER)}", (WIDTH / 2, 62), 34, settings.GREY)
    t = time.perf_counter()
    sprite(f"{game.picks[0]}_{('idle0', 'idle1')[int(t * 2) % 2]}_r", (200, 400), 1.25)
    sprite(f"{'shadow_' if shadow else ''}{rival}_{('idle0', 'idle1')[int(t * 2) % 2]}_l", (760, 400), 1.25)
    txt("VS", (WIDTH / 2, 230), 90, settings.GOLD)
    name = ("SHADOW " if shadow else "") + st["title"]
    txt(name, (WIDTH / 2, 310), 52, (200, 120, 255) if shadow else st["colour"])
    txt(f"AI level: {settings.AI_LEVELS[level]['name']}", (WIDTH / 2, 352), 28, settings.WHITE)
    mem = memory_size()
    line = f"She remembers {mem} past reads of how players fight" if mem else "She has never seen you fight. Yet."
    txt(line, (WIDTH / 2, 390), 24, settings.NEON_CYAN)
    if int(t * 2) % 2 == 0:
        txt("PRESS ANY KEY", (WIDTH / 2, 440), 32, settings.GOLD)


def hp_bar(f, x, w, right=False):
    d = screen.draw  # noqa: F821
    frac = max(0, f.hp) / f.stats["hp"]
    d.filled_rect(Rect(x, 18, w, 22), (40, 25, 60))
    fill = int(w * frac)
    colour = settings.GOLD if frac > 0.5 else (255, 150, 60) if frac > 0.25 else settings.RED
    d.filled_rect(Rect(x + w - fill if right else x, 18, fill, 22), colour)
    d.rect(Rect(x, 18, w, 22), settings.WHITE)
    seg = int(w * 0.5 * f.meter / settings.SPECIAL_COST) if f.meter < settings.METER_MAX else w // 2
    seg = min(seg, w // 2)
    mx = x + w - w // 2 if right else x
    d.filled_rect(Rect(mx, 46, w // 2, 8), (40, 25, 60))
    ready = f.meter >= settings.SPECIAL_COST
    d.filled_rect(Rect(mx + (w // 2 - seg if right else 0), 46, seg, 8), settings.NEON_CYAN if ready else (60, 140, 170))
    if ready:
        d.text("SPECIAL READY", **({"topright": (x + w, 56)} if right else {"topleft": (x, 56)}),
               fontsize=18, color=settings.NEON_CYAN)


def draw_hud():
    m = game.match
    a, b = m.fighters
    d = screen.draw  # noqa: F821
    hp_bar(a, 20, 380)
    hp_bar(b, WIDTH - 400, 380, right=True)
    txt(a.stats["title"], (22, 80), 30, a.stats["colour"], "midleft")
    rival_name = ("SHADOW " if b.prefix else "") + b.stats["title"]
    txt(rival_name, (WIDTH - 22, 80), 30, (200, 120, 255) if b.prefix else b.stats["colour"], "midright")
    for side, f in enumerate(m.fighters):
        for k in range(settings.ROUNDS_TO_WIN):
            x = 120 + k * 22 if side == 0 else WIDTH - 120 - k * 22
            on = m.wins[side] > k
            d.filled_circle((x, 80), 7, settings.GOLD if on else (60, 45, 80))
    box = Rect(WIDTH // 2 - 40, 10, 80, 54)
    d.filled_rect(box, (20, 10, 40))
    d.rect(box, settings.NEON_PINK)
    txt(str(m.seconds_left), box.center, 46, settings.WHITE)
    for side in range(2):
        if m.combo_timer[side] and m.combo_shown[side] >= 2:
            x = 60 if side == 0 else WIDTH - 60
            txt(f"{m.combo_shown[side]} HITS", (x, 160), 40, settings.GOLD, "midleft" if side == 0 else "midright")

    # music layers + on-beat streak (human player)
    x = 16
    for name in game.layers.names:
        on = game.layers.is_on(name)
        r = Rect(x, HEIGHT - 34, 70, 22)
        d.filled_rect(r, settings.NEON_CYAN if on else (40, 30, 60))
        d.text(name, center=r.center, fontsize=18, color=(10, 5, 25) if on else settings.GREY)
        x += 76
    humans = [i for i in range(2) if m.controllers[i].human]
    d.text(f"ON-BEAT STREAK {max(m.streak[i] for i in humans)}", midleft=(x + 6, HEIGHT - 23), fontsize=20,
           color=settings.GOLD)
    d.text(f"offset {game.clock.offset * 1000:+.0f}ms · TAB rival read · F2 hitboxes", midright=(WIDTH - 12, HEIGHT - 12),
           fontsize=16, color=settings.GREY)

    ai = m.controllers[1] if isinstance(m.controllers[1], AIController) else None
    if ai and game.show_ai:
        draw_ai_panel(ai)


def draw_ai_panel(ai):
    """The rival's mind, live: what she thinks you are, and what she is doing about it."""
    r = Rect(WIDTH - 300, 100, 284, 196)
    shade(r, 205)
    screen.draw.rect(r, (200, 120, 255))  # noqa: F821
    d = screen.draw  # noqa: F821
    d.text("RIVAL'S READ ON YOU", midtop=(r.centerx, r.y + 6), fontsize=22, color=(200, 120, 255))
    top = max(ai.probs, key=ai.probs.get)
    for i, style in enumerate(settings.STYLES):
        y = r.y + 34 + i * 18
        p = ai.probs[style]
        d.text(style, midleft=(r.x + 10, y), fontsize=17, color=settings.WHITE if style == top else settings.GREY)
        d.filled_rect(Rect(r.x + 104, y - 5, 120, 10), (40, 30, 60))
        d.filled_rect(Rect(r.x + 104, y - 5, int(120 * p), 10), settings.NEON_PINK if style == top else (120, 80, 160))
        d.text(f"{p * 100:3.0f}%", midleft=(r.x + 230, y), fontsize=17, color=settings.WHITE)
    d.text(f"STRATEGY: {ai.strategy}", midleft=(r.x + 10, r.y + 152), fontsize=22, color=settings.GOLD)
    q = ai.strategist.q[ai.style]
    best = max(q, key=q.get)
    d.text(f"learned vs {ai.style}: {best} ({q[best]:+.2f})", midleft=(r.x + 10, r.y + 176), fontsize=17,
           color=settings.NEON_CYAN)


def draw_beat_track():
    cx, y, gap = WIDTH / 2, settings.GROUND_Y + 36, 90
    beats = game.clock.song_time() / game.clock.spb
    screen.draw.circle((cx, y), 14, settings.WHITE)  # noqa: F821
    first = int(beats)
    for k in range(first, first + 4):
        dist = (k - beats) * gap
        if dist < -4:
            continue
        for x in (cx - dist, cx + dist):
            screen.draw.filled_circle((x, y), 8, settings.GOLD if k % 4 == 0 else settings.NEON_PINK)  # noqa: F821


def draw_fight():
    m = game.match
    draw_beat_track()
    for w in m.waves:
        for i, h in enumerate((40, 28, 16)):
            x = w["x"] - w["dir"] * i * 16
            screen.draw.filled_rect(Rect(int(x - 6), settings.GROUND_Y - h, 12, h), settings.GOLD)  # noqa: F821
    order = sorted(m.fighters, key=lambda f: f.state == "attack")
    for f in order:
        pygame.draw.ellipse(screen.surface, (34, 14, 58), (f.x - 40, settings.GROUND_Y - 5, 80, 12))  # noqa: F821
        f.draw()
    if game.show_boxes:
        for f in m.fighters:
            screen.draw.rect(f.hurtbox(), settings.NEON_CYAN)  # noqa: F821
            hb = f.active_hitbox()
            if hb:
                screen.draw.rect(hb, settings.RED)  # noqa: F821
            label = f"{f.state} {f.move_name} {f.move_frame if f.move else ''}"
            screen.draw.text(label, midbottom=(f.x, f.y - 175), fontsize=18, color=settings.WHITE)  # noqa: F821
    game.effects.draw(screen)  # noqa: F821
    draw_hud()
    text, t, kind = game.announcement
    if t > 0:
        size = 110 if kind != "round" else 80
        colour = settings.GOLD if kind != "ko" else settings.RED
        txt(text, (WIDTH / 2, 235), size, colour)
    if m.phase == "over":
        w = m.fighters[m.winner]
        txt(f"{w.stats['title']} WINS", (WIDTH / 2, 235), 90, w.stats["colour"])
    if game.paused:
        shade(Rect(0, 0, WIDTH, HEIGHT), 170)
        txt("PAUSED", (WIDTH / 2, 230), 90, settings.WHITE)
        txt("ESC resume · Q quit to menu", (WIDTH / 2, 300), 30, settings.GREY)


def draw_result():
    r = game.result
    m = game.match
    shade(Rect(40, 20, WIDTH - 80, 500), 225)
    title = "YOU WIN!" if r["won"] else "DEFEATED" if game.mode == "arcade" else f"{r['winner'].stats['title']} WINS!"
    if game.mode == "versus":
        title = f"PLAYER {m.winner + 1} WINS!"
    txt(title, (WIDTH / 2, 62), 72, settings.GOLD if r["won"] else settings.NEON_PINK)
    for side in range(2):
        s = r["stats"][side]
        f = m.fighters[side]
        x = 250 if side == 0 else WIDTH - 250
        txt(("SHADOW " if f.prefix else "") + f.stats["title"], (x, 120), 38, f.stats["colour"])
        beat_pct = 100 * s["on_beat"] / s["attacks"] if s["attacks"] else 0
        lines = [f"damage {s['damage']}", f"hits {s['hits']}   blocked {s['blocked']}",
                 f"max combo {s['max_combo']}   counters {s['counters']}",
                 f"throws {s['throws']}   specials {s['specials']}", f"on the beat {beat_pct:.0f}%"]
        for i, line in enumerate(lines):
            screen.draw.text(line, center=(x, 160 + i * 28), fontsize=26, color=settings.WHITE)  # noqa: F821
    ai = r["ai"]
    if ai and ai.log:
        styles = [row["style"] for row in ai.log]
        read = max(set(styles), key=styles.count)
        q = ai.strategist.q[read]
        best = max(q, key=q.get)
        txt("WHAT SHE LEARNED ABOUT YOU", (WIDTH / 2, 330), 32, (200, 120, 255))
        txt(f"You fight like a {read} player ({100 * styles.count(read) / len(styles):.0f}% of her reads)",
            (WIDTH / 2, 368), 28, settings.WHITE)
        txt(f"Her best answer so far: {best}  ·  she will remember this", (WIDTH / 2, 400), 26, settings.NEON_CYAN)
    nxt = "next fight" if game.mode == "arcade" and r["won"] else "menu"
    txt(f"ANY KEY: {nxt}", (WIDTH / 2, 480), 28, settings.GOLD)


def draw_champion():
    t = time.perf_counter()
    shade(Rect(40, 30, WIDTH - 80, 440), 215)
    sprite(f"{game.picks[0]}_flex_r", (WIDTH / 2, 420), 1.5)
    txt("CHAMPION!", (WIDTH / 2, 90), 110, settings.GOLD)
    txt("You beat your own shadow. The city has its beat back.", (WIDTH / 2, 160), 30, settings.WHITE)
    if int(t * 2) % 2:
        txt("ANY KEY", (WIDTH / 2, 450), 30, settings.NEON_CYAN)


pgzrun.go()
