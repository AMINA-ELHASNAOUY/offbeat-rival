"""Procedural sprites for OFFBEAT: three muscular fighters, the Glitch brawlers and the Bass Boss.

Everything is drawn with pygame shapes, so there are no copyright questions and the art
can be re-styled by editing colours here. Run through tools/make_assets.py.
"""
import math

import pygame

OX, OY = 12, 14           # margin so fists, kicks and hair never clip
FW, FH = 84 + 2 * OX, 116 + OY   # fighter canvas; feet touch the bottom edge

FIGHTER_STYLE = {
    # skin, hair, top, shorts, gloves/boots, accent, hair style, body width
    "nova": dict(skin=(196, 132, 96), hair=(45, 25, 50), top=(255, 79, 216), shorts=(70, 30, 110),
                 gloves=(80, 230, 255), accent=(80, 230, 255), style="ponytail", wide=1.0),
    "krush": dict(skin=(122, 80, 56), hair=(25, 15, 25), top=(255, 170, 40), shorts=(30, 25, 40),
                  gloves=(235, 60, 70), accent=(255, 210, 80), style="puff", wide=1.18),
    "blitz": dict(skin=(236, 192, 160), hair=(170, 245, 255), top=(60, 200, 240), shorts=(25, 40, 90),
                  gloves=(255, 220, 60), accent=(255, 255, 255), style="undercut", wide=0.95),
}

# Pose = joint positions on the 84x116 canvas, facing right.
# arms: (shoulder, elbow, fist); legs: (hip, knee, foot)
BASE = dict(
    back_arm=((28, 38), (20, 54), (30, 44)),
    front_arm=((54, 38), (64, 54), (64, 40)),
    back_leg=((36, 74), (32, 92), (30, 112)),
    front_leg=((48, 74), (54, 92), (56, 112)),
    lean=0, lift=0,
)


def pose(**changes):
    p = dict(BASE)
    p.update(changes)
    return p


POSES = {
    "idle0": pose(),
    "idle1": pose(lift=2, front_arm=((54, 40), (64, 56), (64, 42)), back_arm=((28, 40), (20, 56), (30, 46))),
    "run": pose(back_leg=((36, 74), (26, 90), (20, 106)), front_leg=((48, 74), (60, 88), (64, 104)),
                back_arm=((28, 38), (22, 54), (34, 58)), front_arm=((54, 38), (62, 50), (70, 40))),
    "jump": pose(back_leg=((36, 74), (30, 88), (36, 100)), front_leg=((48, 74), (60, 84), (58, 100)),
                 back_arm=((28, 38), (16, 30), (12, 16)), front_arm=((54, 38), (66, 30), (72, 18))),
    "punch": pose(lean=3, front_arm=((54, 38), (68, 38), (82, 36)), back_arm=((28, 38), (22, 52), (34, 44)),
                  back_leg=((36, 74), (26, 92), (20, 112))),
    "kick": pose(lean=-4, front_leg=((48, 72), (66, 66), (83, 60)), back_leg=((36, 74), (34, 92), (32, 112)),
                 front_arm=((54, 38), (60, 52), (54, 40)), back_arm=((28, 38), (14, 46), (6, 40))),
    "hurt": pose(lean=-6, front_arm=((54, 38), (66, 26), (72, 14)), back_arm=((28, 38), (16, 28), (10, 16)),
                 front_leg=((48, 74), (58, 92), (64, 112))),
    "uppercut": pose(lean=2, front_arm=((54, 36), (64, 20), (62, 2)), back_arm=((28, 38), (22, 54), (34, 46)),
                     back_leg=((36, 74), (28, 92), (24, 112))),
    "slam": pose(front_arm=((54, 36), (58, 16), (46, 2)), back_arm=((28, 36), (26, 16), (38, 2)),
                 back_leg=((36, 74), (24, 92), (18, 112)), front_leg=((48, 74), (62, 92), (68, 112))),
    "dash": pose(lean=8, front_arm=((56, 40), (70, 44), (83, 46)), back_arm=((30, 40), (18, 46), (6, 42)),
                 back_leg=((38, 74), (22, 86), (8, 96)), front_leg=((50, 74), (60, 92), (62, 112))),
    # ---- OFFBEAT: RIVAL fighting-game poses ----
    "crouch": pose(lift=24, back_leg=((36, 98), (22, 100), (28, 112)), front_leg=((48, 98), (66, 96), (60, 112))),
    "block": pose(lean=-2, front_arm=((54, 38), (66, 48), (60, 24)), back_arm=((28, 38), (46, 52), (58, 30))),
    "crouch_block": pose(lift=24, back_leg=((36, 98), (22, 100), (28, 112)), front_leg=((48, 98), (66, 96), (60, 112)),
                         front_arm=((54, 38), (66, 48), (60, 24)), back_arm=((28, 38), (46, 52), (58, 30))),
    "low": pose(lift=24, back_leg=((36, 98), (22, 100), (28, 112)), front_leg=((48, 98), (66, 96), (60, 112)),
                front_arm=((54, 40), (68, 44), (82, 46)), back_arm=((28, 38), (22, 52), (34, 44))),
    "sweep": pose(lift=30, lean=-4, back_leg=((36, 104), (22, 104), (26, 112)), front_leg=((48, 104), (66, 108), (84, 112)),
                  front_arm=((54, 38), (48, 56), (40, 70)), back_arm=((28, 38), (14, 54), (8, 70))),
    "air_kick": pose(back_leg=((36, 74), (30, 86), (38, 96)), front_leg=((48, 74), (66, 84), (82, 98)),
                     front_arm=((54, 38), (64, 30), (70, 20)), back_arm=((28, 38), (14, 34), (6, 24))),
    "grab": pose(lean=4, front_arm=((54, 38), (70, 40), (83, 46)), back_arm=((28, 38), (52, 44), (76, 50)),
                 back_leg=((36, 74), (26, 92), (20, 112))),
    "flex": pose(front_arm=((54, 36), (72, 30), (66, 10)), back_arm=((28, 36), (10, 30), (16, 10))),
}


