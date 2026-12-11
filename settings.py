"""Every tunable number in one place, so balancing never means hunting through code."""

TITLE = "OFFBEAT: RIVAL"
WIDTH = 960
HEIGHT = 540
GROUND_Y = 470            # y of the floor
WALL_L, WALL_R = 50, 910  # arena edges (fighter centres)
START_FULLSCREEN = True   # F (in menus) or F11 switches between fullscreen and a window
TICK = 1 / 60             # the fight runs at a fixed 60 steps per second, so frame data is exact

# ---------------- the beat ----------------
BPM = 140                 # "Hard Battle 2" by MintoDog
# Timing windows in seconds, checked best-first.
TIERS = (
    ("PERFECT", 0.08),
    ("GOOD", 0.15),
)
AUDIO_OFFSET = 0.0        # change in-game with [ and ]; positive = beats arrive later
FIRST_BEAT = 0.005          # where the first beat sits in the song (set by tools/import_music.py)
ON_BEAT_DAMAGE = 1.3      # an attack started on the beat hits 30 % harder...
ON_BEAT_RECOVERY = 0.7    # ...and recovers 30 % faster

# "bring the beat back": music layers return as you chain on-beat attacks
LAYERS = (
    ("DRUMS", "stem_drums", 0),
    ("BASS", "stem_bass", 5),
    ("LEAD", "stem_lead", 12),
)
LAYER_FADE = 2.5

# ---------------- fighters ----------------
# hp, walk speed px/s, jump speed, damage multiplier, frames removed from every startup
FIGHTERS = {
    "nova": dict(title="WARRIOR", skin="warrior", tagline="All-rounder, deadly anti-air", hp=100, walk=230, jump=860, power=1.0,
                 quick=0, special="RISING UPPERCUT", special_text="invincible launcher, beats jump-ins",
                 colour=(255, 79, 216)),
    "krush": dict(title="WIZARD", skin="wizard", tagline="Slow, tough, huge damage", hp=120, walk=175, jump=760, power=1.25,
                  quick=0, special="EARTHQUAKE SLAM", special_text="a low shockwave across the floor",
                  colour=(255, 170, 40)),
    "blitz": dict(title="ROGUE", skin="rogue", tagline="Fastest blade in the city", hp=92, walk=270, jump=840, power=0.9,
                  quick=1, special="LIGHTNING DASH", special_text="crosses the screen in a blink",
                  colour=(80, 230, 255)),
}
FIGHTER_ORDER = ("nova", "krush", "blitz")
# frames per animation row in the imported sprite sheets
SKIN_FRAMES = {"warrior": dict(idle=10, run=8, jump=1, attack1=7, attack2=7, hit=3, death=7),
               "rogue": dict(idle=10, run=8, jump=1, attack1=7, attack2=7, hit=3, death=7),
               "wizard": dict(idle=8, run=8, jump=1, attack1=8, attack2=8, hit=3, death=7)}
GRAVITY = 2600
METER_MAX = 100
SPECIAL_COST = 50

# ---------------- frame data (60 fps frames) ----------------
# startup/active/recovery frames, damage, hitstun, blockstun, knockback px/s,
# level: "mid" (block standing or crouching), "low" (crouch-block only), "overhead" (stand-block only)
# box: hitbox relative to the attacker's feet, facing right: (x from centre, y above feet, w, h)
MOVES = {
    "jab": dict(startup=5, active=3, recovery=8, damage=5, hitstun=15, blockstun=10, knock=160,
                level="mid", box=(18, 112, 70, 26), pose="punch", cancel=("jab", "kick", "low", "special")),
    "kick": dict(startup=9, active=4, recovery=15, damage=9, hitstun=19, blockstun=12, knock=280,
                 level="mid", box=(20, 92, 96, 34), pose="kick", cancel=("special",)),
    "low": dict(startup=5, active=3, recovery=9, damage=4, hitstun=14, blockstun=9, knock=120,
                level="low", box=(18, 56, 74, 24), pose="low", cancel=("low", "sweep", "special")),
    "sweep": dict(startup=10, active=4, recovery=22, damage=8, hitstun=0, blockstun=13, knock=200,
                  level="low", box=(20, 26, 104, 26), pose="sweep", knockdown=True, cancel=()),
    "air": dict(startup=5, active=18, recovery=4, damage=8, hitstun=17, blockstun=11, knock=200,
                level="overhead", box=(8, 82, 76, 52), pose="air_kick", cancel=()),
    "throw": dict(startup=4, active=2, recovery=26, damage=12, hitstun=0, blockstun=0, knock=380,
                  level="throw", box=(18, 120, 62, 100), pose="grab", knockdown=True, cancel=()),
}
SPECIALS = {
    "nova": dict(startup=3, active=9, recovery=24, damage=14, hitstun=0, blockstun=16, knock=200,
                 level="mid", box=(4, 210, 70, 150), pose="special", knockdown=True, invincible=10,
                 rise=-950, cancel=()),
    "krush": dict(startup=14, active=2, recovery=20, damage=12, hitstun=0, blockstun=16, knock=260,
                  level="low", box=(0, 0, 0, 0), pose="special", knockdown=True, wave=True, cancel=()),
    "blitz": dict(startup=6, active=16, recovery=18, damage=11, hitstun=22, blockstun=14, knock=360,
                  level="mid", box=(10, 110, 64, 60), pose="special", dash=950, cancel=()),
}
COMBO_SCALING = 0.12      # each extra hit in a combo does 12 % less (minimum 40 %)
HITSTOP_LIGHT = 4         # frames frozen when a hit lands
HITSTOP_HEAVY = 8
KNOCKDOWN_FRAMES = 42
WAKEUP_INVINCIBLE = 12
THROW_TECH_WINDOW = 8     # press throw within 8 frames of being grabbed to break it
INPUT_BUFFER = 6          # a button pressed up to 6 frames early still comes out
WAVE_SPEED = 520

