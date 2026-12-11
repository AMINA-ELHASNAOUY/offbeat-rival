"""Import the human-made sprite sheets and background into game images.

Sheets: art_src/warrior.png (162 px frames) and art_src/wizard.png (250 px frames), from the
MIT-licensed Street_Fighter repo by Aaditya Panda (sprites originally by LuizMelo). Rows:
idle, run, jump, attack1, attack2, hit, death. Every frame is cropped to a shared box so the
feet stay put, scaled, flipped for facing left, and saved as images/<skin>_<anim>_<n>_<r|l>.png.
The third fighter (ROGUE) and the shadow champion are recolours made here.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art_src")
OUT = os.path.join(ROOT, "images")
ANIMS = ("idle", "run", "jump", "attack1", "attack2", "hit", "death")
SHEETS = {
    "warrior": dict(file="warrior.png", size=162, counts=(10, 8, 1, 7, 7, 3, 7)),
    "wizard": dict(file="wizard.png", size=250, counts=(8, 8, 1, 8, 8, 3, 7)),
}
TARGET_IDLE_HEIGHT = 175       # px on screen


def frames(sheet, size, counts):
    out = {}
    for row, (anim, n) in enumerate(zip(ANIMS, counts)):
        out[anim] = [sheet.subsurface((i * size, row * size, size, size)).copy() for i in range(n)]
    return out


def tint(img, mult, add=(0, 0, 0)):
    s = img.copy()
    s.fill((*mult, 255), special_flags=pygame.BLEND_RGBA_MULT)
    if any(add):
        s.fill((*add, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return s


def main():
    pygame.init()
    pygame.display.set_mode((8, 8))
    for skin, spec in SHEETS.items():
        sheet = pygame.image.load(os.path.join(SRC, spec["file"])).convert_alpha()
        fr = frames(sheet, spec["size"], spec["counts"])
        box = None
        for lst in fr.values():
            for f in lst:
                r = f.get_bounding_rect()
                if r.width:
                    box = r if box is None else box.union(r)
        cx = spec["size"] // 2                 # characters stand at the frame centre
        half = max(cx - box.left, box.right - cx)
        box = pygame.Rect(cx - half, box.top, 2 * half, box.height)
        idle_h = fr["idle"][0].get_bounding_rect().height
        k = TARGET_IDLE_HEIGHT / idle_h
        variants = {skin: None}
        if skin == "warrior":
            variants["rogue"] = ((235, 190, 255), (10, 0, 30))
        for name, colour in list(variants.items()):
            variants[f"shadow_{name}"] = ("shadow", colour)
        for name, colour in variants.items():
            for anim, lst in fr.items():
                for i, f in enumerate(lst):
                    img = f.subsurface(box).copy()
                    img = pygame.transform.scale(img, (int(box.width * k), int(box.height * k)))
                    if colour == "shadow" or (isinstance(colour, tuple) and colour[0] == "shadow"):
                        base = colour[1] if isinstance(colour, tuple) else None
                        if base:
                            img = tint(img, *base)
                        img = tint(img, (90, 60, 150))
                    elif colour:
                        img = tint(img, *colour)
                    for d, im in (("r", img), ("l", pygame.transform.flip(img, True, False))):
                        pygame.image.save(im, os.path.join(OUT, f"{name}_{anim}_{i}_{d}.png"))
                    if anim == "idle" and i == 0:        # a crouch made from the idle pose
                        squash = pygame.transform.scale(img, (img.get_width(), int(img.get_height() * 0.8)))
                        canvas = pygame.Surface(img.get_size(), pygame.SRCALPHA)
                        canvas.blit(squash, (0, img.get_height() - squash.get_height()))
                        for d, im in (("r", canvas), ("l", pygame.transform.flip(canvas, True, False))):
                            pygame.image.save(im, os.path.join(OUT, f"{name}_crouch_0_{d}.png"))
        print(skin, "frame box", box, "scale", round(k, 2), "->", int(box.width * k), "x", int(box.height * k))
    bg = pygame.image.load(os.path.join(SRC, "bg.jpg")).convert()
    w = int(bg.get_width() * 540 / bg.get_height())
    big = pygame.transform.smoothscale(bg, (w, 540))
    pygame.image.save(big.subsurface(((w - 960) // 2, 0, 960, 540)), os.path.join(OUT, "stage.png"))
    print("stage ok")


if __name__ == "__main__":
    main()
