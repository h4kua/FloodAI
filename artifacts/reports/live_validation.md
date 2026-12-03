# Live validation

Generated 2026-12-03T07:17:26+00:00 by `scripts/live_validation.py`. Period 2026-11-05 to 2026-12-02 (28 days with snapshots). Flood days reported: 2026-12-01, 2026-12-02.

Each 15-minute snapshot replayed through the code now served (daily model + learned layer + Siaga 1 rule); rules = river-post status or the daily model's Waspada. News is a partial label.

Share of snapshots per level: learned {'Aman': 0.617, 'Waspada': 0.379, 'Siaga': 0.003, 'Bahaya': 0.001}; rules {'Aman': 0.716, 'Waspada': 0.284, 'Siaga': 0.0, 'Bahaya': 0.0}.

| Level (day's highest) | Approach | Warning days | Flood days | Warned flood days | Warning days without a report | Missed flood days |
|---|---|---|---|---|---|---|
| >= Waspada | learned | 21 | 2 | 2 | 19 | 0 |
| >= Siaga | learned | 2 | 2 | 0 | 2 | 2 |
| >= Bahaya | learned | 2 | 2 | 0 | 2 | 2 |
| >= Waspada | rules | 16 | 2 | 2 | 14 | 0 |
| >= Siaga | rules | 1 | 2 | 0 | 1 | 2 |
| >= Bahaya | rules | 1 | 2 | 0 | 1 | 2 |

Shown = the highest level the site logged live that day (decision log, from 24 Nov 2026) and its chance. It includes safety-rule levels; the replay can run ahead of it (IMERG half-hours reach the site later).

| Day | Daily chance (lag) | Layer's highest chance | Learned | Rules | Shown (chance) | Flood reported |
|---|---|---|---|---|---|---|
| 2026-11-05 | 0.089 (1) | - | Aman | Aman | - | no |
| 2026-11-06 | 0.206 (1) | 0.186 | Aman | Waspada | - | no |
| 2026-11-07 | 0.135 (1) | 0.154 | Aman | Waspada | - | no |
| 2026-11-08 | 0.089 (1) | 0.154 | Aman | Aman | - | no |
| 2026-11-09 | 0.121 (1) | 0.336 | Waspada | Waspada | - | no |
| 2026-11-10 | 0.135 (1) | 0.504 | Waspada | Waspada | - | no |
| 2026-11-11 | 0.061 (1) | 0.309 | Waspada | Aman | - | no |
| 2026-11-12 | 0.061 (1) | 0.265 | Bahaya | Bahaya | - | no |
| 2026-11-13 | 0.135 (1) | 0.496 | Waspada | Waspada | - | no |
| 2026-11-14 | 0.084 (1) | 0.44 | Waspada | Aman | - | no |
| 2026-11-15 | 0.068 (1) | 0.205 | Waspada | Aman | - | no |
| 2026-11-16 | 0.061 (1) | 0.202 | Waspada | Waspada | - | no |
| 2026-11-17 | 0.071 (1) | 0.439 | Waspada | Aman | - | no |
| 2026-11-18 | 0.061 (1) | 0.192 | Aman | Aman | - | no |
| 2026-11-19 | 0.084 (1) | 0.223 | Waspada | Aman | - | no |
| 2026-11-20 | 0.089 (1) | 0.176 | Aman | Aman | - | no |
| 2026-11-21 | 0.089 (1) | 0.241 | Waspada | Aman | - | no |
| 2026-11-22 | 0.071 (1) | 0.195 | Aman | Waspada | - | no |
| 2026-11-23 | 0.084 (1) | 0.386 | Waspada | Waspada | - | no |
| 2026-11-24 | 0.068 (1) | 0.826 | Bahaya | Waspada | Bahaya (0.8479) | no |
| 2026-11-25 | 0.097 (1) | 0.415 | Waspada | Waspada | Bahaya (0.5248) | no |
| 2026-11-26 | 0.084 (1) | 0.478 | Waspada | Waspada | Waspada (0.4749) | no |
| 2026-11-27 | 0.089 (1) | 0.299 | Waspada | Aman | Bahaya (0.2752) | no |
| 2026-11-28 | 0.089 (1) | 0.488 | Waspada | Waspada | Bahaya (0.479) | no |
| 2026-11-29 | 0.135 (1) | 0.316 | Waspada | Waspada | Siaga (-) | no |
| 2026-11-30 | 0.084 (1) | 0.331 | Waspada | Aman | Bahaya (0.2942) | no |
| 2026-12-01 | 0.089 (1) | 0.215 | Waspada | Waspada | Bahaya (0.2152) | yes |
| 2026-12-02 | 0.076 (1) | 0.383 | Waspada | Waspada | Bahaya (0.3831) | yes |