def limb(surf, colour, a, b, width):
    pygame.draw.line(surf, colour, a, b, width)
    pygame.draw.circle(surf, colour, a, width // 2)
    pygame.draw.circle(surf, colour, b, width // 2)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def draw_fighter(name, pose_name):
    st = FIGHTER_STYLE[name]
    p = POSES[pose_name]
    surf = pygame.Surface((FW, FH), pygame.SRCALPHA)
    wide = st["wide"]
    lean, lift = p["lean"], p["lift"]

    def bx(x):                          # widen the body around its centre line
        return int(41 + (x - 41) * wide) + OX

    def up(pt, body=True):
        x, y = pt
        return (bx(x) + (lean if body else 0), y + lift + OY)

    skin, dark_skin = st["skin"], shade(st["skin"], 0.78)

    # ---- back limbs (darker, behind the body) ----
    hip, knee, foot = p["back_leg"]
    limb(surf, shade(st["shorts"], 0.8), (bx(hip[0]), hip[1] + OY), (bx(knee[0]), knee[1] + OY), 15)
    limb(surf, dark_skin, (bx(knee[0]), knee[1] + OY), (bx(foot[0]), foot[1] + OY - 6), 12)
    pygame.draw.rect(surf, shade(st["gloves"], 0.75), (bx(foot[0]) - 7, foot[1] + OY - 10, 15, 10), border_radius=3)
    sh, el, fi = p["back_arm"]
    limb(surf, dark_skin, up(sh), up(el), 13)
    limb(surf, dark_skin, up(el), up(fi), 11)
    pygame.draw.circle(surf, shade(st["gloves"], 0.75), up(fi), 8)

    # ---- torso ----
    torso = [up((26, 34)), up((56, 34)), up((50, 66)), up((32, 66))]
    pygame.draw.polygon(surf, skin, torso)
    pygame.draw.circle(surf, skin, up((27, 38)), 9)          # deltoids
    pygame.draw.circle(surf, skin, up((55, 38)), 9)
    top = [up((24, 32)), up((58, 32)), up((54, 50)), up((28, 50))]
    pygame.draw.polygon(surf, st["top"], top)                # sports top
    pygame.draw.line(surf, st["accent"], up((28, 48)), up((54, 48)), 2)
    for yy in (55, 61):                                       # abs
        pygame.draw.line(surf, dark_skin, up((34, yy)), up((48, yy)), 2)
    pygame.draw.line(surf, dark_skin, up((41, 51)), up((41, 65)), 2)
    pygame.draw.rect(surf, st["shorts"], (*up((30, 64)), int(24 * wide), 13), border_radius=3)
    pygame.draw.rect(surf, st["accent"], (*up((30, 64)), int(24 * wide), 3))

    # ---- front leg ----
    hip, knee, foot = p["front_leg"]
    limb(surf, st["shorts"], (bx(hip[0]), hip[1] + OY), (bx(knee[0]), knee[1] + OY), 16)
    limb(surf, skin, (bx(knee[0]), knee[1] + OY), (bx(foot[0]), foot[1] + OY - 6), 13)
    pygame.draw.circle(surf, dark_skin, (bx(knee[0]), knee[1] + OY), 3)
    fx, fy = bx(foot[0]), foot[1] + OY
    if pose_name == "kick":
        pygame.draw.rect(surf, st["gloves"], (fx - 6, fy - 9, 12, 14), border_radius=4)
    else:
        pygame.draw.rect(surf, st["gloves"], (fx - 7, fy - 10, 16, 10), border_radius=3)

    # ---- head ----
    hx, hy = up((44, 18))
    pygame.draw.rect(surf, skin, (hx - 5, hy + 8, 10, 10))   # neck
    if st["style"] == "ponytail":
        pygame.draw.polygon(surf, st["hair"], [(hx - 8, hy - 6), (hx - 26, hy + 4), (hx - 20, hy + 12), (hx - 8, hy + 2)])
    if st["style"] == "puff":
        pygame.draw.circle(surf, st["hair"], (hx - 1, hy - 10), 12)
    pygame.draw.circle(surf, skin, (hx, hy), 11)
    pygame.draw.arc(surf, st["hair"], (hx - 12, hy - 13, 24, 22), 0.2, math.pi, 7)
    if st["style"] == "undercut":
        pygame.draw.polygon(surf, st["hair"], [(hx - 10, hy - 6), (hx + 2, hy - 15), (hx + 16, hy - 8), (hx + 6, hy - 4)])
    pygame.draw.rect(surf, st["accent"] if st["style"] != "undercut" else st["top"], (hx - 11, hy - 5, 22, 4))
    pygame.draw.circle(surf, (25, 15, 30), (hx + 5, hy + 1), 2)                       # eye
    pygame.draw.line(surf, (25, 15, 30), (hx + 2, hy - 3), (hx + 8, hy - 2), 2)       # brow
    pygame.draw.line(surf, shade(skin, 0.6), (hx + 4, hy + 6), (hx + 8, hy + 6), 1)   # mouth

    # ---- front arm (on top) with bicep ----
    sh, el, fi = p["front_arm"]
    limb(surf, skin, up(sh), up(el), 14)
    mid = ((up(sh)[0] + up(el)[0]) // 2, (up(sh)[1] + up(el)[1]) // 2)
    pygame.draw.circle(surf, skin, mid, 8)
    pygame.draw.circle(surf, shade(skin, 1.12), (mid[0] - 1, mid[1] - 2), 3)       # muscle highlight
    limb(surf, skin, up(el), up(fi), 12)
    pygame.draw.circle(surf, st["gloves"], up(fi), 9)
    pygame.draw.circle(surf, shade(st["gloves"], 1.25), (up(fi)[0] - 2, up(fi)[1] - 2), 3)

    if pose_name == "dash":
        for yy in (30, 50, 70, 90):
            pygame.draw.line(surf, st["accent"], (0, yy + OY), (OX + 8, yy + OY), 2)
    return surf


FIGHTER_POSES = ["idle0", "idle1", "run", "jump", "punch", "kick", "hurt",
                 "crouch", "block", "crouch_block", "low", "sweep", "air_kick", "grab", "flex"]
FIGHTER_SCALE = 1.3        # 1v1 duels: bigger fighters
SPECIAL_POSE = {"nova": "uppercut", "krush": "slam", "blitz": "dash"}


def knocked_down(name):
    """Lying on the floor: the hurt pose rotated onto its back."""
    hurt = draw_fighter(name, "hurt")
    lying = pygame.transform.rotate(hurt, 78)
    canvas = pygame.Surface((FW, FH), pygame.SRCALPHA)
    canvas.blit(lying, lying.get_rect(midbottom=(FW // 2 - 6, FH + 10)))
    return canvas


def shadow(img):
    """The champion: a dark mirror of your fighter with glowing edges."""
    dark = img.copy()
    dark.fill((70, 40, 120, 255), special_flags=pygame.BLEND_RGBA_MULT)
    glow = pygame.mask.from_surface(img).outline()
    if len(glow) > 2:
        pygame.draw.lines(dark, (200, 120, 255), True, glow, 1)
    return dark


def fighter_images():
    """Yields (name, surface) for every fighter pose, both directions, plus the shadow champion versions."""
    for name in FIGHTER_STYLE:
        for pose_name in FIGHTER_POSES + ["special", "down"]:
            if pose_name == "down":
                img = knocked_down(name)
            else:
                img = draw_fighter(name, SPECIAL_POSE[name] if pose_name == "special" else pose_name)
            img = pygame.transform.smoothscale(img, (int(FW * FIGHTER_SCALE), int(FH * FIGHTER_SCALE)))
            for prefix, version in (("", img), ("shadow_", shadow(img))):
                yield f"{prefix}{name}_{pose_name}_r", version
                yield f"{prefix}{name}_{pose_name}_l", pygame.transform.flip(version, True, False)


# ---------------- Glitch brawlers ----------------
def eye(surf, x, y, r=5, angry=True):
    pygame.draw.circle(surf, (255, 255, 255), (x, y), r)
    pygame.draw.circle(surf, (20, 10, 30), (x + 1, y), max(2, r // 2))
    if angry:
        pygame.draw.line(surf, (20, 10, 30), (x - r, y - r - 1), (x + r, y - r + 2), 2)


def fists(surf, colour, y, w):
    pygame.draw.circle(surf, colour, (6, y), 6)
    pygame.draw.circle(surf, colour, (w - 6, y), 6)


def glitch_images():
    out = {}
    s = pygame.Surface((48, 46), pygame.SRCALPHA)                       # BLIP: angry red cube with fists
    pygame.draw.rect(s, (255, 70, 90), (8, 6, 32, 34), border_radius=7)
    pygame.draw.rect(s, (255, 150, 160), (8, 6, 32, 7), border_radius=7)
    eye(s, 24, 22, 7)
    fists(s, (200, 40, 60), 28, 48)
    pygame.draw.rect(s, (120, 20, 40), (14, 40, 8, 6))
    pygame.draw.rect(s, (120, 20, 40), (26, 40, 8, 6))
    out["blip"] = s

    s = pygame.Surface((52, 56), pygame.SRCALPHA)                       # BOUNCER: green, on a spring
    pygame.draw.lines(s, (180, 255, 120), False, [(16, 55), (36, 50), (16, 45), (36, 40)], 4)
    pygame.draw.rect(s, (90, 220, 90), (8, 2, 36, 36), border_radius=9)
    eye(s, 18, 18)
    eye(s, 34, 18)
    fists(s, (50, 160, 60), 24, 52)
    out["bouncer"] = s

    s = pygame.Surface((54, 54), pygame.SRCALPHA)                       # SHOOTER: purple turret
    pygame.draw.rect(s, (150, 80, 255), (6, 18, 42, 36), border_radius=8)
    pygame.draw.circle(s, (190, 130, 255), (27, 20), 15)
    pygame.draw.rect(s, (255, 170, 60), (23, 0, 8, 14))
    eye(s, 27, 21, 6)
    out["shooter"] = s

    s = pygame.Surface((66, 64), pygame.SRCALPHA)                       # SPLITTER: big cracked cyan cube
    pygame.draw.rect(s, (60, 200, 230), (8, 4, 50, 54), border_radius=10)
    pygame.draw.lines(s, (10, 60, 90), False, [(33, 4), (28, 20), (38, 34), (30, 58)], 3)
    eye(s, 21, 22, 6)
    eye(s, 45, 22, 6)
    fists(s, (30, 140, 170), 38, 66)
    pygame.draw.rect(s, (20, 90, 120), (16, 58, 10, 6))
    pygame.draw.rect(s, (20, 90, 120), (40, 58, 10, 6))
    out["splitter"] = s

    s = pygame.Surface((170, 160), pygame.SRCALPHA)                     # BASS BOSS: a giant angry speaker
    pygame.draw.rect(s, (40, 20, 60), (20, 10, 130, 140), border_radius=16)
    pygame.draw.rect(s, (255, 79, 216), (20, 10, 130, 140), 4, border_radius=16)
    for cy, r in ((52, 30), (112, 26)):
        pygame.draw.circle(s, (20, 10, 30), (85, cy), r)
        pygame.draw.circle(s, (120, 60, 160), (85, cy), r, 5)
        pygame.draw.circle(s, (255, 79, 216), (85, cy), r // 3)
    eye(s, 60, 40, 9)
    eye(s, 110, 40, 9)
    pygame.draw.circle(s, (235, 60, 70), (12, 100), 16)                # fists
    pygame.draw.circle(s, (235, 60, 70), (158, 100), 16)
    pygame.draw.rect(s, (30, 15, 45), (40, 148, 26, 12))
    pygame.draw.rect(s, (30, 15, 45), (104, 148, 26, 12))
    out["bassboss"] = s
    # brawlers should feel like a fair match for the fighters: scale them up
    for name, img in out.items():
        k = 1.2 if name == "bassboss" else 1.4
        out[name] = pygame.transform.smoothscale(img, (int(img.get_width() * k), int(img.get_height() * k)))
    return out


def flash(surf):
    white = surf.copy()
    white.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
    return white