# ---------------- match ----------------
ROUND_SECONDS = 60
ROUNDS_TO_WIN = 2

# ---------------- the AI rival ----------------
# reaction delay in frames, block chance, how often she attacks on the beat
AI_LEVELS = {
    1: dict(name="ROOKIE", react=24, block=0.35, aggression=0.45, explore=0.30),
    2: dict(name="FIGHTER", react=17, block=0.55, aggression=0.6, explore=0.20),
    3: dict(name="CONTENDER", react=13, block=0.7, aggression=0.7, explore=0.15),
    4: dict(name="CHAMPION", react=9, block=0.82, aggression=0.8, explore=0.10),
}
TELEMETRY_WINDOW = 6.0     # seconds of your play the rival looks at
READ_EVERY = 1.0           # she re-reads your style every second
ADAPT_EVERY = 4.0          # and re-picks her strategy every 4 seconds
STYLES = ("RUSHDOWN", "TURTLE", "JUMPER", "LOW SPAM", "KEEPAWAY", "BALANCED")
STRATEGIES = ("PRESSURE", "COUNTER", "GRAPPLER", "ANTI-AIR", "LOW GUARD", "BALANCED")
# the designer's guess at the best answer to each style; the rival starts here, then learns
COUNTER_PLAN = {"RUSHDOWN": "COUNTER", "TURTLE": "GRAPPLER", "JUMPER": "ANTI-AIR",
                "LOW SPAM": "LOW GUARD", "KEEPAWAY": "PRESSURE", "BALANCED": "BALANCED"}
MODEL_FILE = "models/style_model.json"
MEMORY_FILE = "models/rival_memory.json"
LOG_DIR = "logs"

# ---------------- coins, backstage shop, Beat Lock puzzle ----------------
COINS_FOR = {"onbeat_hit": 1, "counter": 3, "tech": 2, "throw": 1, "ko": 12}
COIN_LIFE = 7.0           # seconds before a coin on the floor disappears
COIN_PICKUP = 46          # px from the fighter's centre (the MAGNET bonus widens it)
GOLDEN_EVERY = 16         # beats between golden notes
GOLDEN_REWARD = (5, 1)    # coins if grabbed on the beat / off the beat
GOLDEN_METER = 15
# id: (name, price, description). Bonuses last for the next fight.
SHOP = (
    ("iron", "IRON BODY", 12, "+20 max health"),
    ("charged", "CHARGED UP", 10, "start with a full special"),
    ("groove", "IN THE GROOVE", 15, "on-beat hits: +45% damage instead of +30%"),
    ("magnet", "COIN MAGNET", 6, "pick up coins from 3x further away"),
    ("jammer", "SIGNAL JAMMER", 18, "scrambles her read on you for 20 s"),
)
# Beat Lock: (beats in the pattern, eighth-note hits, reward coins)
LOCKS = ((8, 3, 12), (8, 4, 18), (8, 5, 26))
LOCK_WINDOW = 0.13        # seconds either side of a note
LOCK_TRIES = 3
SAVE_FILE = "save.json"

# ---------------- colours (neon city) ----------------
BG_DARK = (12, 6, 30)
BG_PULSE = (34, 12, 60)
FLOOR = (60, 25, 100)
NEON_PINK = (255, 79, 216)
NEON_CYAN = (80, 230, 255)
GOLD = (255, 210, 80)
RED = (255, 70, 90)
WHITE = (240, 240, 255)
GREY = (140, 130, 170)
COIN = (255, 200, 40)
DARK = (8, 4, 20)

HIGHSCORE_FILE = "highscore.json"
