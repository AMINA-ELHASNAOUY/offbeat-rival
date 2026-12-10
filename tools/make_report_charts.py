"""Charts for the project report, from the training data and your match logs.

    python tools/make_report_charts.py      (needs matplotlib: pip install matplotlib)

Writes reports/style_centroids.png, reports/confusion.png and, if you have played,
reports/last_match.png: how the rival's read of you and her strategy changed over a match.
"""
import csv
import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "reports")
PINK, CYAN, GOLD, NAVY = "#ff4fd8", "#50e6ff", "#ffd250", "#0c061e"


def style_chart():
    model = json.load(open(os.path.join(ROOT, "models", "style_model.json")))
    feats, cents = model["features"], model["centroids"]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    width = 0.13
    colours = plt.cm.cool([i / (len(cents) - 1) for i in range(len(cents))])
    for i, (style, c) in enumerate(cents.items()):
        ax.bar([x + i * width for x in range(len(feats))], c, width, label=style, color=colours[i])
    ax.set_xticks([x + width * 2.5 for x in range(len(feats))])
    ax.set_xticklabels([f.replace("_", "\n") for f in feats])
    ax.axhline(0, color="grey", lw=0.8)
    ax.set_ylabel("z-score (0 = average player)")
    ax.set_title(f"What each play style looks like to the rival  (cross-validated accuracy {model['cv_accuracy'] * 100:.1f}%)")
    ax.legend(ncol=6, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "style_centroids.png"), dpi=140)


def confusion_chart():
    rows = [line for line in open(os.path.join(OUT, "style_model.md")) if line.startswith("| **")]
    labels = [r.split("**")[1] for r in rows]
    mat = [[int(v) for v in r.split("|")[2:-1]] for r in rows]
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    norm = [[v / max(1, sum(row)) for v in row] for row in mat]
    ax.imshow(norm, cmap="magma")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=35, ha="right")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels)
    for i, row in enumerate(norm):
        for j, v in enumerate(row):
            ax.text(j, i, f"{v * 100:.0f}%", ha="center", va="center", color="white" if v < 0.6 else "black", fontsize=8)
    ax.set_xlabel("predicted style")
    ax.set_ylabel("true style")
    ax.set_title("Style classifier: 5-fold cross-validation")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "confusion.png"), dpi=140)


def match_chart():
    logs = sorted(glob.glob(os.path.join(ROOT, "logs", "match_*.csv")))
    if not logs:
        return
    rows = list(csv.DictReader(open(logs[-1])))
    t = [float(r["t"]) for r in rows]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 5.5), sharex=True)
    styles = sorted(set(r["style"] for r in rows))
    a1.scatter(t, [styles.index(r["style"]) for r in rows], c=[float(r["conf"]) for r in rows], cmap="cool", s=60)
    a1.set_yticks(range(len(styles)))
    a1.set_yticklabels(styles)
    a1.set_title("The rival's read on you during the match (colour = confidence)")
    strategies = sorted(set(r["strategy"] for r in rows))
    a2.step(t, [strategies.index(r["strategy"]) for r in rows], where="post", color=PINK, lw=2)
    a2.set_yticks(range(len(strategies)))
    a2.set_yticklabels(strategies)
    a2.set_xlabel("seconds of fighting")
    a2.set_title("The strategy she chose in response")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "last_match.png"), dpi=140)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    style_chart()
    confusion_chart()
    match_chart()
    print("charts written to reports/")
