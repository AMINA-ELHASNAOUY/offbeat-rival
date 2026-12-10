# OFFBEAT

> Neon City lost the beat. Three fighters are taking it back.

A 2D rhythm brawler made with **Pygame Zero** for *Practices in Software Development* (Sichuan University).
Every jump and every shot is judged against the music as **PERFECT**, **GOOD** or **MISS**.

![status](https://img.shields.io/badge/build-week%201%20of%206-ff4fd8)

## Run it

```bash
pip install pgzero numpy
python tools/make_assets.py     # only if images/, sounds/ or music/ are missing (needs ffmpeg)
pgzrun main.py                  # or: python main.py
```

## Controls

| Key | Action |
| --- | --- |
| `A` `D` / `←` `→` | Move |
| `SPACE` / `W` / `↑` | Jump (press twice for a double jump), judged on the beat |
| `[` `]` | Shift the audio offset by 10 ms if the beat feels late or early |
| `ESC` | Back to menu |

**Tip:** with Bluetooth headphones the sound arrives late. Play one song, then use the offset that the results screen suggests.

## How the beat works

`BeatClock` (in `beat.py`) is the only place that knows what time it is in the song.
It times the song with `time.perf_counter()` for smooth frames, and corrects itself from the
mixer position if the two drift apart by more than 40 ms. Each key press is timestamped *before*
any other code runs, then judged:

```python
nearest = round(t / spb) * spb      # closest beat
error   = t - nearest               # signed: negative = early
PERFECT if |error| <= 0.10 s, GOOD if <= 0.20 s, else MISS
```

The signed error feeds the average-error readout, which is how the game helps you calibrate.

## Project structure

```
main.py            game states (MENU / PLAY / RESULTS), input, drawing
beat.py            BeatClock: song time, beat number, judging
fighter.py         Fighter: movement, gravity, double jump
settings.py        every tunable number and colour
tools/make_assets.py   generates the placeholder sprite, sound effects and the 120 BPM test song
images/ sounds/ music/ generated assets
```

## Plan

- [x] **Week 1 · Setup**: window, fighter, gravity and jump, beat clock plays the song
- [ ] **Week 2 · Shooting**: mouse aim, bullets, PERFECT / GOOD / MISS, triple shot
- [ ] **Week 3 · Glitches**: 4 enemy types, collisions, hearts
- [ ] **Week 4 · The song**: section spawns, combo, power moves, FLEX MODE, HUD
- [ ] **Week 5 · Boss & menus**: Bass Boss, fighter select, hover buttons, results
- [ ] **Week 6 · Polish**: art, sounds, timing tests, bug fixes, final demo

## References

- [PHASE](https://github.com/koh-gt/phase-rhythm-shooter) by koh-gt (MIT): a rhythm twin-stick shooter.
  OFFBEAT borrows two *ideas* from it (no code): run the whole game from one music clock, and judge each
  input at the moment it arrived, with a calibration offset.

## Author

Amina Elhasnaouy · [@AMINA-ELHASNAOUY](https://github.com/AMINA-ELHASNAOUY)
