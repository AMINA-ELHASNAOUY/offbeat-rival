"""Every tunable number in one place, so balancing never means hunting through code."""

TITLE = "OFFBEAT"
WIDTH = 960
HEIGHT = 540
GROUND_Y = 470            # y of the floor surface
TILE = 40                 # one Glitch step

# ---------------- the beat ----------------
BPM = 120
SONG_LENGTH = 120.0       # seconds
# Timing windows in seconds, checked best-first (slide 2: PERFECT ±0.10, GOOD ±0.20).
TIERS = (
    ("PERFECT", 0.10),
    ("GOOD", 0.20),
)
# Shift the beat grid if the sound reaches your ears late (Bluetooth headphones!).
# Change it in-game with [ and ]; positive = beats arrive later.
AUDIO_OFFSET = 0.0

# ---------------- "bring the beat back": music layers ----------------
# (layer name, sound file, combo needed). Drums never leave; the rest return as you play well.
LAYERS = (
    ("DRUMS", "stem_drums", 0),
    ("BASS", "stem_bass", 10),
    ("LEAD", "stem_lead", 25),
)
LAYER_FADE = 2.5          # volume per second when a layer comes back or drops out

# ---------------- the fighter ----------------
MOVE_SPEED = 330          # px/s
GRAVITY = 2200            # px/s^2
JUMP_SPEED = 820          # px/s, upward
MAX_JUMPS = 2             # Nova's double jump
HEARTS = 3
INVINCIBLE = 1.2          # seconds of safety after a hit
PLATFORMS = ((150, 330), (630, 330), (390, 220))   # top-left of each 180 px platform

# ---------------- shooting ----------------
BULLET_SPEED = 950
BULLET_RADIUS = 6
FAN_DEGREES = 12          # PERFECT triple shot spread
SHOT_COOLDOWN = 0.12      # stops machine-gun clicking

# ---------------- combo, score, FLEX ----------------
COMBO_X2 = 10
COMBO_X4 = 25
FLEX_AT = 50              # every 50 combo
FLEX_BEATS = 8            # piercing shots for 8 beats
POINTS_PER_HIT = 10
POINTS_PER_KILL = 50

# ---------------- Glitches ----------------
GLITCH_HP = {"blip": 2, "bouncer": 3, "shooter": 3, "splitter": 3}
MAX_GLITCHES = 10
ENEMY_BULLET_SPEED = 330
BOUNCER_JUMP = 650

# ---------------- the setlist (slide 9) ----------------
# start (s), banner, subtitle, Glitch types that spawn, spawn every N beats, how many at once
SECTIONS = (
    (0, "INTRO", "learn the beat", (), 0, 0),
    (10, "VERSE 1", "Blips march", ("blip",), 4, 1),
    (30, "CHORUS", "Bouncers jump", ("blip", "bouncer"), 4, 1),
    (45, "VERSE 2", "Shooters fire", ("blip", "shooter", "bouncer"), 4, 1),
    (65, "BRIDGE", "Splitters split", ("splitter", "bouncer", "blip"), 4, 1),
    (80, "BUILD-UP", "double spawns", ("blip", "bouncer", "shooter", "splitter"), 4, 2),
    (90, "THE DROP", "everything!", ("blip", "bouncer", "shooter", "splitter"), 2, 1),
)

# ---------------- colours (neon city) ----------------
BG_DARK = (12, 6, 30)
BG_PULSE = (40, 14, 70)
BG_FLEX = (90, 40, 10)
FLOOR = (60, 25, 100)
NEON_PINK = (255, 79, 216)
NEON_CYAN = (80, 230, 255)
GOLD = (255, 210, 80)
RED = (255, 70, 90)
WHITE = (240, 240, 255)
GREY = (140, 130, 170)
JUDGE_COLOURS = {"PERFECT": GOLD, "GOOD": NEON_CYAN, "MISS": GREY}
GLITCH_COLOURS = {"blip": (255, 70, 90), "bouncer": (90, 220, 90),
                  "shooter": (150, 80, 255), "splitter": (60, 200, 230)}

HIGHSCORE_FILE = "highscore.json"

# Presentation shortcuts for recording a demo (see README). Set False for normal play.
DEMO_KEYS = True
