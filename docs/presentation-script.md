# OFFBEAT: RIVAL — 3-minute presentation script

About 430 spoken words. **Bold** = what to show on screen.

---

### 0:00 – 0:20 · Introduction
**Show: the 40-second fight video, playing.**

> Hello everyone. My project is **OFFBEAT: RIVAL**, a one-versus-one rhythm fighting game built with Pygame Zero.
> It has two ideas at its core: every attack is judged against the music, and your opponent is an AI that learns how you fight.

### 0:20 – 0:55 · How it plays
**Keep the video playing; point at "PERFECT BEAT" and the music layers in the bottom-left.**

> The song runs at 140 beats per minute. When you start an attack on the beat, you get a "PERFECT BEAT":
> the hit does thirty percent more damage and recovers faster.
> The music also reacts to you: it starts muffled, and as you chain attacks on the beat, the bass and then the melody come back.
> The fighting itself follows real fighting-game rules: every move has startup, active and recovery frames,
> low attacks must be blocked crouching, jump attacks standing, and throws beat blocking.

### 0:55 – 1:40 · The AI rival (the main idea)
**Show: the "RIVAL'S READ ON YOU" panel in the video, then `reports/last_match.png`.**

> This panel is the rival thinking. Every second she looks at the last six seconds of my play:
> how often I attack, my distance, how often I jump, block or use low attacks.
> A classifier turns that into a style, for example "rushdown" or "turtle". I trained it on about 7,500 samples
> from simulated matches, and it reaches **86.7% accuracy** in cross-validation.
> Then a learning algorithm, a multi-armed bandit, picks a counter-strategy, scores it by damage dealt minus damage taken,
> and keeps what works. In this chart, the player changed style twice, and the rival's read and her strategy changed with it.
> She also saves what she learned, so she remembers you next match.

### 1:40 – 2:15 · Coins, Backstage and the Beat Lock
**Show: `docs/demo-30s.mp4` (Backstage part), or open Backstage live.**

> Good plays drop coins. Between fights you go Backstage, where you can buy bonuses —
> one of them, the Signal Jammer, scrambles the AI's read on you.
> There is also a rhythm puzzle, the Beat Lock: the speaker plays a pattern and you must repeat it exactly on the beat to open a chest.

### 2:15 – 2:45 · How it was built
**Show: GitHub commit history (or `git log --oneline` in the terminal).**

> The history shows how the project grew: from a beat clock and a jumping character in week one,
> to a rhythm shooter, a beat-'em-up, and finally this fighting game with a learning rival.
> The code is organised in modules — a frame-data fighter state machine, the match rules, the AI, and the beat clock —
> and every number for balancing is in one settings file.
> The sprites and music are made by human artists and credited in the README.

### 2:45 – 3:00 · Next steps and close
**Show: the game running live (`python main.py`).**

> Next, I want per-player profiles, more special moves, and playtests with classmates to balance the AI using the match logs.
> Thank you — I'm happy to answer questions, or you can try fighting her yourself.

---

**Live demo tips:** ARCADE → pick a fighter → Backstage (`P` listen, `J` repeat, `ENTER` fight).
In a fight: `A/D` move (hold away to block), `W` jump, `S` crouch, `J` punch, `K` kick, `L` throw, `I` special,
`TAB` shows/hides her read, `F2` shows hitboxes, `ESC` pause.
