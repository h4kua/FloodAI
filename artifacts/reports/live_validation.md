# Live validation

Generated 2026-12-04T16:28:49+00:00 by `scripts/live_validation.py`. Period 2026-11-05 to 2026-12-03 (29 days with snapshots). Flood days reported: 2026-11-24, 2026-11-27, 2026-12-01, 2026-12-02.

Each 15-minute snapshot replayed through the code now served (daily model + learned layer + Siaga 1 rule); rules = river-post status or the daily model's Waspada. News is a partial label.

Share of snapshots per level: learned {'Aman': 0.582, 'Waspada': 0.411, 'Siaga': 0.001, 'Bahaya': 0.006}; rules {'Aman': 0.726, 'Waspada': 0.274, 'Siaga': 0.0, 'Bahaya': 0.0}.

| Level (day's highest) | Approach | Warning days | Flood days | Warned flood days | Warning days without a report | Missed flood days |
|---|---|---|---|---|---|---|
| >= Waspada | learned | 23 | 4 | 4 | 19 | 0 |
| >= Siaga | learned | 4 | 4 | 3 | 1 | 1 |
| >= Bahaya | learned | 4 | 4 | 3 | 1 | 1 |
| >= Waspada | rules | 17 | 4 | 3 | 14 | 1 |
| >= Siaga | rules | 0 | 4 | 0 | 0 | 4 |
| >= Bahaya | rules | 0 | 4 | 0 | 0 | 4 |

Shown = the highest level the site logged live that day (decision log, from 24 Nov 2026) and its chance. It includes safety-rule levels; the replay can run ahead of it (IMERG half-hours reach the site later).

| Day | Daily chance (lag) | Layer's highest chance | Learned | Rules | Shown (chance) | Flood reported |
|---|---|---|---|---|---|---|
| 2026-11-05 | 0.089 (1) | - | Aman | Aman | - | no |
| 2026-11-06 | 0.206 (1) | 0.205 | Waspada | Waspada | - | no |
| 2026-11-07 | 0.135 (1) | 0.143 | Aman | Waspada | - | no |
| 2026-11-08 | 0.089 (1) | 0.143 | Aman | Aman | - | no |
| 2026-11-09 | 0.121 (1) | 0.307 | Waspada | Waspada | - | no |
| 2026-11-10 | 0.206 (1) | 0.502 | Waspada | Waspada | - | no |
| 2026-11-11 | 0.071 (1) | 0.286 | Waspada | Aman | - | no |
| 2026-11-12 | 0.061 (1) | 0.17 | Aman | Waspada | - | no |
| 2026-11-13 | 0.097 (1) | 0.427 | Waspada | Waspada | - | no |
| 2026-11-14 | 0.084 (1) | 0.542 | Waspada | Aman | - | no |
| 2026-11-15 | 0.061 (1) | 0.246 | Waspada | Aman | - | no |
| 2026-11-16 | 0.061 (1) | 0.205 | Waspada | Waspada | - | no |
| 2026-11-17 | 0.071 (1) | 0.461 | Waspada | Aman | - | no |
| 2026-11-18 | 0.061 (1) | 0.164 | Aman | Aman | - | no |
| 2026-11-19 | 0.084 (1) | 0.254 | Waspada | Aman | - | no |
| 2026-11-20 | 0.089 (1) | 0.204 | Waspada | Aman | - | no |
| 2026-11-21 | 0.089 (1) | 0.26 | Waspada | Aman | - | no |
| 2026-11-22 | 0.071 (1) | 0.172 | Aman | Waspada | - | no |
| 2026-11-23 | 0.084 (1) | 0.346 | Waspada | Waspada | - | no |
| 2026-11-24 | 0.068 (1) | 0.791 | Bahaya | Waspada | Bahaya (0.8479) | yes |
| 2026-11-25 | 0.097 (1) | 0.428 | Waspada | Waspada | Bahaya (0.5248) | no |
| 2026-11-26 | 0.084 (1) | 0.501 | Waspada | Waspada | Waspada (0.4749) | no |
| 2026-11-27 | 0.089 (1) | 0.295 | Waspada | Aman | Bahaya (0.2752) | yes |
| 2026-11-28 | 0.089 (1) | 0.479 | Waspada | Waspada | Bahaya (0.479) | no |
| 2026-11-29 | 0.135 (1) | 0.279 | Waspada | Waspada | Siaga (-) | no |
| 2026-11-30 | 0.084 (1) | 0.31 | Waspada | Aman | Bahaya (0.2942) | no |
| 2026-12-01 | 0.089 (1) | 0.254 | Bahaya | Waspada | Bahaya (0.2152) | yes |
| 2026-12-02 | 0.076 (1) | 0.442 | Bahaya | Waspada | Bahaya (0.3831) | yes |
| 2026-12-03 | 0.089 (1) | 0.366 | Bahaya | Waspada | Waspada (0.3665) | no |
