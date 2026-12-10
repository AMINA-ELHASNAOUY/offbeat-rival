"""Train the rival's style classifier.

1. Generate data: scripted players of each style fight the rival in headless matches;
   every second we record the 8 telemetry features of the scripted player's last 6 s.
2. Train: z-score the features, one centroid per style (nearest-centroid classifier).
3. Evaluate with 5-fold cross-validation, write a confusion matrix report.
4. Save the model to models/style_model.json (the game loads it at start-up).

    python tools/train_style_model.py
"""
import csv
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim  # noqa: E402  (sets up a headless pygame)

import settings  # noqa: E402
from ai import FEATURES, AIController, Telemetry  # noqa: E402

ROOT = sim.ROOT
STYLES = settings.STYLES
MATCHES_PER_STYLE = 30
SECONDS = 60


class _NullModel:
    def predict(self, x):
        return {s: 1 / len(STYLES) for s in STYLES}


def generate():
    rows = []
    rng = random.Random(42)
    fighters = settings.FIGHTER_ORDER
    for style in STYLES:
        for m in range(MATCHES_PER_STYLE):
            bot = sim.StyleBot(style, random.Random(rng.random()))
            rival = AIController(level=rng.choice([1, 2, 3]), learn=False, memory=False, model=_NullModel(),
                                 fixed_strategy=rng.choice(settings.STRATEGIES))
            tele = Telemetry(0)
            names = (rng.choice(fighters), rng.choice(fighters))

            class Hook:
                def on_event(self, kind, fighter, detail, match):
                    tele.on_event(kind, fighter, detail, match.ticks)

            hook = Hook()

            def on_tick(match):
                a, b = match.fighters
                if match.phase == "fight":
                    tele.sample(a, b, match.ticks)
                if match.ticks % 60 == 0 and tele.ready and match.phase == "fight":
                    rows.append([style] + [round(v, 4) for v in tele.features()])

            class Wrapped:
                human = True

                def read(self, me, opp, match):
                    return bot.read(me, opp, match)

                def on_event(self, *a):
                    hook.on_event(*a)

            sim.run_match(Wrapped(), rival, names, seconds=SECONDS, on_tick=on_tick, seed=rng.randint(0, 10 ** 6))
        print(f"  {style:9s} {sum(1 for r in rows if r[0] == style)} samples")
    return rows


def train(rows):
    xs = [r[1:] for r in rows]
    mean = [sum(c) / len(c) for c in zip(*xs)]
    std = [max(1e-6, math.sqrt(sum((v - m) ** 2 for v in c) / len(c))) for c, m in zip(zip(*xs), mean)]
    z = lambda x: [(v - m) / s for v, m, s in zip(x, mean, std)]  # noqa: E731
    cents = {}
    for style in STYLES:
        pts = [z(r[1:]) for r in rows if r[0] == style]
        cents[style] = [sum(c) / len(c) for c in zip(*pts)]
    return mean, std, cents


def predict(model, x):
    mean, std, cents = model
    zx = [(v - m) / s for v, m, s in zip(x, mean, std)]
    return min(cents, key=lambda s: math.dist(zx, cents[s]))


def cross_validate(rows, k=5):
    rng = random.Random(7)
    rows = rows[:]
    rng.shuffle(rows)
    confusion = {a: {b: 0 for b in STYLES} for a in STYLES}
    correct = 0
    for fold in range(k):
        test = rows[fold::k]
        train_rows = [r for i, r in enumerate(rows) if i % k != fold]
        model = train(train_rows)
        for r in test:
            p = predict(model, r[1:])
            confusion[r[0]][p] += 1
            correct += p == r[0]
    return correct / len(rows), confusion


def main():
    print("generating data (headless matches)...")
    rows = generate()
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "style_dataset.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["style", *FEATURES])
        w.writerows(rows)
    acc, conf = cross_validate(rows)
    mean, std, cents = train(rows)
    model = dict(features=FEATURES, mean=mean, std=std, centroids=cents, temperature=0.9,
                 cv_accuracy=round(acc, 3), samples=len(rows))
    os.makedirs(os.path.join(ROOT, "models"), exist_ok=True)
    with open(os.path.join(ROOT, settings.MODEL_FILE), "w") as f:
        json.dump(model, f, indent=1)
    lines = ["# Style classifier report", "",
             f"Nearest-centroid classifier on {len(FEATURES)} telemetry features, "
             f"{len(rows)} samples ({MATCHES_PER_STYLE} headless matches x {SECONDS} s per style).", "",
             f"**5-fold cross-validation accuracy: {acc * 100:.1f}%** (chance = {100 / len(STYLES):.1f}%)", "",
             "Confusion matrix (rows = true style, columns = predicted):", "",
             "| true \\ predicted | " + " | ".join(STYLES) + " |",
             "|---" * (len(STYLES) + 1) + "|"]
    for a in STYLES:
        lines.append(f"| **{a}** | " + " | ".join(str(conf[a][b]) for b in STYLES) + " |")
    lines += ["", "Centroids (z-scored features):", "", "| style | " + " | ".join(FEATURES) + " |",
              "|---" * (len(FEATURES) + 1) + "|"]
    for s in STYLES:
        lines.append(f"| {s} | " + " | ".join(f"{v:+.2f}" for v in cents[s]) + " |")
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    with open(os.path.join(ROOT, "reports", "style_model.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"cross-validation accuracy: {acc * 100:.1f}%  ->  {settings.MODEL_FILE}")


if __name__ == "__main__":
    main()
