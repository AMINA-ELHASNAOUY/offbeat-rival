# Research: related open-source games

Projects studied while designing OFFBEAT, what each one does, and what OFFBEAT takes from it.
Only ideas were borrowed; no code was copied.

| Project | What it is | Idea used in OFFBEAT |
| --- | --- | --- |
| [CounterShift](https://github.com/simra-imran-1/CounterShift) (MIT) | University AI-course project: a boss that classifies the player's style in real time and picks a counter-strategy | The rival's telemetry → style classifier → counter-strategy loop, shown live on screen |
| [PixelBrawl](https://github.com/carsslann/PixelBrawl) (no license) | Pygame 1v1 fighting game: frame data, high/low blocking, throws, chain combos, arcade and versus modes | Design reference for the fighting rules (ideas only, no code) |
| [PHASE](https://github.com/koh-gt/phase-rhythm-shooter) (MIT) | Rhythm twin-stick shooter; dashes judged to ±40 ms; single-file web and C builds | One music clock drives the whole game; each input is judged at the moment it arrived, with a calibration offset; kills play notes in key |
| [Metronomicon](https://github.com/MarcoZorn/Metronomicon) | Browser rhythm dungeon crawler; combo adds drum, bass and melody layers | Music layers that return as the combo grows ("bring the beat back") |
| [Malmö Underground](https://github.com/MilleGG/malmo-underground) | Anime rave rhythm brawler: punch enemies to the beat, fighter select with perks, all art and music generated in code | Direction for Weeks 4–5: melee power moves on the beat and a fighter select with distinct perks |
| [opencrypt](https://github.com/Zakru/opencrypt) | Open-source *Crypt of the NecroDancer* clone | Enemies that only act on the beat, so the player can read them |
| [Beat-The-Beat](https://github.com/follosoraptor/Beat-The-Beat) | Python boxing rhythm game (university senior project) | Comparison for timing windows and beat keeping in Python |
| [MuscleMochi](https://github.com/oadtz/MuscleMochi) | Webcam fitness game: rhythm boxing and strength circuits with pose tracking | Possible future work: a webcam mode where the player punches on the beat |
| [Yuyin 余音](https://github.com/momoko0719/Yuyin--MiniGame) (MIT) | Wuxia rhythm-combat prototype in Godot with design and audio-sync notes | Reference for documenting design decisions and audio sync |

## Design direction

Weeks 1–3 built a rhythm action game (beat clock, judging, enemies on the beat, layered music).
In Week 4 the project became **OFFBEAT: RIVAL**: a 1v1 fighting game with real frame-data rules, where the
opponent is an AI that classifies the player's style with a trained model and learns which counter-strategy
works, while the beat still rewards good timing. The rhythm core from Weeks 1–3 is reused.
