# Level-rule experiment (learned layer, lag 1)

Generated 2026-12-03T12:36:40+00:00. Archive test: 3090 snapshots on 1062 days (2019-2021, 2025).

## 1. Sangat tinggi only with a post at Siaga 2+

Layer-only Bahaya (no post at Siaga 2+): 41 test snapshots, flood that day 0.878, large flood 0.537.

**flood**: Bahaya snapshots served {'alarm_share': 0.032, 'recall': 0.122, 'precision': 0.83} -> capped {'alarm_share': 0.019, 'recall': 0.069, 'precision': 0.797}; difference {'recall': [-0.072, -0.035], 'precision': [-0.112, 0.043]}. Siaga served {'alarm_share': 0.065, 'recall': 0.228, 'precision': 0.772} -> capped {'alarm_share': 0.065, 'recall': 0.228, 'precision': 0.772}. Days with Bahaya: served {'flood_days': 276, 'warned_days': 74, 'day_recall': 0.221, 'day_precision': 0.824} -> capped {'flood_days': 276, 'warned_days': 47, 'day_recall': 0.134, 'day_precision': 0.787}.

**large**: Bahaya snapshots served {'alarm_share': 0.032, 'recall': 0.226, 'precision': 0.53} -> capped {'alarm_share': 0.019, 'recall': 0.132, 'precision': 0.525}; difference {'recall': [-0.133, -0.056], 'precision': [-0.098, 0.092]}. Siaga served {'alarm_share': 0.065, 'recall': 0.349, 'precision': 0.406} -> capped {'alarm_share': 0.065, 'recall': 0.349, 'precision': 0.406}. Days with Bahaya: served {'flood_days': 76, 'warned_days': 74, 'day_recall': 0.487, 'day_precision': 0.5} -> capped {'flood_days': 76, 'warned_days': 47, 'day_recall': 0.303, 'day_precision': 0.489}.

Live 2026-11-05..2026-12-03 (2660 snapshots): Bahaya snapshots 3 -> 1; days ['2026-11-12', '2026-11-24'] -> ['2026-11-12'].

## 2. Fewer Sedang

| Waspada share x | threshold (mean) | snapshots: share / recall / precision | flood days warned | large days warned | non-flood days warned | diff recall / precision | live share | live days (flood) |
|---|---|---|---|---|---|---|---|---|
| 1.0 | 0.1087 | 0.37 / 0.717 / 0.429 | 0.768 | 0.921 | 324 | [0.0, 0.0] / [0.0, 0.0] | 0.421 | 24 (2) |
| 0.85 | 0.1263 | 0.338 / 0.666 / 0.435 | 0.725 | 0.882 | 291 | [-0.068, -0.036] / [-0.003, 0.015] | 0.352 | 21 (2) |
| 0.7 | 0.1511 | 0.294 / 0.6 / 0.451 | 0.681 | 0.829 | 252 | [-0.146, -0.089] / [0.004, 0.04] | 0.242 | 16 (1) |
| 0.55 | 0.1967 | 0.228 / 0.517 / 0.501 | 0.605 | 0.803 | 189 | [-0.241, -0.164] / [0.041, 0.101] | 0.113 | 10 (1) |

## 3. Newer posts in the live history (share of readings)

| post | readings | Siaga 3+ | Siaga 2+ | Siaga 1 |
|---|---|---|---|---|
| Pompa RW 01 Semanan | 965 | 1.0 | 0.755 | 0.755 |
| P.A. Cengkareng Drain | 2723 | 0.903 | 0.055 | 0.0 |
| Rumah Jaga Kali Asin (Muara Angke) (Ultrasonic) | 276 | 0.736 | 0.736 | 0.0 |
| Pompa Pasar Ikan 1 | 2723 | 0.526 | 0.241 | 0.003 |
| P.A. Marina Ancol 1 (Laut) | 2723 | 0.492 | 0.17 | 0.0 |
| P.A. Hek Kramat Jati 1 | 2723 | 0.242 | 0.007 | 0.002 |
| Pompa Kamal Muara (Bubble) | 1471 | 0.097 | 0.091 | 0.084 |
| Jembatan Kali Krukut | 2723 | 0.086 | 0.015 | 0.003 |
| P.A. Jembatan Merah 1 | 2723 | 0.081 | 0.0 | 0.0 |
| Pompa Kali Asin (Bubble) | 1469 | 0.035 | 0.035 | 0.035 |
| Pompa Lagoa (Bubble) | 1471 | 0.014 | 0.0 | 0.0 |
| Rumah Pompa Atma Jaya | 2723 | 0.013 | 0.004 | 0.0 |
| Waduk Kampung Rambutan 1 | 2723 | 0.005 | 0.0 | 0.0 |
| Waduk Kaja Ciracas | 2723 | 0.004 | 0.002 | 0.001 |
| Posko SDA Palmerah | 2723 | 0.004 | 0.003 | 0.001 |
| P.A. Marina Ancol 1 (Kali) | 2723 | 0.004 | 0.0 | 0.0 |
| P.A. Ancol Flushing 1 | 2723 | 0.0 | 0.0 | 0.0 |
| P.A. Istiqlal 1 | 2723 | 0.0 | 0.0 | 0.0 |
| Jembatan Pasir Jambu | 2723 | 0.0 | 0.0 | 0.0 |
| Jembatan Kuning Cikambangan | 2723 | 0.0 | 0.0 | 0.0 |
| Jembatan Jalan Raya Tapos | 2723 | 0.0 | 0.0 | 0.0 |
| Jembatan MT. Haryono | 2723 | 0.0 | 0.0 | 0.0 |
| Rumah Pompa Tipala | 2723 | 0.0 | 0.0 | 0.0 |
| Taman Jati Cimel | 2723 | 0.0 | 0.0 | 0.0 |
| Jembatan Jl. L. Malahayati | 2723 | 0.0 | 0.0 | 0.0 |
| Rumah Pompa Kemang 2 | 2723 | 0.0 | 0.0 | 0.0 |
| Rumah Pompa POLDER Kamal (Ultrasonic) | 1249 | 0.0 | 0.0 | 0.0 |
| Stasiun Pompa Sub Sistem Kali Sunter - Lagoa (Ultrasonic) | 1249 | 0.0 | 0.0 | 0.0 |
| Gedung Pompa Cilincing (Ultrasonic) | 1249 | 0.0 | 0.0 | 0.0 |
| Pompa Cilincing (Bubble) | 2 | 0.0 | 0.0 | 0.0 |
