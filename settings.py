"""Every tunable number in one place, so balancing never means hunting through code."""

TITLE = "OFFBEAT"
WIDTH = 960
HEIGHT = 540
GROUND_Y = 470            # y of the floor surface
TILE = 40                 # one Glitch step

# ---------------- the beat ----------------
BPM = 120
SONG_LENGTH = 120.0       # seconds
# Timing windows in seconds, checked best-first (proposal: PERFECT ±0.10, GOOD ±0.20).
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

# ---------------- the fighters (fighter select) ----------------
# speed px/s, jumps, hearts, damage per hit, attack cooldown (s), special move
FIGHTERS = {
    "nova": dict(title="NOVA", tagline="Fast and acrobatic", speed=340, jumps=2, hearts=3, power=1,
                 cooldown=0.14, special="RISING UPPERCUT", special_text="launches everyone near you",
                 colour=(255, 79, 216)),
    "krush": dict(title="KRUSH", tagline="Slow, huge hits", speed=255, jumps=1, hearts=4, power=2,
                  cooldown=0.20, special="EARTHQUAKE SLAM", special_text="shockwave across the floor",
                  colour=(255, 170, 40)),
    "blitz": dict(title="BLITZ", tagline="Lightning quick", speed=400, jumps=1, hearts=3, power=1,
                  cooldown=0.10, special="LIGHTNING DASH", special_text="dash through a whole line",
                  colour=(80, 230, 255)),
}
FIGHTER_ORDER = ("nova", "krush", "blitz")
GRAVITY = 2200            # px/s^2
JUMP_SPEED = 820          # px/s, upward
INVINCIBLE = 1.2          # seconds of safety after a hit
PLATFORMS = ((150, 330), (630, 330), (390, 220))   # top-left of each 180 px platform

# ---------------- melee ----------------
# reach in px in front of the fighter, height of the hit box, knockback px/s, pose time (s)
ATTACKS = {
    "punch": dict(reach=78, height=70, knock=260, lift=-180, pose_time=0.16, sound="punch"),
    "kick": dict(reach=100, height=60, knock=420, lift=-260, pose_time=0.22, sound="kick_hit"),
}
CRIT_MULT = 2             # PERFECT hit = critical
COUNTER_MULT = 3          # hit an enemy on the beat it swings = counter
COUNTER_STUN_BEATS = 2
SWING_DELAY = 0.12        # an enemy's swing lands just after the beat, so a PERFECT hit can still counter it
HITSTOP = 0.06            # freeze frames on a crit, the "crunch"
HITSTOP_BIG = 0.14        # on counters, finishers and specials
CHAIN = ("punch", "punch", "kick")   # on consecutive beats = FINISHER
FINISHER_DAMAGE = 4
POWER_PER_PERFECT = 1 / 10           # 10 PERFECT hits fill the special bar

# ---------------- combo, score, FLEX ----------------
COMBO_X2 = 10
COMBO_X4 = 25
FLEX_AT = 50              # every 50 combo
FLEX_BEATS = 8            # every hit is a crit for 8 beats, and you heal 1 heart
POINTS_PER_HIT = 10
POINTS_PER_KILL = 50
POINTS_BOSS = 2000

# ---------------- Glitches ----------------
GLITCH_HP = {"blip": 3, "bouncer": 4, "shooter": 4, "splitter": 6}
GLITCH_REACH = {"blip": 85, "bouncer": 0, "shooter": 0, "splitter": 110}
MAX_GLITCHES = 6
ENEMY_BULLET_SPEED = 330
BOUNCER_JUMP = 650

# ---------------- Bass Boss (arrives at the drop) ----------------
BOSS_HP = 60
BOSS_AT = 90.0            # song time
SHOCKWAVE_SPEED = 520     # jump over it!

# ---------------- the setlist (proposal slide 9) ----------------
# start (s), banner, subtitle, Glitch types that spawn, spawn every N beats, how many at once
SECTIONS = (
    (0, "INTRO", "warm up: hit on the beat", (), 0, 0),
    (10, "VERSE 1", "Blips march", ("blip",), 4, 1),
    (30, "CHORUS", "Bouncers jump", ("blip", "bouncer"), 4, 1),
    (45, "VERSE 2", "Shooters fire. Punch it back!", ("blip", "shooter", "bouncer"), 4, 1),
    (65, "BRIDGE", "Splitters split", ("splitter", "bouncer", "blip"), 4, 1),
    (80, "BUILD-UP", "something big is coming", ("blip", "bouncer", "shooter"), 4, 2),
    (90, "THE DROP", "THE BASS BOSS", ("blip",), 8, 1),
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
GLITCH_COLOURS = {"blip": (255, 70, 90), "bouncer": (90, 220, 90), "shooter": (150, 80, 255),
                  "splitter": (60, 200, 230), "bassboss": (255, 79, 216)}

HIGHSCORE_FILE = "highscore.json"

# Presentation shortcuts for recording a demo (see README). Set False for normal play.
DEMO_KEYS = True
