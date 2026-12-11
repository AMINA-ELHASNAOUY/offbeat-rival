# OFFBEAT: RIVAL

> **She learns how you fight.**

A 1v1 rhythm fighting game made with **Pygame Zero** for *Practices in Software Development* (Sichuan University).
Your rival is an AI that watches how you play, classifies your fighting style with a **trained model**, and
**learns which strategy beats you** — and she remembers you next time. Attacks started on the beat hit harder.

![status](https://img.shields.io/badge/build-week%205%20of%206-ff4fd8)
Art: hand-drawn pixel-art sprites (see credits below). Music: "Hard Battle 2" by MintoDog (CC0).

![classifier](https://img.shields.io/badge/style%20classifier-86.7%25%20CV%20accuracy-50e6ff)

## Run it

**Easiest:** double-click `run_mac.command` (macOS) or `run_windows.bat` (Windows).
The first run sets everything up by itself (about a minute). On macOS, if it says the file is from an
unidentified developer: right-click it → **Open** → **Open**.

Or in a terminal:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pygame-ce numpy && pip install --no-deps pgzero
python main.py
```

🎬 Videos: [`docs/fight-60s.mp4`](docs/fight-60s.mp4) (a full match) and [`docs/demo-30s.mp4`](docs/demo-30s.mp4) (Backstage and coins).
🎤 Presentation script: [`docs/presentation-script.md`](docs/presentation-script.md).

## Controls

| Player 1 | Player 2 (versus) | Action |
| --- | --- | --- |
| `A` `D` | `←` `→` | Walk. **Hold away from her to block** |
| `W` | `↑` | Jump |
| `S` | `↓` | Crouch (`S` + away = **low block**) |
| `J` | `,` | Punch (crouching: low punch) |
| `K` | `.` | Kick (crouching: **sweep**, knocks down) |
| `L` | `/` | **Throw** up close (beats blocking). Press it when grabbed to **tech** |
| `I` | `;` | **Special** (costs half the meter) |

**Backstage:** `1`–`5` buy a bonus · `P` listen to the Beat Lock · `J` play it back · `ENTER` go to the fight

`TAB` shows/hides the rival's read · `F2` shows hitboxes and frame states · `[` `]` audio offset · `ESC` pause

## The fighting system

Real fighting-game rules, driven by **frame data** at a fixed 60 steps per second (`settings.MOVES`):

| Rule | How it works |
| --- | --- |
| Startup / active / recovery | Every move has exact frame counts; a whiffed move can be **punished** in its recovery |
| High / low / overhead | Lows must be **crouch-blocked**, jump attacks must be **stand-blocked**, mids either way |
| Throws | Beat blocking; break them with a well-timed **tech** |
| Chains | jab → jab → kick → special, but only when the previous hit **connects** |
| Counter hits | Hit someone during their attack's startup: more damage and hitstun |
| Combo scaling | Each extra hit in a combo does 12 % less |
| **On the beat** | An attack started on the beat does **+30 % damage** and recovers 30 % faster |
| Bring the beat back | Chain on-beat attacks and the music layers return: bass at 5, lead at 12 |

| Fighter | Style | Special (`I`) |
| --- | --- | --- |
| **WARRIOR** | All-rounder, 100 HP | **Rising Uppercut**: invincible launcher that beats jump-ins |
| **WIZARD** | Slow, 120 HP, ×1.25 damage | **Earthquake Slam**: a low shockwave across the floor |
| **ROGUE** | Fastest walk, 1 frame faster on every move, 92 HP | **Lightning Dash**: crosses the screen in a blink |

## Coins, Backstage and the Beat Lock

- **Beat Coins** burst out of good plays (arcade mode): an on-beat hit drops 1, a throw 1, a tech 2, a counter 3,
  a K.O. 12. Walk over them to collect them before they vanish.
- Every 16 beats a **golden note** floats down. Grab it **on the beat** for 5 coins and a chunk of special meter
  (off the beat: 1 coin).
- Between arcade fights you go **BACKSTAGE**:
  - **The shop**: bonuses for the next fight: IRON BODY (+20 health), CHARGED UP (start with a full special),
    IN THE GROOVE (on-beat hits +45%), COIN MAGNET (3× pickup range), and **SIGNAL JAMMER**, which scrambles
    the rival's read on you for 20 seconds (her panel shows `SIGNAL JAMMED!`).
  - **The Beat Lock** (`puzzle.py`): a speaker plays a rhythm over two bars; play it back with `J` on exactly
    those notes and nothing else. Solve it for coins plus a free bonus. Fight 1 uses on-beat notes only;
    later locks are longer and syncopated. 3 tries.
- Coins are saved in `save.json`.

## The AI rival

```
  your play  ─►  Telemetry  ─►  StyleModel  ─►  Strategist  ─►  AIController  ─►  buttons
                 8 features     "RUSHDOWN 72%"  bandit picks a   reacts with a
                 over the last  (trained        counter-strategy human delay
                 6 seconds      classifier)     and learns       (9–24 frames)
```

1. **Telemetry** (`ai.py`): a sliding 6-second window of how you play: attack rate, distance, jump rate,
   how often you block when threatened, share of low attacks, throw rate, how much you walk forward, idle time.
2. **StyleModel**: a nearest-centroid classifier over z-scored features with softmax confidence. It labels you
   RUSHDOWN, TURTLE, JUMPER, LOW SPAM, KEEPAWAY or BALANCED, every second.
3. **Strategist**: a multi-armed bandit per style. It tries counter-strategies (PRESSURE, COUNTER, GRAPPLER,
   ANTI-AIR, LOW GUARD, BALANCED), scores each by *damage dealt − damage taken*, and keeps what works.
   It starts from the designer's guess (`settings.COUNTER_PLAN`) and **saves what it learns** to `models/rival_memory.json`.
4. **AIController**: plays through the same `Intent` interface as a keyboard. She only "sees" you as you were
   `react` frames ago (24 for the Rookie, 9 for the Champion), so she has to read you, not cheat.
   She also prefers to attack **on the beat**, so a player who listens can predict her.

### Training the classifier

```bash
python tools/train_style_model.py     # ~10 s: data generation, training, cross-validation, report
python tools/make_report_charts.py    # charts for the report (needs matplotlib)
```

`tools/sim.py` runs the **real game rules headless**. Scripted players of each style fight the rival for
180 one-minute matches; every second their telemetry becomes a training sample (`data/style_dataset.csv`,
~7,500 rows). Results are in [`reports/style_model.md`](reports/style_model.md):
**86.7 % 5-fold cross-validated accuracy** over 6 styles (chance = 16.7 %).

| | |
| --- | --- |
| ![centroids](reports/style_centroids.png) | ![confusion](reports/confusion.png) |

Example from a test match against a scripted player who switches from rushdown to turtle to jumper.
The rival's read follows each switch, and her strategy changes in response:

![last match](reports/last_match.png)

In headless tests at level 3, the rival beat scripted turtle, jumper and keepaway players in every match,
and rushdown players in 3 of 4.

## Modes

- **Arcade**: three fights, Fighter → Contender → **your own Shadow** (the Champion AI). After each fight the
  results screen tells you what she learned about you.
- **Versus**: two players on one keyboard.

## Project structure

```
main.py        screens (menu, select, ladder, fight, results), HUD, the rival's live read panel
match.py       a best-of-3 match: hit detection, blocking rules, throws, shockwaves, rounds, K.O.
fighter.py     a fighter as a frame-data state machine; Intent = what a controller "presses"
controllers.py keyboard controllers for player 1 / player 2
ai.py          Telemetry, StyleModel, Strategist (bandit), AIController
coins.py       Beat Coins and golden notes
puzzle.py      the Beat Lock rhythm puzzle
beat.py        BeatClock: song time and PERFECT / GOOD / MISS judging
layers.py      the 3 music stems that return with your on-beat streak
effects.py     particles, floating text, screen shake
settings.py    every number: frame data, fighters, AI levels, strategies
tools/sim.py                  headless match runner + scripted style players
tools/train_style_model.py    data generation, training, cross-validation, report
tools/make_report_charts.py   charts for the report
tools/make_assets.py          generates sounds, music stems and (via tools/sprites.py) every sprite
models/  data/  reports/      the trained model, its dataset and its evaluation
```

## Course topics used

| Topic | Where |
| --- | --- |
| Actor & images | 3 fighters × 17 poses × 2 directions + the shadow champion versions |
| `update()` / `draw()` | fixed 60 Hz simulation inside `update(dt)`; a state machine picks the screen |
| Keyboard & mouse | `on_key_down` / `on_key_up` for two players, mouse hover and click on menus and cards |
| Gravity & jump | jump arcs, launches, knockdowns |
| Rect collisions | hitboxes vs hurtboxes (`colliderect`), visible with `F2` |
| OOP | `Fighter` state machine; every controller shares one `read()` interface |
| Lives & score | HP, rounds, timer, combo scaling, results stats |

## Progress and what's left

**Done so far**

- [x] **Week 1 · Setup**: window, fighter, gravity and jump, beat clock
- [x] **Week 2 · Shooting**: mouse aim, timing judgement (first prototype)
- [x] **Week 3 · Enemies**: 4 Glitch types, combo, music layers
- [x] **Week 4 · OFFBEAT: RIVAL**: 1v1 frame-data fighting, the learning AI rival, trained style classifier
- [x] **Week 4 · Look and sound**: hand-drawn pixel-art fighters and stage, real music track, fullscreen window
- [x] *(early)* **Week 5**: Beat Coins, golden notes, Backstage shop, the Beat Lock puzzle
- [x] Launchers for macOS and Windows, demo videos, presentation script

**What's left**

| Week | Task | Why |
|---|---|---|
| 5 | Per-player profiles: the rival remembers *each* player, not one shared memory | the "she remembers you" idea, done properly |
| 5 | In-game tutorial (first fight teaches block, low, throw, on-beat attacks) | new players don't read the controls page |
| 5 | Unique specials and moves for each of the three fighters | today they share one move set |
| 5 | Pause menu with volume and key settings | comfort |
| 6 | Playtests with classmates, balance damage and AI levels from `logs/` match data | real feedback, not guesses |
| 6 | Retrain the style classifier on real player data (now trained on simulated bots) | accuracy on humans |
| 6 | Unit tests for `match.py` and `beat.py`, final report, final demo | course deliverables |

Videos: [`docs/demo-30s.mp4`](docs/demo-30s.mp4) (menus, shop, puzzle) and [`docs/fight-60s.mp4`](docs/fight-60s.mp4) (a full match).

## Art and music credits

- **Fighter sprites and the rooftop stage** come from [Street_Fighter](https://github.com/AadityaPanda/Street_Fighter)
  by Aaditya Panda (MIT); the character sprite sheets are by **LuizMelo** (Fantasy Warrior / Evil Wizard).
  `tools/import_art.py` cuts them into frames; the ROGUE and the shadow champion are recolours.
  The stage image's original artist is not stated in that repo.
- **Music: "Hard Battle 2" by MintoDog** ([OpenGameArt](https://opengameart.org/content/hard-battle-2), CC0).
  `tools/import_music.py` splits it into three frequency layers and finds the beat grid (140 BPM).
- Sound effects are generated by `tools/make_assets.py`.

## References

- [CounterShift](https://github.com/simra-imran-1/CounterShift) (MIT): an adaptive boss that classifies the player's
  style in real time. OFFBEAT: RIVAL takes the idea of a visible telemetry → style → counter-strategy loop (no code copied).
- [PixelBrawl](https://github.com/carsslann/PixelBrawl): a Pygame fighting game; its design (frame data, high/low
  blocking, throws, chains) informed ours. No code copied (it has no license).
- [PHASE](https://github.com/koh-gt/phase-rhythm-shooter) (MIT): one music clock for the whole game, judging inputs
  at the moment they arrive.
- [Metronomicon](https://github.com/MarcoZorn/Metronomicon): music layers that return with the combo.
- More in [`docs/research.md`](docs/research.md).

## Author

Amina Elhasnaouy · [@AMINA-ELHASNAOUY](https://github.com/AMINA-ELHASNAOUY)
