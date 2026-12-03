# Per-wilayah decision layer

Generated 2026-12-03T08:09:16+00:00 by `scripts/train_wilayah_layer.py` on cuda (1000 day resamples). Test (rain lag 1): years 2019, 2020, 2021, 2025, each trained on earlier years; levels read as alarm share / recall / precision; label = a BPBD flood in the wilayah that day.

15450 wilayah-snapshots, flood in the wilayah on 0.084.

- City layer copied to every wilayah: ROC-AUC 0.781 [0.747–0.811]; Waspada 0.37/0.778/0.178 · Siaga 0.065/0.289/0.373 · Bahaya 0.032/0.176/0.46.
- Wilayah layer, served (the city's chance thresholds): ROC-AUC 0.819 [0.789–0.845] (− city [0.026, 0.05]); Waspada 0.129/0.533/0.349 · Siaga 0.019/0.15/0.676 · Bahaya 0.011/0.089/0.674.
- Wilayah layer, volume-matched thresholds (not served): Waspada 0.476/0.861/0.153 · Siaga 0.074/0.382/0.435 · Bahaya 0.037/0.243/0.555; − city Waspada recall [0.051, 0.121], precision [-0.034, -0.015] · Siaga recall [0.057, 0.126], precision [0.02, 0.103] · Bahaya recall [0.036, 0.097], precision [0.024, 0.159].
- Served wilayah − city per level: Waspada recall [-0.286, -0.205], precision [0.141, 0.199] · Siaga recall [-0.177, -0.1], precision [0.224, 0.38] · Bahaya recall [-0.119, -0.06], precision [0.124, 0.304]

| Wilayah | Flood share | City: Waspada / Siaga / Bahaya (recall, precision) | Wilayah layer (served) |
|---|---|---|---|
| Jakarta Barat | 0.091 | 0.787, 0.194 / 0.294, 0.411 / 0.181, 0.51 | 0.493, 0.323 / 0.149, 0.724 / 0.074, 0.618 |
| Jakarta Pusat | 0.016 | 0.84, 0.037 / 0.5, 0.124 / 0.42, 0.21 | 0.42, 0.304 / 0.12, 0.333 / 0.12, 0.375 |
| Jakarta Selatan | 0.117 | 0.813, 0.258 / 0.298, 0.535 / 0.163, 0.59 | 0.612, 0.399 / 0.168, 0.726 / 0.096, 0.833 |
| Jakarta Timur | 0.118 | 0.847, 0.271 / 0.333, 0.604 / 0.197, 0.72 | 0.738, 0.364 / 0.208, 0.717 / 0.128, 0.758 |
| Jakarta Utara | 0.079 | 0.598, 0.128 / 0.16, 0.193 / 0.111, 0.27 | 0.176, 0.222 / 0.045, 0.458 / 0.029, 0.389 |

Served thresholds (flood chance per level): {'1': {'PRE_ALERT': 0.20341, 'WARNING': 0.6475, 'DANGER': 0.78775}, '2': {'PRE_ALERT': 0.21523, 'WARNING': 0.65121, 'DANGER': 0.78996}, '3': {'PRE_ALERT': 0.20852, 'WARNING': 0.652, 'DANGER': 0.79609}}

Kecamatan flooded on the most days (BPBD 2013-2025):

- Jakarta Barat: Cengkareng (222), Kebon Jeruk (210), Kalideres (186)
- Jakarta Pusat: Tanah Abang (65), Kemayoran (25), Gambir (15)
- Jakarta Selatan: Pasar Minggu (308), Pancoran (211), Tebet (187)
- Jakarta Timur: Jatinegara (412), Kramat Jati (365), Makasar (171)
- Jakarta Utara: Penjaringan (307), Cilincing (150), Tanjung Priok (61)
