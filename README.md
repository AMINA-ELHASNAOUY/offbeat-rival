# OFFBEAT

> Neon City lost the beat. Shoot on it to bring the music back.

A 2D rhythm brawler made with **Pygame Zero** for *Practices in Software Development* (Sichuan University).
Every shot is judged against the music as **PERFECT**, **GOOD** or **MISS**, and the Glitches only move on the beat.

![status](https://img.shields.io/badge/build-week%203%20of%206-ff4fd8)

## The idea: bring the beat back

The song is split into three layers that fade in and out with how well you play:

| Combo | What you hear | What you see |
| --- | --- | --- |
| 0 | **Drums** only | pink windows in the skyline |
| 10 | + **Bass** comes back, score ×2 | cyan windows light up |
| 25 | + **Lead** melody comes back, score ×4 | gold windows light up |
| 50 | **FLEX MODE**: piercing shots for 8 beats | the screen flashes gold |

Miss a shot and your combo resets, so the music falls apart again. Each Glitch you destroy in a chain
plays the next note of a melody, timed to the beat, so a good run sounds like a song you're playing yourself.

## Run it

```bash
pip install pgzero numpy
pgzrun main.py                  # or: python main.py
```

Assets are generated, not downloaded. To rebuild them: `python tools/make_assets.py` (needs `ffmpeg`).

## Controls

| Input | Action |
| --- | --- |
| Mouse | Aim |
| Left click | Shoot, judged on the beat (PERFECT = 3-bullet fan, MISS = combo reset) |
| `A` `D` / `←` `→` | Move |
| `SPACE` / `W` / `↑` | Jump (twice for a double jump) |
| `S` / `↓` | Drop through a platform |
| `[` `]` | Shift the audio offset by 10 ms |
| `ESC` | Back to menu |

### Demo keys (for presentations)

With `DEMO_KEYS = True` in `settings.py`: `1`–`4` spawn a Blip / Bouncer / Shooter / Splitter,
`5` adds +10 combo (hear the next music layer come back), `6` starts FLEX MODE, `0` ends the song.
A label on screen shows when they're on. Set it to `False` for normal play.

**Tip:** the crosshair closes and turns gold on every beat, so you can keep your eyes on the enemies.
With Bluetooth headphones, play once and use the offset the results screen suggests.

## The Glitches

| Glitch | Move on the beat | HP |
| --- | --- | --- |
| **Blip** | Steps one tile toward you every beat | 2 |
| **Bouncer** | Flashes, then jumps at you every 2 beats. Hit it mid-air | 3 |
| **Shooter** | Flashes on beat 3, fires at you on beat 4 | 3 |
| **Splitter** | Steps every 2 beats; splits into 2 Blips when destroyed | 3 |

The song decides when they spawn: Blips in Verse 1, Bouncers in the Chorus, Shooters in Verse 2,
Splitters in the Bridge, double spawns in the Build-up, and everything at the Drop.
You have 3 hearts; survive the whole 2-minute song to win.

## Project structure

```
main.py        game states (MENU / PLAY / RESULTS), input, collisions, drawing
beat.py        BeatClock: song time, beat numbers, judging
layers.py      Layers: the 3 music stems, faded in and out by combo
powerbar.py    PowerBar: combo, multiplier, score, FLEX MODE, rank
glitches.py    Glitch base class + Blip, Bouncer, Shooter, Splitter (each overrides act())
spawner.py     Spawner: the setlist decides what spawns and when
fighter.py     Fighter: movement, gravity, double jump, one-way platforms, hearts
bullets.py     PlayerBullet / EnemyBullet
effects.py     particles, floating text, screen shake
settings.py    every tunable number and colour
tools/make_assets.py   generates sprites, sound effects and the song stems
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
| Actor & images | fighter, 4 Glitches with white flash frames, platforms |
| `update()` / `draw()` | beat checks every frame; state machine picks what to draw |
| Keyboard & mouse | `on_key_down`, `on_mouse_move`, `on_mouse_down` |
| Gravity & jump (HW3) | double jump, one-way platforms, Bouncer arcs |
| Rect collisions | `collidepoint` for bullets, `colliderect` for contact damage |
| Multiple shots (HW1) | PERFECT fires a 3-bullet fan |
| Lives & score | 3 hearts, combo multiplier, rank, saved high score |
| Music & sounds | 3 synced music stems, kill-melody notes, sound effects |

## Plan

- [x] **Week 1 · Setup**: window, fighter, gravity and jump, beat clock plays the song
- [x] **Week 2 · Shooting**: mouse aim, bullets, PERFECT / GOOD / MISS, triple shot
- [x] **Week 3 · Glitches**: 4 enemy types, collisions, hearts
- [x] *(early)* combo, FLEX MODE, song-section spawns, music layers
- [ ] **Week 4 · Power moves**: Nova's uppercut, Krush's ground slam, Blitz's dash-punch, triggered on the beat
- [ ] **Week 5 · Boss & menus**: Bass Boss at the drop, fighter select with different stats, hover buttons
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
