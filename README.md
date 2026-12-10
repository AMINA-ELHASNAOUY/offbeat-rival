# OFFBEAT

> Neon City lost the beat. Pick a fighter and punch on it to bring the music back.

A 2D **rhythm beat-'em-up** made with **Pygame Zero** for *Practices in Software Development* (Sichuan University).
Every punch and kick is judged against the music as **PERFECT**, **GOOD** or **MISS**, and the Glitches only move on the beat.

![status](https://img.shields.io/badge/build-week%204%20of%206-ff4fd8)

## Run it

```bash
pip install pgzero numpy
pgzrun main.py                  # or: python main.py
```

Assets are generated, not downloaded. To rebuild them: `python tools/make_assets.py` (needs `ffmpeg`).

## Controls

| Input | Action |
| --- | --- |
| `J` / left click | **Punch** |
| `K` / right click | **Kick** (longer reach, more knockback) |
| `L` | **Special move** (when the bar is full) |
| `A` `D` / `←` `→` | Move |
| `SPACE` / `W` / `↑` | Jump |
| `S` / `↓` | Drop through a platform |
| `[` `]` | Shift the audio offset by 10 ms |
| `ESC` | Back to menu |

## How to fight

| On the beat... | You get |
| --- | --- |
| **PERFECT** hit | **CRIT**: double damage, hit-freeze, enemies fly; fills your special bar |
| Hit an enemy **on the beat it swings** (it flashes and shows `!` first) | **COUNTER**: triple damage and the enemy is stunned for 2 beats |
| Punch, punch, kick on **three beats in a row** | **FINISHER**: +4 damage and a huge launch |
| Punch a Shooter's bullet on the beat | **RETURN!**: it flies back and hurts Glitches |
| A **MISS** | your combo resets, and the music falls apart |

### Bring the beat back

The song is split into three layers that fade in and out with your combo:
**drums** only at the start, the **bass** returns at combo 10 (score ×2), the **lead** melody at 25 (×4),
and **FLEX MODE** at 50 (every hit is a crit for 8 beats, and you heal 1 heart).
The skyline's windows light up with each layer, and each kill in a chain plays the next note of a melody.

## The fighters

| Fighter | Style | Special move (`L`) |
| --- | --- | --- |
| **NOVA** | Fast, double jump, 3 hearts | **Rising Uppercut**: launches everyone near her |
| **KRUSH** | Slow, double damage, 4 hearts | **Earthquake Slam**: shockwaves run both ways along the floor |
| **BLITZ** | Fastest, quickest attacks, 3 hearts | **Lightning Dash**: dashes through a whole line of enemies |

A special used on the beat (PERFECT) does 1.5× damage.

## The Glitches

| Glitch | What it does on the beat | HP |
| --- | --- | --- |
| **Blip** | Steps toward you; next to you, winds up and punches | 3 |
| **Bouncer** | Flashes, then jumps at you every 2 beats; its landing hurts | 4 |
| **Shooter** | Charges on beat 3, fires on beat 4; keeps its distance | 4 |
| **Splitter** | Slow, long-reach swing; splits into 2 Blips | 6 |
| **Bass Boss** | Arrives at the drop. 8-beat pattern: windup → floor **SLAM** (jump the shockwaves) → stomp → windup → **CHARGE** | 60 |

The song decides what spawns: Blips in Verse 1, Bouncers in the Chorus, Shooters in Verse 2,
Splitters in the Bridge, double spawns in the Build-up, and the Bass Boss at the Drop.
Survive the song to win; beat the boss to restore the beat.

### Demo keys (for presentations)

With `DEMO_KEYS = True` in `settings.py`: `1`–`4` spawn a Blip / Bouncer / Shooter / Splitter,
`5` adds +10 combo, `6` starts FLEX MODE, `7` fills the special bar, `8` brings in the Bass Boss, `0` ends the song.
A label on screen shows when they're on. Set it to `False` for normal play.

## Project structure

```
main.py        game states (MENU / SELECT / PLAY / RESULTS), combat rules, input, drawing
beat.py        BeatClock: song time, beat numbers, judging
layers.py      Layers: the 3 music stems, faded in and out by combo
powerbar.py    PowerBar: combo, multiplier, score, FLEX MODE, rank
glitches.py    Glitch base class + Blip, Bouncer, Shooter, Splitter (each overrides act())
boss.py        BassBoss: a Glitch subclass with an 8-beat attack pattern
spawner.py     Spawner: the setlist decides what spawns and when
fighter.py     Fighter: 3 fighters' stats, poses, attack hitboxes, specials, platforms, hearts
bullets.py     EnemyBullet (can be punched back) and Shockwave
effects.py     particles, floating text, screen shake
settings.py    every tunable number and colour
tools/make_assets.py   generates sound effects and the song stems
tools/sprites.py       draws the fighters (every pose, both directions), Glitches and the boss
```

## How the beat works

`BeatClock` is the only place that knows what time it is in the song. Each input is timestamped
*before* any other code runs, then judged against the nearest beat:

```python
nearest = round(t / spb) * spb      # closest beat
error   = t - nearest               # signed: negative = early
PERFECT if |error| <= 0.10 s, GOOD if <= 0.20 s, else MISS
```

`new_beats()` returns every beat that started since the last frame, so a slow frame never makes a Glitch skip a move.

## Course topics used

| Topic | Where |
| --- | --- |
| Actor & images | 3 fighters × 9 poses × 2 directions, Glitches with flash frames, the boss |
| `update()` / `draw()` | beat checks every frame; state machine picks what to draw |
| Keyboard & mouse | `on_key_down` for fighting, `on_mouse_move` hover cards, `on_mouse_down` punch/kick |
| Gravity & jump (HW3) | jumps, one-way platforms, knockback arcs, Bouncer leaps |
| Rect collisions | attack hitboxes (`colliderect`), bullets (`collidepoint`), shockwaves |
| OOP & inheritance | `Glitch` → Blip / Bouncer / Shooter / Splitter / `BassBoss` |
| Lives & score | hearts per fighter, combo multiplier, rank, saved high score |
| Music & sounds | 3 synced music stems, kill-melody notes, sound effects |

## Plan

- [x] **Week 1 · Setup**: window, fighter, gravity and jump, beat clock plays the song
- [x] **Week 2 · Shooting**: mouse aim, bullets, PERFECT / GOOD / MISS, triple shot
- [x] **Week 3 · Glitches**: 4 enemy types, collisions, hearts
- [x] *(early)* combo, FLEX MODE, song-section spawns, music layers
- [x] **Week 4 · Brawler + power moves**: punch / kick on the beat, crits, counters, finishers, the three specials
- [x] *(early)* **Week 5 · Boss & menus**: Bass Boss at the drop, fighter select with stats and mouse hover
- [ ] **Week 5 · More**: 2 more songs / speeds, more boss patterns, tutorial screen
- [ ] **Week 6 · Polish**: art, timing tests, bug fixes, final demo

## Documents

- [`docs/OFFBEAT-proposal.pptx`](docs/OFFBEAT-proposal.pptx): the original proposal
- [`docs/research.md`](docs/research.md): related open-source games and what OFFBEAT takes from each

## References

- [PHASE](https://github.com/koh-gt/phase-rhythm-shooter) by koh-gt (MIT): a rhythm twin-stick shooter.
  OFFBEAT borrows *ideas* from it (no code): one music clock for the whole game, judging each input at the
  moment it arrived with a calibration offset, and kills that play notes in key.
- [Metronomicon](https://github.com/MarcoZorn/Metronomicon) by MarcoZorn: combo that brings music layers back.

## Author

Amina Elhasnaouy · [@AMINA-ELHASNAOUY](https://github.com/AMINA-ELHASNAOUY)
