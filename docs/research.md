# Research: related open-source games

Projects studied while designing OFFBEAT, what each one does, and what OFFBEAT takes from it.
Only ideas were borrowed; no code was copied.

| Project | What it is | Idea used in OFFBEAT |
| --- | --- | --- |
| [PHASE](https://github.com/koh-gt/phase-rhythm-shooter) (MIT) | Rhythm twin-stick shooter; dashes judged to ±40 ms; single-file web and C builds | One music clock drives the whole game; each input is judged at the moment it arrived, with a calibration offset; kills play notes in key |
| [Metronomicon](https://github.com/MarcoZorn/Metronomicon) | Browser rhythm dungeon crawler; combo adds drum, bass and melody layers | Music layers that return as the combo grows ("bring the beat back") |
| [Malmö Underground](https://github.com/MilleGG/malmo-underground) | Anime rave rhythm brawler: punch enemies to the beat, fighter select with perks, all art and music generated in code | Direction for Weeks 4–5: melee power moves on the beat and a fighter select with distinct perks |
| [opencrypt](https://github.com/Zakru/opencrypt) | Open-source *Crypt of the NecroDancer* clone | Enemies that only act on the beat, so the player can read them |
| [Beat-The-Beat](https://github.com/follosoraptor/Beat-The-Beat) | Python boxing rhythm game (university senior project) | Comparison for timing windows and beat keeping in Python |
| [MuscleMochi](https://github.com/oadtz/MuscleMochi) | Webcam fitness game: rhythm boxing and strength circuits with pose tracking | Possible future work: a webcam mode where the player punches on the beat |
| [Yuyin 余音](https://github.com/momoko0719/Yuyin--MiniGame) (MIT) | Wuxia rhythm-combat prototype in Godot with design and audio-sync notes | Reference for documenting design decisions and audio sync |

## Design direction

OFFBEAT stays a **rhythm brawler with strong fighters**, as in the proposal. Weeks 1–3 built the rhythm core
(beat clock, judging, enemies that move on the beat, layered music). Weeks 4–5 move toward a beat-'em-up feel
inspired by Malmö Underground: each fighter's signature power move (uppercut, ground slam, dash-punch) is
triggered on the beat, and a fighter select screen gives each one different stats.
