# Style classifier report

Nearest-centroid classifier on 8 telemetry features, 8541 samples (30 headless matches x 60 s per style).

**5-fold cross-validation accuracy: 86.7%** (chance = 16.7%)

Confusion matrix (rows = true style, columns = predicted):

| true \ predicted | RUSHDOWN | TURTLE | JUMPER | LOW SPAM | KEEPAWAY | BALANCED |
|---|---|---|---|---|---|---|
| **RUSHDOWN** | 840 | 0 | 0 | 0 | 0 | 110 |
| **TURTLE** | 0 | 1641 | 0 | 2 | 0 | 6 |
| **JUMPER** | 0 | 3 | 1168 | 0 | 60 | 63 |
| **LOW SPAM** | 0 | 11 | 0 | 1587 | 0 | 35 |
| **KEEPAWAY** | 0 | 25 | 250 | 0 | 1295 | 45 |
| **BALANCED** | 101 | 118 | 119 | 42 | 144 | 876 |

Centroids (z-scored features):

| style | attack_rate | distance | jump_rate | block_ratio | low_ratio | throw_rate | approach | idle_ratio |
|---|---|---|---|---|---|---|---|---|
| RUSHDOWN | +1.88 | -1.31 | -0.63 | -0.81 | -0.31 | +2.12 | +1.69 | -0.81 |
| TURTLE | -0.71 | +0.25 | -0.63 | +0.59 | -0.01 | -0.33 | -0.60 | +0.42 |
| JUMPER | +0.27 | -0.52 | +1.61 | -0.35 | -0.31 | -0.33 | +0.02 | -0.66 |
| LOW SPAM | -0.52 | +0.15 | -0.63 | -0.48 | +0.60 | -0.33 | -0.38 | +1.65 |
| KEEPAWAY | -0.39 | +0.73 | +0.39 | +0.49 | -0.31 | -0.33 | -0.61 | -0.88 |
| BALANCED | +0.36 | +0.05 | -0.02 | +0.17 | +0.16 | +0.02 | +0.69 | -0.24 |
