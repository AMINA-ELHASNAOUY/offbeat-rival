"""Every tunable number in one place, so balancing never means hunting through code."""

TITLE = "OFFBEAT"
WIDTH = 960
HEIGHT = 540
GROUND_Y = 470            # y of the floor surface

# --- the beat ---
BPM = 120
SONG = "offbeat"          # music/offbeat.ogg
SONG_LENGTH = 120.0       # seconds
# Timing windows in seconds, checked best-first (slide 2: PERFECT ±0.10, GOOD ±0.20).
TIERS = (
    ("PERFECT", 0.10),
    ("GOOD", 0.20),
)
# Shift the beat grid if the sound reaches your ears late (Bluetooth headphones!).
# Change it in-game with [ and ]; positive = beats arrive later.
AUDIO_OFFSET = 0.0

# --- the fighter ---
MOVE_SPEED = 330          # px/s
GRAVITY = 2200            # px/s^2
JUMP_SPEED = 820          # px/s, upward
MAX_JUMPS = 2             # Nova's double jump

# --- colours (neon city) ---
BG_DARK = (12, 6, 30)
BG_PULSE = (40, 14, 70)
FLOOR = (60, 25, 100)
NEON_PINK = (255, 79, 216)
NEON_CYAN = (80, 230, 255)
GOLD = (255, 210, 80)
WHITE = (240, 240, 255)
GREY = (140, 130, 170)
JUDGE_COLOURS = {"PERFECT": GOLD, "GOOD": NEON_CYAN, "MISS": GREY}
