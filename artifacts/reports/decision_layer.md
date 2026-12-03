# Learned decision layer vs the current rules

Generated 2026-12-03T07:57:48+00:00 by `scripts/train_decision_layer.py` on cuda (1000 day resamples).

Features: p, w_max_now, w_frac1_now, w_frac2_now, w_upstream_now, w_manggarai_now, w_max_d1, w_frac1_d1, w_frac2_d1, w_upstream_d1, w_manggarai_d1, today_mean, today_max, today_bogor, hour. Current = river rules (Siaga 3/2/1 -> Waspada/Siaga/Bahaya) + the daily model's Waspada. Learned: a flood score from one of three learners (depth-3 tree; logistic regression; XGBoost depth 2 with every feature monotone increasing), thresholds per level set on the training years (leave-one-year-out scores) at the precision the current level has there, so at equal precision the one catching more floods is better. A river post at Siaga 1 stays Bahaya. Test years 2019, 2020, 2021, 2025, each trained on earlier snapshots only. 'Equal volume' re-cuts the learned score on the test rows to the current alarm shares (a ranking check, not deployable).

Served: **xgb_monotone** (volume-matched thresholds), thresholds {'lag 1': {'PRE_ALERT': 0.20341, 'WARNING': 0.6475, 'DANGER': 0.78775}, 'lag 2': {'PRE_ALERT': 0.21523, 'WARNING': 0.65121, 'DANGER': 0.78996}, 'lag 3': {'PRE_ALERT': 0.20852, 'WARNING': 0.652, 'DANGER': 0.79609}}.

## lag 1 · 3090 test snapshots on 1062 days (flood days 0.221, large 0.076)

### tree · precision-matched

