# Siaga-2 floor experiment (learned layer, lag 1)

Generated 2026-12-03T16:19:54+00:00. Rule tested: a river post at Siaga 2 raises the city to at least Tinggi (Siaga).

## Archive: 3090 test snapshots on 1062 days (2019-2021, 2025)

Raised snapshots: 44; a flood that day on 0.545, a large flood on 0.227.

| label | Siaga+ served: share / recall / precision | with floor | diff recall | diff precision | flood days with Siaga: served -> floor |
|---|---|---|---|---|---|
| flood | 0.065 / 0.228 / 0.772 | 0.08 / 0.264 / 0.732 | [0.022, 0.05] | [-0.079, -0.007] | recall 0.351 -> 0.424, precision 0.729 -> 0.692 |
| large | 0.065 / 0.349 / 0.406 | 0.08 / 0.391 / 0.374 | [0.02, 0.073] | [-0.063, -0.002] | recall 0.579 -> 0.671, precision 0.331 -> 0.302 |

## Live 2026-11-05..2026-12-03 (2740 snapshots, every post)

Share of snapshots at Tinggi or higher: 0.007 -> 0.024.

| day | replayed | with floor | snapshots raised | posts | flood reported |
|---|---|---|---|---|---|

Flood days reported: 2026-12-01 (Sangat tinggi -> Sangat tinggi), 2026-12-02 (Sangat tinggi -> Sangat tinggi)
