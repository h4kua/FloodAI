# Learned decision layer vs the current rules

Generated 2026-12-03T07:47:53+00:00 by `scripts/train_decision_layer.py` on cuda (1000 day resamples).

Features: p, w_max_now, w_frac1_now, w_frac2_now, w_upstream_now, w_manggarai_now, w_max_d1, w_frac1_d1, w_frac2_d1, w_upstream_d1, w_manggarai_d1, today_mean, today_max, today_bogor, hour. Current = river rules (Siaga 3/2/1 -> Waspada/Siaga/Bahaya) + the daily model's Waspada. Learned: a flood score from one of three learners (depth-3 tree; logistic regression; XGBoost depth 2 with every feature monotone increasing), thresholds per level set on the training years (leave-one-year-out scores) at the precision the current level has there, so at equal precision the one catching more floods is better. A river post at Siaga 1 stays Bahaya. Test years 2019, 2020, 2021, 2025, each trained on earlier snapshots only. 'Equal volume' re-cuts the learned score on the test rows to the current alarm shares (a ranking check, not deployable).

## lag 1 · 3090 test snapshots on 1062 days (flood days 0.221, large 0.076)

### tree · precision-matched

Thresholds by test year: {'2019': {'Waspada': None, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.3223, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.2771, 'Siaga': 0.4222, 'Bahaya': None}, '2025': {'Waspada': 0.2333, 'Siaga': 0.5769, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.754 [0.717–0.788], difference [0.028, 0.092].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.093 / 0.252 / 0.597 | [-0.367, -0.246], [0.06, 0.214] | 0.561 / 0.45 | [-0.051, 0.058], [-0.048, 0.033] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.033 / 0.107 / 0.709 | [-0.061, 0.018], [-0.156, 0.113] | 0.139 / 0.772 | [-0.038, 0.061], [-0.103, 0.193] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.11 / 0.824 | [0.024, 0.092], [-0.108, 0.252] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.751 [0.697–0.798], difference [-0.044, 0.042].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.093 / 0.281 / 0.229 | [-0.53, -0.318], [-0.029, 0.089] | 0.617 / 0.17 | [-0.173, -0.004], [-0.053, -0.006] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.033 / 0.115 / 0.262 | [-0.157, -0.027], [-0.251, -0.011] | 0.213 / 0.407 | [-0.083, 0.09], [-0.137, 0.16] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.204 / 0.527 | [0.049, 0.192], [-0.108, 0.28] |

Snapshots below the current level: 0.21 (with a river post at Siaga 2+: 0.024).

### logistic · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.4635, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0962, 'Siaga': 0.7434, 'Bahaya': 0.9452}, '2021': {'Waspada': 0.1669, 'Siaga': 0.5304, 'Bahaya': 0.7978}, '2025': {'Waspada': 0.1681, 'Siaga': 0.3665, 'Bahaya': 0.8101}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.764 [0.722–0.801], difference [0.035, 0.104].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.255 / 0.548 / 0.475 | [-0.067, 0.042], [-0.023, 0.056] | 0.546 / 0.449 | [-0.068, 0.043], [-0.053, 0.03] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.044 / 0.146 / 0.741 | [-0.015, 0.049], [-0.08, 0.114] | 0.143 / 0.81 | [-0.025, 0.052], [-0.045, 0.212] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.022 / 0.081 / 0.809 | [0.014, 0.048], [-0.031, 0.134] | 0.059 / 0.87 | [-0.02, 0.035], [-0.137, 0.311] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.786 [0.72–0.84], difference [-0.012, 0.078].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.255 / 0.715 / 0.213 | [-0.082, 0.101], [-0.012, 0.04] | 0.647 / 0.183 | [-0.167, 0.04], [-0.045, 0.008] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.044 / 0.209 / 0.363 | [-0.067, 0.069], [-0.137, 0.059] | 0.294 / 0.57 | [0.008, 0.166], [0.033, 0.31] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.022 / 0.128 / 0.441 | [0.012, 0.086], [-0.09, 0.115] | 0.123 / 0.63 | [-0.019, 0.103], [-0.058, 0.427] |

Snapshots below the current level: 0.109 (with a river post at Siaga 2+: 0.017).

### logistic · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.0536, 'Siaga': 0.2494, 'Bahaya': 0.4003}, '2020': {'Waspada': 0.0945, 'Siaga': 0.4816, 'Bahaya': 0.714}, '2021': {'Waspada': 0.1671, 'Siaga': 0.675, 'Bahaya': 0.8337}, '2025': {'Waspada': 0.1777, 'Siaga': 0.697, 'Bahaya': 0.8741}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.764 [0.722–0.801], difference [0.035, 0.104].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.429 / 0.649 / 0.334 | [0.037, 0.14], [-0.162, -0.087] | 0.546 / 0.449 | [-0.068, 0.043], [-0.053, 0.03] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.057 / 0.187 / 0.727 | [0.023, 0.097], [-0.113, 0.12] | 0.143 / 0.81 | [-0.025, 0.052], [-0.045, 0.212] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.035 / 0.123 / 0.778 | [0.048, 0.097], [-0.107, 0.141] | 0.059 / 0.87 | [-0.02, 0.035], [-0.137, 0.311] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.786 [0.72–0.84], difference [-0.012, 0.078].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.429 / 0.779 / 0.138 | [-0.01, 0.155], [-0.086, -0.038] | 0.647 / 0.183 | [-0.167, 0.04], [-0.045, 0.008] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.057 / 0.34 / 0.455 | [0.058, 0.211], [-0.05, 0.167] | 0.294 / 0.57 | [0.008, 0.166], [0.033, 0.31] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.035 / 0.213 / 0.463 | [0.077, 0.186], [-0.109, 0.163] | 0.123 / 0.63 | [-0.019, 0.103], [-0.058, 0.427] |

Snapshots below the current level: 0.078 (with a river post at Siaga 2+: 0.019).

### xgb_monotone · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.5193, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.1021, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.1562, 'Siaga': None, 'Bahaya': None}, '2025': {'Waspada': 0.1555, 'Siaga': 0.4226, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.79 [0.753–0.823], difference [0.063, 0.129].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.298 / 0.608 / 0.45 | [-0.016, 0.112], [-0.051, 0.034] | 0.577 / 0.474 | [-0.042, 0.077], [-0.026, 0.06] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.046 / 0.114 / 0.549 | [-0.039, 0.01], [-0.27, -0.083] | 0.139 / 0.785 | [-0.027, 0.051], [-0.053, 0.185] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.063 / 0.935 | [-0.01, 0.035], [0.024, 0.352] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.796 [0.737–0.848], difference [-0.001, 0.088].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.298 / 0.745 / 0.19 | [-0.059, 0.14], [-0.036, 0.017] | 0.702 / 0.199 | [-0.098, 0.091], [-0.025, 0.024] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.046 / 0.119 / 0.197 | [-0.142, -0.035], [-0.285, -0.117] | 0.187 / 0.364 | [-0.082, 0.049], [-0.147, 0.082] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.081 / 0.413 | [-0.044, 0.038], [-0.209, 0.161] |

Snapshots below the current level: 0.098 (with a river post at Siaga 2+: 0.016).

### xgb_monotone · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.074, 'Siaga': 0.3472, 'Bahaya': 0.4855}, '2020': {'Waspada': 0.0867, 'Siaga': 0.4779, 'Bahaya': 0.6286}, '2021': {'Waspada': 0.1749, 'Siaga': 0.6179, 'Bahaya': 0.7605}, '2025': {'Waspada': 0.1937, 'Siaga': 0.6603, 'Bahaya': 0.802}}

**any flood**: ROC-AUC current 0.694 [0.663–0.723], learned 0.79 [0.753–0.823], difference [0.063, 0.129].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.558 / 0.458 | 0.378 / 0.717 / 0.42 | [0.099, 0.218], [-0.075, -0.002] | 0.577 / 0.474 | [-0.042, 0.077], [-0.026, 0.06] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.063 / 0.221 / 0.77 | [0.055, 0.132], [-0.055, 0.136] | 0.139 / 0.785 | [-0.027, 0.051], [-0.053, 0.185] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.03 / 0.114 / 0.83 | [0.041, 0.088], [-0.026, 0.181] | 0.063 / 0.935 | [-0.01, 0.035], [0.024, 0.352] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.752 [0.7–0.802], learned 0.796 [0.737–0.848], difference [-0.001, 0.088].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.269 / 0.706 / 0.2 | 0.378 / 0.817 / 0.165 | [0.03, 0.202], [-0.059, -0.014] | 0.702 / 0.199 | [-0.098, 0.091], [-0.025, 0.024] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.063 / 0.345 / 0.413 | [0.071, 0.205], [-0.086, 0.104] | 0.187 / 0.364 | [-0.082, 0.049], [-0.147, 0.082] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.03 / 0.2 / 0.5 | [0.067, 0.168], [-0.054, 0.189] | 0.081 / 0.413 | [-0.044, 0.038], [-0.209, 0.161] |

Snapshots below the current level: 0.068 (with a river post at Siaga 2+: 0.013).

## lag 2 · 3090 test snapshots on 1062 days (flood days 0.221, large 0.076)

### tree · precision-matched

Thresholds by test year: {'2019': {'Waspada': None, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.3636, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.215, 'Siaga': 0.4419, 'Bahaya': None}, '2025': {'Waspada': 0.2289, 'Siaga': None, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.741 [0.702–0.777], difference [0.023, 0.095].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.152 / 0.318 / 0.461 | [-0.268, -0.14], [-0.07, 0.071] | 0.521 / 0.452 | [-0.059, 0.061], [-0.058, 0.039] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.025 / 0.078 / 0.697 | [-0.081, -0.022], [-0.165, 0.103] | 0.127 / 0.664 | [-0.046, 0.042], [-0.205, 0.092] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.116 / 0.782 | [0.029, 0.098], [-0.157, 0.219] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.745 [0.691–0.794], difference [-0.036, 0.064].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.152 / 0.306 / 0.153 | [-0.449, -0.238], [-0.091, -0.002] | 0.57 / 0.17 | [-0.176, 0.019], [-0.056, 0.001] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.025 / 0.102 / 0.316 | [-0.161, -0.048], [-0.191, 0.033] | 0.213 / 0.382 | [-0.08, 0.09], [-0.15, 0.121] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.204 / 0.475 | [0.049, 0.192], [-0.154, 0.222] |

Snapshots below the current level: 0.171 (with a river post at Siaga 2+: 0.024).

### logistic · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.4665, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0878, 'Siaga': 0.6879, 'Bahaya': 0.8947}, '2021': {'Waspada': 0.1613, 'Siaga': 0.6063, 'Bahaya': 0.8125}, '2025': {'Waspada': 0.1627, 'Siaga': 0.3795, 'Bahaya': 0.8486}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.763 [0.722–0.801], difference [0.045, 0.114].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.279 / 0.581 / 0.461 | [0.004, 0.113], [-0.047, 0.036] | 0.529 / 0.471 | [-0.053, 0.062], [-0.041, 0.049] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.044 / 0.146 / 0.73 | [-0.014, 0.047], [-0.096, 0.099] | 0.143 / 0.81 | [-0.022, 0.05], [-0.049, 0.216] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.023 / 0.083 / 0.814 | [0.016, 0.052], [-0.024, 0.139] | 0.059 / 0.87 | [-0.019, 0.036], [-0.14, 0.321] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.784 [0.718–0.84], difference [0.006, 0.098].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.279 / 0.736 / 0.201 | [-0.009, 0.182], [-0.024, 0.028] | 0.643 / 0.197 | [-0.106, 0.089], [-0.031, 0.026] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.044 / 0.209 / 0.358 | [-0.066, 0.068], [-0.138, 0.054] | 0.281 / 0.545 | [0.0, 0.144], [0.016, 0.283] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.023 / 0.136 / 0.457 | [0.016, 0.098], [-0.08, 0.134] | 0.123 / 0.63 | [-0.019, 0.103], [-0.047, 0.425] |

Snapshots below the current level: 0.095 (with a river post at Siaga 2+: 0.017).

### logistic · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.0512, 'Siaga': 0.2452, 'Bahaya': 0.3861}, '2020': {'Waspada': 0.0958, 'Siaga': 0.4611, 'Bahaya': 0.7072}, '2021': {'Waspada': 0.1716, 'Siaga': 0.6466, 'Bahaya': 0.8404}, '2025': {'Waspada': 0.19, 'Siaga': 0.6855, 'Bahaya': 0.8732}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.763 [0.722–0.801], difference [0.045, 0.114].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.431 / 0.644 / 0.331 | [0.072, 0.17], [-0.17, -0.098] | 0.529 / 0.471 | [-0.053, 0.062], [-0.041, 0.049] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.059 / 0.19 / 0.714 | [0.024, 0.1], [-0.128, 0.102] | 0.143 / 0.81 | [-0.022, 0.05], [-0.049, 0.216] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.035 / 0.126 / 0.789 | [0.051, 0.102], [-0.097, 0.154] | 0.059 / 0.87 | [-0.019, 0.036], [-0.14, 0.321] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.784 [0.718–0.84], difference [0.006, 0.098].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.431 / 0.779 / 0.137 | [0.045, 0.212], [-0.086, -0.037] | 0.643 / 0.197 | [-0.106, 0.089], [-0.031, 0.026] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.059 / 0.345 / 0.445 | [0.062, 0.21], [-0.057, 0.156] | 0.281 / 0.545 | [0.0, 0.144], [0.016, 0.283] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.035 / 0.213 / 0.459 | [0.078, 0.183], [-0.118, 0.158] | 0.123 / 0.63 | [-0.019, 0.103], [-0.047, 0.425] |

Snapshots below the current level: 0.068 (with a river post at Siaga 2+: 0.018).

### xgb_monotone · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.5499, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0897, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.1513, 'Siaga': None, 'Bahaya': None}, '2025': {'Waspada': 0.1558, 'Siaga': 0.4054, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.793 [0.757–0.825], difference [0.078, 0.141].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.317 / 0.631 / 0.44 | [0.049, 0.172], [-0.069, 0.018] | 0.536 / 0.477 | [-0.04, 0.07], [-0.031, 0.057] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.046 / 0.117 / 0.563 | [-0.037, 0.014], [-0.256, -0.069] | 0.141 / 0.793 | [-0.022, 0.05], [-0.048, 0.182] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.064 / 0.957 | [-0.008, 0.035], [0.043, 0.366] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.797 [0.739–0.847], difference [0.02, 0.109].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.317 / 0.745 / 0.179 | [0.0, 0.199], [-0.047, 0.007] | 0.647 / 0.198 | [-0.098, 0.087], [-0.028, 0.025] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.046 / 0.119 / 0.197 | [-0.142, -0.035], [-0.286, -0.116] | 0.196 / 0.38 | [-0.074, 0.056], [-0.128, 0.094] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.094 / 0.478 | [-0.034, 0.05], [-0.14, 0.225] |

Snapshots below the current level: 0.087 (with a river post at Siaga 2+: 0.016).

### xgb_monotone · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.074, 'Siaga': 0.3716, 'Bahaya': 0.5082}, '2020': {'Waspada': 0.0929, 'Siaga': 0.4867, 'Bahaya': 0.6427}, '2021': {'Waspada': 0.1934, 'Siaga': 0.6155, 'Bahaya': 0.7618}, '2025': {'Waspada': 0.212, 'Siaga': 0.6686, 'Bahaya': 0.8085}}

**any flood**: ROC-AUC current 0.683 [0.653–0.713], learned 0.793 [0.757–0.825], difference [0.078, 0.141].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.521 / 0.464 | 0.366 / 0.698 / 0.422 | [0.119, 0.232], [-0.081, -0.004] | 0.536 / 0.477 | [-0.04, 0.07], [-0.031, 0.057] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.061 / 0.212 / 0.763 | [0.05, 0.12], [-0.063, 0.133] | 0.141 / 0.793 | [-0.022, 0.05], [-0.048, 0.182] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.028 / 0.107 / 0.83 | [0.035, 0.079], [-0.02, 0.174] | 0.064 / 0.957 | [-0.008, 0.035], [0.043, 0.366] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.732 [0.68–0.784], learned 0.797 [0.739–0.847], difference [0.02, 0.109].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.248 / 0.651 / 0.199 | 0.366 / 0.804 / 0.167 | [0.078, 0.235], [-0.055, -0.01] | 0.647 / 0.198 | [-0.098, 0.087], [-0.028, 0.025] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.061 / 0.34 / 0.421 | [0.07, 0.201], [-0.076, 0.114] | 0.196 / 0.38 | [-0.074, 0.056], [-0.128, 0.094] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.028 / 0.196 / 0.523 | [0.062, 0.164], [-0.025, 0.213] | 0.094 / 0.478 | [-0.034, 0.05], [-0.14, 0.225] |

Snapshots below the current level: 0.064 (with a river post at Siaga 2+: 0.013).

## lag 3 · 3090 test snapshots on 1062 days (flood days 0.221, large 0.076)

### tree · precision-matched

Thresholds by test year: {'2019': {'Waspada': None, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.1818, 'Siaga': 0.411, 'Bahaya': None}, '2021': {'Waspada': 0.2527, 'Siaga': 0.6122, 'Bahaya': None}, '2025': {'Waspada': 0.2289, 'Siaga': 0.5488, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.742 [0.702–0.777], difference [0.024, 0.093].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.153 / 0.387 / 0.558 | [-0.201, -0.083], [0.04, 0.152] | 0.561 / 0.454 | [-0.022, 0.088], [-0.05, 0.041] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.044 / 0.152 / 0.759 | [-0.016, 0.06], [-0.081, 0.142] | 0.132 / 0.692 | [-0.04, 0.044], [-0.173, 0.102] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.116 / 0.782 | [0.029, 0.098], [-0.157, 0.219] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.739 [0.676–0.796], difference [-0.043, 0.057].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.153 / 0.532 / 0.264 | [-0.23, -0.02], [0.025, 0.113] | 0.609 / 0.17 | [-0.135, 0.044], [-0.051, 0.0] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.044 / 0.247 / 0.423 | [-0.036, 0.112], [-0.093, 0.142] | 0.226 / 0.408 | [-0.066, 0.096], [-0.128, 0.138] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.204 / 0.475 | [0.049, 0.192], [-0.154, 0.222] |

Snapshots below the current level: 0.162 (with a river post at Siaga 2+: 0.023).

### logistic · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.4715, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0877, 'Siaga': 0.6692, 'Bahaya': 0.8944}, '2021': {'Waspada': 0.161, 'Siaga': 0.6661, 'Bahaya': 0.8512}, '2025': {'Waspada': 0.1664, 'Siaga': 0.5372, 'Bahaya': 0.8596}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.762 [0.72–0.801], difference [0.043, 0.112].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.274 / 0.578 / 0.466 | [-0.003, 0.1], [-0.035, 0.043] | 0.533 / 0.463 | [-0.054, 0.059], [-0.043, 0.046] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.036 / 0.129 / 0.8 | [-0.032, 0.031], [-0.023, 0.17] | 0.145 / 0.818 | [-0.023, 0.053], [-0.037, 0.219] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.022 / 0.081 / 0.809 | [0.014, 0.049], [-0.029, 0.134] | 0.059 / 0.87 | [-0.02, 0.036], [-0.137, 0.321] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.78 [0.712–0.837], difference [0.0, 0.094].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.274 / 0.745 / 0.206 | [-0.004, 0.184], [-0.014, 0.037] | 0.643 / 0.192 | [-0.117, 0.087], [-0.032, 0.025] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.036 / 0.213 / 0.455 | [-0.062, 0.075], [-0.052, 0.164] | 0.289 / 0.562 | [0.0, 0.16], [0.033, 0.304] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.022 / 0.132 / 0.456 | [0.013, 0.094], [-0.082, 0.131] | 0.123 / 0.63 | [-0.019, 0.103], [-0.052, 0.427] |

Snapshots below the current level: 0.101 (with a river post at Siaga 2+: 0.019).

### logistic · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.0582, 'Siaga': 0.249, 'Bahaya': 0.424}, '2020': {'Waspada': 0.0976, 'Siaga': 0.4616, 'Bahaya': 0.7083}, '2021': {'Waspada': 0.17, 'Siaga': 0.6656, 'Bahaya': 0.8467}, '2025': {'Waspada': 0.1863, 'Siaga': 0.6997, 'Bahaya': 0.8746}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.762 [0.72–0.801], difference [0.043, 0.112].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.417 / 0.635 / 0.337 | [0.051, 0.154], [-0.159, -0.087] | 0.533 / 0.463 | [-0.054, 0.059], [-0.043, 0.046] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.059 / 0.192 / 0.724 | [0.026, 0.103], [-0.116, 0.118] | 0.145 / 0.818 | [-0.023, 0.053], [-0.037, 0.219] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.033 / 0.119 / 0.786 | [0.046, 0.092], [-0.096, 0.146] | 0.059 / 0.87 | [-0.02, 0.036], [-0.137, 0.321] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.78 [0.712–0.837], difference [0.0, 0.094].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.417 / 0.766 / 0.14 | [0.022, 0.196], [-0.08, -0.032] | 0.643 / 0.192 | [-0.117, 0.087], [-0.032, 0.025] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.059 / 0.34 / 0.442 | [0.058, 0.211], [-0.062, 0.154] | 0.289 / 0.562 | [0.0, 0.16], [0.033, 0.304] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.033 / 0.204 / 0.466 | [0.07, 0.175], [-0.101, 0.158] | 0.123 / 0.63 | [-0.019, 0.103], [-0.052, 0.427] |

Snapshots below the current level: 0.077 (with a river post at Siaga 2+: 0.018).

### xgb_monotone · precision-matched

Thresholds by test year: {'2019': {'Waspada': 0.5441, 'Siaga': None, 'Bahaya': None}, '2020': {'Waspada': 0.0801, 'Siaga': None, 'Bahaya': None}, '2021': {'Waspada': 0.1554, 'Siaga': 0.5369, 'Bahaya': None}, '2025': {'Waspada': 0.1515, 'Siaga': 0.4363, 'Bahaya': None}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.789 [0.752–0.822], difference [0.073, 0.135].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.321 / 0.637 / 0.438 | [0.047, 0.169], [-0.064, 0.018] | 0.546 / 0.474 | [-0.04, 0.071], [-0.028, 0.06] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.057 / 0.152 / 0.588 | [-0.011, 0.059], [-0.238, -0.036] | 0.139 / 0.785 | [-0.024, 0.049], [-0.052, 0.175] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.015 / 0.051 / 0.761 | [0.0, 0.0], [0.0, 0.0] | 0.064 / 0.957 | [-0.008, 0.036], [0.046, 0.366] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.792 [0.729–0.846], difference [0.017, 0.108].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.321 / 0.762 / 0.18 | [0.01, 0.212], [-0.041, 0.01] | 0.672 / 0.201 | [-0.077, 0.109], [-0.02, 0.031] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.057 / 0.145 / 0.192 | [-0.121, 0.0], [-0.295, -0.12] | 0.191 / 0.372 | [-0.077, 0.05], [-0.133, 0.086] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.015 / 0.085 / 0.435 | [0.0, 0.0], [0.0, 0.0] | 0.089 / 0.457 | [-0.037, 0.046], [-0.169, 0.207] |

Snapshots below the current level: 0.086 (with a river post at Siaga 2+: 0.016).

### xgb_monotone · volume-matched

Thresholds by test year: {'2019': {'Waspada': 0.074, 'Siaga': 0.3777, 'Bahaya': 0.5077}, '2020': {'Waspada': 0.0933, 'Siaga': 0.4958, 'Bahaya': 0.6575}, '2021': {'Waspada': 0.1821, 'Siaga': 0.6113, 'Bahaya': 0.7728}, '2025': {'Waspada': 0.2055, 'Siaga': 0.6641, 'Bahaya': 0.8107}}

**any flood**: ROC-AUC current 0.685 [0.655–0.714], learned 0.789 [0.752–0.822], difference [0.073, 0.135].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.53 / 0.46 | 0.359 / 0.687 / 0.423 | [0.099, 0.213], [-0.075, 0.002] | 0.546 / 0.474 | [-0.04, 0.071], [-0.028, 0.06] |
| >= Siaga | 0.039 / 0.129 / 0.727 | 0.062 / 0.215 / 0.766 | [0.05, 0.126], [-0.057, 0.131] | 0.139 / 0.785 | [-0.024, 0.049], [-0.052, 0.175] |
| >= Bahaya | 0.015 / 0.051 / 0.761 | 0.028 / 0.105 / 0.837 | [0.033, 0.077], [-0.001, 0.175] | 0.064 / 0.957 | [-0.008, 0.036], [0.046, 0.366] |

**large flood (>= 5 kecamatan)**: ROC-AUC current 0.731 [0.68–0.784], learned 0.792 [0.729–0.846], difference [0.017, 0.108].

| Level | Current share / recall / precision | Learned share / recall / precision | Learned − current recall, precision (95 %) | Equal volume: learned recall / precision | Equal volume − current recall, precision (95 %) |
|---|---|---|---|---|---|
| >= Waspada | 0.255 / 0.655 / 0.196 | 0.359 / 0.804 / 0.17 | [0.07, 0.237], [-0.047, -0.001] | 0.672 / 0.201 | [-0.077, 0.109], [-0.02, 0.031] |
| >= Siaga | 0.039 / 0.204 / 0.397 | 0.062 / 0.34 / 0.417 | [0.068, 0.203], [-0.081, 0.105] | 0.191 / 0.372 | [-0.077, 0.05], [-0.133, 0.086] |
| >= Bahaya | 0.015 / 0.085 / 0.435 | 0.028 / 0.191 / 0.523 | [0.059, 0.162], [-0.021, 0.212] | 0.089 / 0.457 | [-0.037, 0.046], [-0.169, 0.207] |

Snapshots below the current level: 0.069 (with a river post at Siaga 2+: 0.013).

