# City status: out-of-time evaluation (lag 1)

Generated 2026-12-06T06:39:03+00:00 by `scripts/evaluate_status_levels.py`. Test years [2019, 2020, 2021, 2025]: 3090 snapshots on 1062 days; a flood on 22.1% of snapshots, a large flood (5+ kecamatan) on 7.6%. Intervals: 95 %, resampling days.

## Leakage check

| test year | training data | last training date | calibration year (model fitted on) | first test date |
|---|---|---|---|---|
| 2019 | 2016-2018 | 2018-12-31 | 2018 (2016-2017) | 2019-03-01 |
| 2020 | 2016-2019 | 2019-12-31 | 2019 (2016-2018) | 2020-01-07 |
| 2021 | 2016-2020 | 2020-12-31 | 2020 (2016-2019) | 2021-08-01 |
| 2025 | 2016-2021 | 2021-12-31 | 2021 (2016-2020) | 2025-01-02 |

The label is not a feature. The daily model's chance is out of sample per year, but its isotonic map was fitted on every year's out-of-sample predictions (test years included). With the raw chance instead: ROC-AUC 0.79 vs 0.789 [0.759, 0.82].

## Levels (each level = at or above it)

### any flood

| method | level | share of snapshots | precision | recall | false negatives |
|---|---|---|---|---|---|
| learned layer (served) | Waspada | 0.37 | 0.429 [0.38, 0.481] | 0.717 [0.666, 0.767] | 193 |
| learned layer (served) | Siaga | 0.065 | 0.772 [0.687, 0.853] | 0.228 [0.183, 0.272] | 527 |
| learned layer (served) | Bahaya | 0.032 | 0.83 [0.734, 0.916] | 0.122 [0.091, 0.156] | 600 |
| TMA rules | Waspada | 0.201 | 0.489 [0.426, 0.544] | 0.444 [0.397, 0.491] | 380 |
| TMA rules | Siaga | 0.039 | 0.727 [0.624, 0.814] | 0.129 [0.099, 0.165] | 595 |
| TMA rules | Bahaya | 0.015 | 0.761 [0.594, 0.898] | 0.051 [0.033, 0.073] | 648 |
| persistence | Waspada | 0.21 | 0.494 [0.425, 0.564] | 0.469 [0.41, 0.538] | 363 |
| persistence | Siaga | 0.21 | 0.494 [0.425, 0.564] | 0.469 [0.41, 0.538] | 363 |
| persistence | Bahaya | 0.073 | 0.665 [0.536, 0.789] | 0.221 [0.167, 0.274] | 532 |

### large flood

| method | level | share of snapshots | precision | recall | false negatives |
|---|---|---|---|---|---|
| learned layer (served) | Waspada | 0.37 | 0.169 | 0.821 | 42 |
| learned layer (served) | Siaga | 0.065 | 0.406 | 0.349 | 153 |
| learned layer (served) | Bahaya | 0.032 | 0.53 | 0.226 | 182 |
| TMA rules | Waspada | 0.201 | 0.218 | 0.574 | 100 |
| TMA rules | Siaga | 0.039 | 0.397 | 0.204 | 187 |
| TMA rules | Bahaya | 0.015 | 0.435 | 0.085 | 215 |
| persistence | Waspada | 0.21 | 0.227 | 0.626 | 88 |
| persistence | Siaga | 0.21 | 0.227 | 0.626 | 88 |
| persistence | Bahaya | 0.073 | 0.405 | 0.391 | 143 |

## Probabilities

| probability | ROC-AUC | Brier | ECE |
|---|---|---|---|
| served (as on the site, uncalibrated) | 0.789 [0.759, 0.82] | 0.145 | 0.08 [0.061, 0.105] |
| raw (model without the calibration year) | 0.724 [0.687, 0.761] | 0.159 | 0.099 [0.075, 0.125] |
| calibrated (isotonic on the calibration year) | 0.689 [0.646, 0.729] | 0.154 | 0.049 [0.044, 0.074] |
| Platt (on leave-one-year-out scores of earlier years) | 0.652 [0.609, 0.698] | 0.159 | 0.062 [0.042, 0.09] |
| isotonic (on leave-one-year-out scores of earlier years) | 0.765 [0.735, 0.795] | 0.156 | 0.085 [0.063, 0.108] |
| persistence (flood yesterday 0/1) | 0.666 [0.633, 0.701] | 0.224 | 0.224 [0.196, 0.251] |

The two maps on leave-one-year-out scores use only earlier years (the data the served thresholds use). Per test year, the ROC-AUC of those scores and the Platt slope: 2019: 0.471, slope -0.108; 2020: 0.73, slope 0.471; 2021: 0.738, slope 0.544; 2025: 0.76, slope 0.623. A negative slope reverses that year's order (2019: its scores come from 2016-2018, patchy water data), and the observed flood share moves from year to year more than any fixed map can follow.

![reliability](figures/status_reliability.png)

## Per test year (any flood)

| year | snapshots | flood share | method | Siaga precision | Siaga recall | Bahaya precision | Bahaya recall |
|---|---|---|---|---|---|---|---|
| 2019 | 1055 | 0.088 | learned layer (served) | 0.694 | 0.269 | 0.733 | 0.118 |
| 2019 | 1055 | 0.088 | TMA rules | 0.733 | 0.118 | 0.6 | 0.032 |
| 2019 | 1055 | 0.088 | persistence | 0.209 | 0.194 | 0.333 | 0.086 |
| 2020 | 1166 | 0.303 | learned layer (served) | 0.827 | 0.176 | 0.857 | 0.102 |
| 2020 | 1166 | 0.303 | TMA rules | 0.659 | 0.082 | 0.714 | 0.028 |
| 2020 | 1166 | 0.303 | persistence | 0.505 | 0.473 | 0.675 | 0.317 |
| 2021 | 528 | 0.193 | learned layer (served) | 0.821 | 0.225 | 0.875 | 0.069 |
| 2021 | 528 | 0.193 | TMA rules | 0.667 | 0.02 | 1.0 | 0.01 |
| 2021 | 528 | 0.193 | persistence | 0.451 | 0.451 | 0.75 | 0.118 |
| 2025 | 341 | 0.396 | learned layer (served) | 0.73 | 0.341 | 0.829 | 0.215 |
| 2025 | 341 | 0.396 | TMA rules | 0.78 | 0.341 | 0.808 | 0.156 |
| 2025 | 341 | 0.396 | persistence | 0.69 | 0.659 | 0.905 | 0.141 |

ECE per year: 2019: served 0.027, raw 0.014, calibrated 0.049, Platt 0.085, isotonic 0.06; 2020: served 0.18, raw 0.198, calibrated 0.148, Platt 0.185, isotonic 0.179; 2021: served 0.045, raw 0.063, calibrated 0.132, Platt 0.063, isotonic 0.08; 2025: served 0.153, raw 0.156, calibrated 0.162, Platt 0.122, isotonic 0.12