Thresholds by test year: {'2019': {'Waspada': None, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.2949, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.3028, 'Siaga': 0.5251, 'Bahaya': None}, '2025': {'Waspada': 0.3167, 'Siaga': 0.7073, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.74 [0.701–0.774], difference [0.011, 0.079].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.11 / 0.305 / 0.614 | [-0.315, -0.188], [0.087, 0.228] | 0.518 / 0.341 | [-0.106, 0.022], [-0.16, -0.074] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.04 / 0.108 / 0.597 | [-0.06, 0.022], [-0.276, 0.01] | 0.126 / 0.642 | [-0.051, 0.048], [-0.246, 0.069] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.078 / 0.768 | [-0.004, 0.06], [-0.208, 0.221] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.725 [0.673–0.775], difference [-0.069, 0.016].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.11 / 0.379 / 0.263 | [-0.431, -0.224], [0.012, 0.116] | 0.489 / 0.111 | [-0.32, -0.128], [-0.12, -0.061] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.04 / 0.111 / 0.21 | [-0.16, -0.031], [-0.297, -0.075] | 0.174 / 0.306 | [-0.12, 0.053], [-0.224, 0.053] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.153 / 0.522 | [0.0, 0.139], [-0.132, 0.311] |

Snapshots below the current level: 0.195 (with a river post at Siaga 2+: 0.024).

### logistic · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.4674, 'Siaga': 0.6257, 'Bahaya': None}, '2020': {'Waspada': 0.0947, 'Siaga': 0.7057, 'Bahaya': 0.945}, '2021': {'Waspada': 0.1707, 'Siaga': 0.57, 'Bahaya': 0.7981}, '2025': {'Waspada': 0.1698, 'Siaga': 0.3557, 'Bahaya': 0.8179}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.763 [0.721–0.8], difference [0.034, 0.103].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.255 / 0.551 / 0.478 | [-0.064, 0.046], [-0.019, 0.06] | 0.549 / 0.451 | [-0.068, 0.045], [-0.05, 0.034] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.05 / 0.163 / 0.725 | [0.003, 0.066], [-0.099, 0.1] | 0.142 / 0.802 | [-0.026, 0.05], [-0.057, 0.205] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.021 / 0.078 / 0.803 | [0.012, 0.046], [-0.033, 0.125] | 0.059 / 0.87 | [-0.019, 0.036], [-0.135, 0.32] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.784 [0.717–0.837], difference [-0.015, 0.076].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.255 / 0.711 / 0.212 | [-0.09, 0.096], [-0.014, 0.039] | 0.647 / 0.183 | [-0.167, 0.04], [-0.045, 0.008] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.05 / 0.234 / 0.359 | [-0.031, 0.088], [-0.135, 0.053] | 0.289 / 0.562 | [0.005, 0.16], [0.023, 0.299] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.021 / 0.123 / 0.439 | [0.008, 0.081], [-0.091, 0.113] | 0.123 / 0.63 | [-0.018, 0.103], [-0.054, 0.42] |

Snapshots below the current level: 0.108 (with a river post at Siaga 2+: 0.016).

### logistic · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.0533, 'Siaga': 0.2486, 'Bahaya': 0.3982}, '2020': {'Waspada': 0.0942, 'Siaga': 0.483, 'Bahaya': 0.7079}, '2021': {'Waspada': 0.1672, 'Siaga': 0.6766, 'Bahaya': 0.8374}, '2025': {'Waspada': 0.1781, 'Siaga': 0.6967, 'Bahaya': 0.8713}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.763 [0.721–0.8], difference [0.034, 0.103].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.431 / 0.646 / 0.331 | [0.034, 0.137], [-0.165, -0.092] | 0.549 / 0.451 | [-0.068, 0.045], [-0.05, 0.034] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.057 / 0.189 / 0.733 | [0.024, 0.099], [-0.101, 0.125] | 0.142 / 0.802 | [-0.026, 0.05], [-0.057, 0.205] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.036 / 0.126 / 0.782 | [0.05, 0.103], [-0.105, 0.145] | 0.059 / 0.87 | [-0.019, 0.036], [-0.135, 0.32] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.784 [0.717–0.837], difference [-0.015, 0.076].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.431 / 0.774 / 0.137 | [-0.014, 0.152], [-0.088, -0.04] | 0.647 / 0.183 | [-0.167, 0.04], [-0.045, 0.008] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.057 / 0.349 / 0.466 | [0.064, 0.222], [-0.04, 0.178] | 0.289 / 0.562 | [0.005, 0.16], [0.023, 0.299] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.036 / 0.213 / 0.455 | [0.075, 0.188], [-0.125, 0.154] | 0.123 / 0.63 | [-0.018, 0.103], [-0.054, 0.42] |

Snapshots below the current level: 0.077 (with a river post at Siaga 2+: 0.019).

### xgb_monotone · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.5314, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0871, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.1534, 'Siaga': None, 'Bahaya': None}, '2025': {'Waspada': 0.153, 'Siaga': 0.4528, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.789 [0.752–0.823], difference [0.063, 0.128].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.315 / 0.64 / 0.449 | [0.015, 0.145], [-0.052, 0.034] | 0.58 / 0.475 | [-0.039, 0.083], [-0.025, 0.062] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.043 / 0.111 / 0.567 | [-0.043, 0.007], [-0.257, -0.065] | 0.143 / 0.81 | [-0.024, 0.058], [-0.019, 0.198] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.064 / 0.957 | [-0.008, 0.036], [0.035, 0.367] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.795 [0.736–0.847], difference [-0.002, 0.088].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.315 / 0.762 / 0.184 | [-0.04, 0.153], [-0.041, 0.011] | 0.689 / 0.194 | [-0.111, 0.076], [-0.03, 0.02] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.043 / 0.119 / 0.209 | [-0.142, -0.035], [-0.278, -0.105] | 0.196 / 0.38 | [-0.074, 0.06], [-0.125, 0.098] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.089 / 0.457 | [-0.037, 0.05], [-0.164, 0.205] |

Snapshots below the current level: 0.099 (with a river post at Siaga 2+: 0.017).

### xgb_monotone · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.074, 'Siaga': 0.3524, 'Bahaya': 0.4811}, '2020': {'Waspada': 0.086, 'Siaga': 0.4768, 'Bahaya': 0.6282}, '2021': {'Waspada': 0.1731, 'Siaga': 0.6205, 'Bahaya': 0.7626}, '2025': {'Waspada': 0.194, 'Siaga': 0.661, 'Bahaya': 0.8125}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.789 [0.752–0.823], difference [0.063, 0.128].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.37 / 0.717 / 0.429 | [0.1, 0.219], [-0.069, 0.006] | 0.58 / 0.475 | [-0.039, 0.083], [-0.025, 0.062] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.065 / 0.228 / 0.772 | [0.061, 0.142], [-0.052, 0.141] | 0.143 / 0.81 | [-0.024, 0.058], [-0.019, 0.198] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.032 / 0.122 / 0.83 | [0.049, 0.096], [-0.029, 0.184] | 0.064 / 0.957 | [-0.008, 0.036], [0.035, 0.367] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.795 [0.736–0.847], difference [-0.002, 0.088].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.37 / 0.821 / 0.169 | [0.033, 0.198], [-0.055, -0.01] | 0.689 / 0.194 | [-0.111, 0.076], [-0.03, 0.02] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.065 / 0.349 / 0.406 | [0.068, 0.218], [-0.097, 0.104] | 0.196 / 0.38 | [-0.074, 0.06], [-0.125, 0.098] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.032 / 0.226 / 0.53 | [0.088, 0.196], [-0.026, 0.221] | 0.089 / 0.457 | [-0.037, 0.05], [-0.164, 0.205] |

Snapshots below the current level: 0.073 (with a river post at Siaga 2+: 0.014).

## lag 2 · 3090 test snapshots on 1062 days (flood days 0.221, large 0.076)

### tree · precision-matched

Thresholds by test year: {'2019': {'Waspada': None, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.2949, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.215, 'Siaga': None, 'Bahaya': None}, '2025': {'Waspada': 0.2242, 'Siaga': None, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.713 [0.671–0.75], difference [-0.008, 0.069].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.14 / 0.341 / 0.538 | [-0.235, -0.122], [0.017, 0.134] | 0.523 / 0.339 | [-0.067, 0.066], [-0.173, -0.076] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.015 / 0.051 / 0.761 | [-0.103, -0.056], [-0.084, 0.154] | 0.151 / 0.736 | [-0.015, 0.063], [-0.118, 0.137] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.089 / 0.726 | [0.006, 0.073], [-0.24, 0.17] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.699 [0.643–0.753], difference [-0.086, 0.018].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.14 / 0.391 / 0.212 | [-0.36, -0.152], [-0.028, 0.057] | 0.506 / 0.113 | [-0.257, -0.039], [-0.119, -0.056] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.015 / 0.085 / 0.435 | [-0.176, -0.071], [-0.086, 0.178] | 0.226 / 0.379 | [-0.055, 0.094], [-0.13, 0.098] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.166 / 0.464 | [0.008, 0.154], [-0.175, 0.239] |

Snapshots below the current level: 0.16 (with a river post at Siaga 2+: 0.024).

### logistic · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.4464, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0885, 'Siaga': 0.7049, 'Bahaya': 0.9354}, '2021': {'Waspada': 0.1609, 'Siaga': 0.581, 'Bahaya': 0.8031}, '2025': {'Waspada': 0.1652, 'Siaga': 0.3739, 'Bahaya': 0.8304}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.763 [0.721–0.801], difference [0.045, 0.113].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.275 / 0.574 / 0.461 | [-0.003, 0.104], [-0.046, 0.037] | 0.534 / 0.476 | [-0.047, 0.068], [-0.037, 0.055] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.046 / 0.148 / 0.716 | [-0.013, 0.05], [-0.108, 0.09] | 0.142 / 0.802 | [-0.025, 0.05], [-0.055, 0.206] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.022 / 0.079 / 0.806 | [0.013, 0.046], [-0.033, 0.13] | 0.059 / 0.87 | [-0.019, 0.036], [-0.14, 0.321] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.782 [0.715–0.837], difference [0.004, 0.096].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.275 / 0.723 / 0.2 | [-0.017, 0.168], [-0.025, 0.028] | 0.647 / 0.198 | [-0.109, 0.094], [-0.031, 0.028] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.046 / 0.204 / 0.34 | [-0.069, 0.061], [-0.154, 0.038] | 0.281 / 0.545 | [-0.0, 0.147], [0.016, 0.287] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.022 / 0.128 / 0.448 | [0.012, 0.086], [-0.082, 0.12] | 0.123 / 0.63 | [-0.019, 0.103], [-0.047, 0.425] |

Snapshots below the current level: 0.095 (with a river post at Siaga 2+: 0.017).

### logistic · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.0515, 'Siaga': 0.2377, 'Bahaya': 0.3867}, '2020': {'Waspada': 0.095, 'Siaga': 0.4671, 'Bahaya': 0.7061}, '2021': {'Waspada': 0.1709, 'Siaga': 0.6511, 'Bahaya': 0.845}, '2025': {'Waspada': 0.1888, 'Siaga': 0.6837, 'Bahaya': 0.8694}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.763 [0.721–0.801], difference [0.045, 0.113].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.431 / 0.646 / 0.331 | [0.073, 0.171], [-0.171, -0.098] | 0.534 / 0.476 | [-0.047, 0.068], [-0.037, 0.055] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.06 / 0.193 / 0.714 | [0.027, 0.105], [-0.127, 0.105] | 0.142 / 0.802 | [-0.025, 0.05], [-0.055, 0.206] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.036 / 0.127 / 0.784 | [0.051, 0.105], [-0.107, 0.148] | 0.059 / 0.87 | [-0.019, 0.036], [-0.14, 0.321] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.782 [0.715–0.837], difference [0.004, 0.096].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.431 / 0.774 / 0.137 | [0.044, 0.208], [-0.087, -0.038] | 0.647 / 0.198 | [-0.109, 0.094], [-0.031, 0.028] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.06 / 0.345 / 0.438 | [0.062, 0.212], [-0.064, 0.146] | 0.281 / 0.545 | [-0.0, 0.147], [0.016, 0.287] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.036 / 0.217 / 0.459 | [0.076, 0.194], [-0.121, 0.16] | 0.123 / 0.63 | [-0.019, 0.103], [-0.047, 0.425] |

Snapshots below the current level: 0.068 (with a river post at Siaga 2+: 0.018).

### xgb_monotone · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.5546, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0719, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.1493, 'Siaga': None, 'Bahaya': None}, '2025': {'Waspada': 0.1562, 'Siaga': 0.4068, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.791 [0.754–0.823], difference [0.077, 0.14].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.336 / 0.663 / 0.437 | [0.079, 0.208], [-0.072, 0.014] | 0.551 / 0.49 | [-0.03, 0.088], [-0.02, 0.074] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.046 / 0.116 / 0.556 | [-0.039, 0.012], [-0.265, -0.077] | 0.141 / 0.793 | [-0.024, 0.052], [-0.041, 0.184] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.063 / 0.935 | [-0.009, 0.035], [0.005, 0.345] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.796 [0.737–0.846], difference [0.02, 0.108].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.336 / 0.766 / 0.174 | [0.023, 0.219], [-0.051, 0.002] | 0.664 / 0.203 | [-0.083, 0.114], [-0.023, 0.033] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.046 / 0.119 / 0.197 | [-0.142, -0.035], [-0.287, -0.117] | 0.2 / 0.388 | [-0.07, 0.06], [-0.12, 0.104] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.089 / 0.457 | [-0.037, 0.05], [-0.167, 0.208] |

Snapshots below the current level: 0.086 (with a river post at Siaga 2+: 0.016).

### xgb_monotone · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.074, 'Siaga': 0.3754, 'Bahaya': 0.5075}, '2020': {'Waspada': 0.0956, 'Siaga': 0.4885, 'Bahaya': 0.6396}, '2021': {'Waspada': 0.1954, 'Siaga': 0.6188, 'Bahaya': 0.7633}, '2025': {'Waspada': 0.2112, 'Siaga': 0.6689, 'Bahaya': 0.8109}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.791 [0.754–0.823], difference [0.077, 0.14].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.35 / 0.684 / 0.432 | [0.103, 0.221], [-0.071, 0.005] | 0.551 / 0.49 | [-0.03, 0.088], [-0.02, 0.074] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.062 / 0.217 / 0.767 | [0.05, 0.127], [-0.059, 0.138] | 0.141 / 0.793 | [-0.024, 0.052], [-0.041, 0.184] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.03 / 0.114 / 0.83 | [0.042, 0.088], [-0.02, 0.176] | 0.063 / 0.935 | [-0.009, 0.035], [0.005, 0.345] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.796 [0.737–0.846], difference [0.02, 0.108].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.35 / 0.783 / 0.17 | [0.056, 0.217], [-0.053, -0.007] | 0.664 / 0.203 | [-0.083, 0.114], [-0.023, 0.033] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.062 / 0.336 / 0.409 | [0.058, 0.205], [-0.093, 0.108] | 0.2 / 0.388 | [-0.07, 0.06], [-0.12, 0.104] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.03 / 0.213 / 0.532 | [0.077, 0.182], [-0.019, 0.217] | 0.089 / 0.457 | [-0.037, 0.05], [-0.167, 0.208] |

Snapshots below the current level: 0.069 (with a river post at Siaga 2+: 0.014).

## lag 3 · 3090 test snapshots on 1062 days (flood days 0.221, large 0.076)

### tree · precision-matched

Thresholds by test year: {'2019': {'Waspada': None, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.2, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.2675, 'Siaga': 0.6105, 'Bahaya': None}, '2025': {'Waspada': 0.2318, 'Siaga': 0.6633, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.734 [0.696–0.77], difference [0.014, 0.084].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.139 / 0.34 / 0.538 | [-0.246, -0.134], [0.021, 0.137] | 0.508 / 0.347 | [-0.09, 0.041], [-0.158, -0.066] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.024 / 0.072 / 0.662 | [-0.085, -0.029], [-0.205, 0.071] | 0.119 / 0.669 | [-0.049, 0.032], [-0.215, 0.097] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.089 / 0.726 | [0.006, 0.073], [-0.24, 0.17] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.716 [0.657–0.772], difference [-0.061, 0.032].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.139 / 0.391 / 0.213 | [-0.37, -0.162], [-0.025, 0.059] | 0.481 / 0.113 | [-0.274, -0.081], [-0.112, -0.055] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.024 / 0.102 / 0.324 | [-0.161, -0.048], [-0.183, 0.05] | 0.191 / 0.372 | [-0.097, 0.061], [-0.174, 0.113] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.166 / 0.464 | [0.008, 0.154], [-0.175, 0.239] |

Snapshots below the current level: 0.165 (with a river post at Siaga 2+: 0.024).

### logistic · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.4699, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.089, 'Siaga': 0.6704, 'Bahaya': 0.9396}, '2021': {'Waspada': 0.1612, 'Siaga': 0.6523, 'Bahaya': 0.8415}, '2025': {'Waspada': 0.1639, 'Siaga': 0.5356, 'Bahaya': 0.847}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.761 [0.72–0.8], difference [0.042, 0.111].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.274 / 0.577 / 0.466 | [-0.005, 0.097], [-0.036, 0.044] | 0.534 / 0.464 | [-0.054, 0.061], [-0.041, 0.047] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.035 / 0.124 / 0.787 | [-0.037, 0.026], [-0.039, 0.158] | 0.143 / 0.81 | [-0.023, 0.051], [-0.048, 0.214] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.021 / 0.076 / 0.8 | [0.01, 0.044], [-0.037, 0.124] | 0.059 / 0.87 | [-0.02, 0.036], [-0.137, 0.321] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.778 [0.71–0.834], difference [-0.003, 0.092].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.274 / 0.736 / 0.204 | [-0.009, 0.176], [-0.016, 0.034] | 0.643 / 0.192 | [-0.117, 0.087], [-0.032, 0.025] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.035 / 0.2 / 0.435 | [-0.074, 0.056], [-0.068, 0.142] | 0.289 / 0.562 | [0.005, 0.156], [0.034, 0.298] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.021 / 0.119 / 0.431 | [0.005, 0.076], [-0.099, 0.105] | 0.123 / 0.63 | [-0.019, 0.103], [-0.052, 0.427] |

Snapshots below the current level: 0.102 (with a river post at Siaga 2+: 0.02).

### logistic · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.0584, 'Siaga': 0.2484, 'Bahaya': 0.416}, '2020': {'Waspada': 0.0966, 'Siaga': 0.4617, 'Bahaya': 0.7241}, '2021': {'Waspada': 0.1696, 'Siaga': 0.6628, 'Bahaya': 0.8526}, '2025': {'Waspada': 0.1854, 'Siaga': 0.6931, 'Bahaya': 0.8708}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.761 [0.72–0.8], difference [0.042, 0.111].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.419 / 0.638 / 0.336 | [0.053, 0.158], [-0.161, -0.088] | 0.534 / 0.464 | [-0.054, 0.061], [-0.041, 0.047] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.059 / 0.192 / 0.724 | [0.027, 0.102], [-0.114, 0.116] | 0.143 / 0.81 | [-0.023, 0.051], [-0.048, 0.214] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.034 / 0.122 / 0.79 | [0.047, 0.097], [-0.097, 0.145] | 0.059 / 0.87 | [-0.02, 0.036], [-0.137, 0.321] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.778 [0.71–0.834], difference [-0.003, 0.092].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.419 / 0.766 / 0.139 | [0.022, 0.196], [-0.081, -0.033] | 0.643 / 0.192 | [-0.117, 0.087], [-0.032, 0.025] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.059 / 0.336 / 0.436 | [0.051, 0.204], [-0.067, 0.148] | 0.289 / 0.562 | [0.005, 0.156], [0.034, 0.298] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.034 / 0.204 / 0.457 | [0.07, 0.175], [-0.112, 0.149] | 0.123 / 0.63 | [-0.019, 0.103], [-0.052, 0.427] |

Snapshots below the current level: 0.076 (with a river post at Siaga 2+: 0.018).

### xgb_monotone · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.5453, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0734, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.1556, 'Siaga': 0.5385, 'Bahaya': None}, '2025': {'Waspada': 0.156, 'Siaga': 0.4107, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.788 [0.751–0.821], difference [0.071, 0.134].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.327 / 0.647 / 0.438 | [0.056, 0.179], [-0.066, 0.018] | 0.556 / 0.483 | [-0.034, 0.083], [-0.02, 0.068] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.059 / 0.157 / 0.588 | [-0.007, 0.063], [-0.237, -0.037] | 0.143 / 0.81 | [-0.022, 0.057], [-0.022, 0.201] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.063 / 0.935 | [-0.009, 0.035], [0.004, 0.346] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.79 [0.727–0.844], difference [0.014, 0.106].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.327 / 0.77 / 0.179 | [0.022, 0.218], [-0.043, 0.01] | 0.677 / 0.202 | [-0.078, 0.119], [-0.02, 0.034] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.059 / 0.149 / 0.192 | [-0.12, 0.005], [-0.299, -0.114] | 0.2 / 0.388 | [-0.069, 0.066], [-0.122, 0.107] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.094 / 0.478 | [-0.033, 0.053], [-0.148, 0.227] |

Snapshots below the current level: 0.091 (with a river post at Siaga 2+: 0.016).

### xgb_monotone · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.074, 'Siaga': 0.3928, 'Bahaya': 0.5199}, '2020': {'Waspada': 0.0928, 'Siaga': 0.5221, 'Bahaya': 0.6559}, '2021': {'Waspada': 0.1832, 'Siaga': 0.6198, 'Bahaya': 0.7813}, '2025': {'Waspada': 0.2025, 'Siaga': 0.6665, 'Bahaya': 0.8169}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.788 [0.751–0.821], difference [0.071, 0.134].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.35 / 0.69 / 0.435 | [0.1, 0.216], [-0.063, 0.015] | 0.556 / 0.483 | [-0.034, 0.083], [-0.02, 0.068] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.059 / 0.208 / 0.776 | [0.042, 0.12], [-0.05, 0.146] | 0.143 / 0.81 | [-0.022, 0.057], [-0.022, 0.201] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.029 / 0.11 / 0.824 | [0.038, 0.082], [-0.027, 0.166] | 0.063 / 0.935 | [-0.009, 0.035], [0.004, 0.346] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.79 [0.727–0.844], difference [0.014, 0.106].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.35 / 0.787 / 0.171 | [0.05, 0.222], [-0.047, -0.001] | 0.677 / 0.202 | [-0.078, 0.119], [-0.02, 0.034] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.059 / 0.319 / 0.41 | [0.042, 0.183], [-0.091, 0.106] | 0.2 / 0.388 | [-0.069, 0.066], [-0.122, 0.107] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.029 / 0.204 / 0.527 | [0.07, 0.172], [-0.022, 0.215] | 0.094 / 0.478 | [-0.033, 0.053], [-0.148, 0.227] |

Snapshots below the current level: 0.072 (with a river post at Siaga 2+: 0.015).

