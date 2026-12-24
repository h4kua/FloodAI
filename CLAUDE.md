# FloodAI

FastAPI backend + React frontend. Agentic flood prediction system for Jakarta.

## Stack
- Backend: FastAPI + uvicorn, port 8080
- Frontend: React + Vite
- DB: Supabase/PostgreSQL (RPC over HTTPS via `supabase` client; psycopg2 for direct/pooled access)
- ML: XGBoost + scikit-learn 1.8.0. The daily kecamatan model (`models/daily_bundle/`,
  `realtime_native/daily_model.py`) gives the decision engine its probability when it has today's
  predictions; otherwise the monthly `realtime_native` bundle (`models/realtime_native_bundle/`) does.
  No Torch.
- LLM (non-critical path): Groq `qwen/qwen3.8-27b` primary (`DEFAULT_GROQ_MODEL` in `config/llm_config.py`,
  `GROQ_MODEL` overrides), Anthropic Claude optional — explanation and chat only. Chat prompt lives in
  `api/chat_knowledge.txt` (core rules + only the sections the question touches, ~1.5k tokens); the
  free tier allows 8k tokens/min per model, so `/api/chat` falls back to `openai/gpt-oss-20b`, waits out
  a retry-after of ≤ 3 s once, then answers 429 `ai_busy`
- Deploy: Fly.io (backend, `fly.toml`) + Vercel (frontend, `vercel.json`)

## Run
```
uvicorn api.main:app --host 0.0.0.0 --port 8080 --reload
```

## Architecture
5-stage agentic pipeline (`pipeline/flood_pipeline.py`):
Perception → Reasoning (XGBoost + OOD) → Evaluation (decision engine L0–L4) → Action → Routing.
On the live path (`/predict/realtime-native`) a learned decision layer (`realtime_native/decision_layer.py`,
authority `L3_LEARNED`) replaces the hand-written middle layers (L1.5, L1.8, L1.9, L2, L3, L3.1, L3.3, L3.7, L4)
behind the safety rules L0, L1 (Siaga 1, rapid rise) and L1.7 (BMKG severe); without its inputs the full
rule hierarchy decides, as before (`LEARNED_DECISION_ENABLED=false` forces that).
The LLM is NOT in the critical path — decisions are deterministic; the LLM only generates the
Bahasa Indonesia explanation and falls back to a static template on failure.

## Key paths
- API: `api/main.py`
- Agentic pipeline: `pipeline/flood_pipeline.py`
- Decision engine: `services/decision_engine.py` (the former `app/` package was flattened)
- Output contract / canonical enums: `core/output_contract.py`, `contracts/vocabulary.py`
- Tests: `tests/` (752, `python -m pytest tests -q`); frontend `npm test` in `frontend/` (45: flood roads, shelter ranking,
  post levels, weather per wilayah, daily model card, learned-layer status sentence, Siaga 2/1 map areas, layer reasons, set-aside posts,
  track record against news reports, chronic Siaga 2 posts not read as a warning)
- Frontend: pages Beranda / Rute Aman (was Evakuasi; file `pages/Alert.jsx`) / Riwayat / Laporan / Tentang; API base in `frontend/src/lib/api.js`;
  onboarding guide `components/OnboardingTour.jsx` (13 steps, reopened from the top-bar "?"); charts are plain SVG
  (`components/charts.jsx`, no chart library)

## Data ingestion
- Live water levels: Jakarta Satu ArcGIS FeatureServers via `services/pintu_air_fetcher.py`
  + `services/awlr_threshold_fetcher.py` (clean JSON, no browser). Refresh: `scripts/run_tma_scraper.py`.
- The legacy TMA scraping-proxy + Selenium DOM scrape (`services/data_ingestion/tma_scraper.py`)
  is intentionally DISABLED (no `TMA_PROXY_URL`); it degrades to STALE, never crashes.
- Weather/alerts: OpenWeather + BMKG.

## Known issues
- Calibration penalty deactivated (`services/decision_engine.py`). No valid field ECE exists for
  the current realtime-native bundle: 0.062 (`artifacts/reports/model_evaluation.md`) is its
  bootstrap-proxy random test split and optimistic (the 0.0183 in `training_stats.json` came from an
  ECE function that mixed quantile and equal-width bins, fixed 2026-10-24); 0.1962 (`artifacts/configurations/calibration_cache.json`,
  labels derived from the model's own ranking) and 0.3784 (`artifacts/reports/scenario_validation.json`,
  n=7) come from older model versions.
- Bundle retrained 2026-10-28 (`scripts/retrain_bundle.py`) with the leak-free
  `kecamatan_historical_flood_freq` (per row, events from earlier years only; inference uses
  years before the snapshot's year), now from BPBD events counted once per RW-date (the workbooks
  list one row per RT; 4,667 events 2020–Mar 2026, was 7,301). Test AUC 0.899 / recall 0.875 /
  precision 0.282 / threshold 0.126. Previous bundles stay in git history (5919525 and earlier).
  Changing `data/bundled/kelurahan_flood_history.json` changes a model input: retrain after rebuilding it.
- The split is still a RANDOM stratified 68/12/20 (train 1990 / val 352 / test 586, 56 test
  positives): the chronological validation slice (May 2023–Jan 2024) has 0 positives, so training
  falls back to random (the report now says so). Test rows are spread over 2020–2024, so the
  metrics above are optimistic. By-year estimate (train 2020–2022, val 2023, test 2024 with 22
  positives): AUC 0.83 [0.75–0.89], PR-AUC 0.12 (no-skill 0.04), ECE 0.17. Run
  `python scripts/evaluate_model.py` for the current figures with 95 % bootstrap CIs.
  Training flood labels shrink sharply over time (117/78/54/11/22, 2020–2024), but BPBD records do not
  (267/147/213/113/155): the drop comes from the label source (see the label gap below).
- No observed row-level flood labels for evaluation: `realtime_feature_history.csv` has no label
  column; `calibration_labeled.csv` labels are synthetic.
- Live history: until 2026-11-05 the server kept only `realtime_snapshot_store` id `latest` (the history
  writers need `DB_*` secrets that Fly lacks). Each refresh now also upserts a compact
  `history:<fetched_at_utc>` row there (~7 KB stored; measured 3 Dec 2026: DB 62 MB, history 18 MB for 28 days, so
  ~20 MB a month and the free 500 MB lasts ~19 months; not pruned, it is the thesis validation data; the monthly task reports it).
  Older history is only the local `realtime_feature_history.csv`: 1,192 rows on six days (24–26 Apr,
  9–10 May, 16 May 2026), none on the May 2026 BPBD flood days. `FEATURE_HISTORY_DB_ENABLED=false` on Fly,
  so the model's lag features still start empty (as before).
- Hourly rain (2026-11-05, `scripts/hourly_rain_experiment.py`, kecamatan-days 2020–Sep 2025 vs BPBD dates):
  the wettest-hour features add nothing over daily totals, with ERA5 or with GPM IMERG (95 % CIs
  include 0). The rain SOURCE matters: on the same rows IMERG beats ERA5 (`scripts/rain_source_comparison.py`;
  test 2023–Sep 2025 PR-AUC 0.09 → 0.17, ROC-AUC 0.80 → 0.83–0.84, CIs exclude 0 in 3 of 4 runs).
  On 1 Jan 2020 ERA5 gives 31 mm, IMERG 101 mm (Halim gauge 377 mm). IMERG comes from
  `scripts/fetch_imerg_history.py` (Giovanni time-series API, `EARTHDATA_TOKEN` in .env; the Earthdata
  account must approve "NASA GESDISC DATA ARCHIVE"), cached in data/raw/imerg/. IMERG Final lags ~3.5
  months (V07B ends 2025-09-30); serving would need IMERG Early (~4 h latency).
- IMERG candidate (2026-11-05, `scripts/train_imerg_candidate.py`, `artifacts/reports/imerg_candidate.md`): the
  served pipeline retrained by year with the cleaned dataset's two rain columns swapped for IMERG. On the
  dataset label IMERG is worse (AUC 0.71 vs 0.83; the dataset's max_rainfall correlates only 0.39 with
  IMERG, so that label likely follows the dataset's own rain). On BPBD labels IMERG without the proxy
  features is the best point estimate (AUC 0.787 vs 0.760, PR-AUC 0.61 vs 0.56; at the served Danger rule
  recall 0.59 / precision 0.50 / 182 alarms vs 0.51 / 0.53 / 149) but the paired 95 % CIs include 0.
  The served bundle stays.
- 2026 flood events: `data/processed/bpbd_updates_2026.csv` holds BPBD flooded-RT figures per kelurahan
  quoted by news (1–25 May 2026 only); bpbd.jakarta.go.id posted no genangan updates 24 Apr–5 Nov 2026.
- AUC 0.9452 belongs to the legacy Jakarta model (`flood_model_jakarta.pkl`, random 80:20 split).
  Its endpoint `/predict/realtime` was retired 2026-10-24 (410 Gone); the UI uses `/predict/realtime-native`.
- BNPB district mapping: kelurahan map through their kecamatan's official kota (`bnpb_context.kota_of_kecamatan`), plus
  `data/bundled/kelurahan_kota.json` (`scripts/build_kelurahan_kota.py`, 281 names from BPBD events 2013-2025, spelling
  variants included); only the placeholder "0" is left. InaRISK falls back to bundled static JSON.
- Model experiment 2026-10-27 (by year, test 2024): 609 variants; logistic regression without the proxy
  features ranked floods better (PR-AUC 0.27 vs 0.10) but no variant beat the served model's precision at
  ~86 % recall. The XGBoost candidate without proxies + Platt on the latest year (`scripts/train_candidate.py`,
  `artifacts/reports/candidate_comparison.md`) is worse: AUC 0.796 vs 0.826 after the 2026-10-28 event-count
  fix (was 0.733 vs 0.812). The served bundle stays.
- Label gap (2026-10-28, `scripts/precision_experiments.py`): the training `banjir` label covers only
  276 of the 895 kecamatan-months with a BPBD flood (2020–2024); against BPBD records the by-year
  model's 2024 precision is 0.53, not 0.13. A BPBD-labelled model (by year AUC 0.76, PR-AUC 0.50,
  no-skill 0.26) was built as a bundle (`scripts/train_bpbd_candidate.py`) and rejected: its thresholds put
  57 % of 2024 kecamatan-months at Bahaya and it is not more precise at equal alarm volume. Daily rainfall alone does not predict flood days
  (`scripts/daily_flood_experiment.py`). BPBD per-kelurahan events exist from 2013 (`events_clean.csv`);
  training stops at 2020–2024 only because the features do.
- Fly stopped/suspended both machines despite `min_machines_running = 1`, halting the 15-minute
  scheduler. `fly.toml` has `auto_stop_machines = 'off'` (live since 2026-10-27) and the app runs one
  machine (`6837171a569698`, region `sin`); the GitHub backup cron (`refresh-snapshot.yml`, disabled by hand after 1,106 failed runs up to
  Aug 2026) now only pings `/readyz` to wake the machine when the secrets are missing; re-enable it in GitHub Actions. A forced
  refresh still needs repo secrets `REFRESH_URL` + `INTERNAL_SECRET` and `INTERNAL_SECRET` on Fly (none set on 3 Dec 2026).
- Groq free tier: 8k tokens/min per model, so roughly 4–8 chat questions a minute across all users;
  heavier use needs a paid tier.

- Thesis experiments (2026-11-10, `scripts/thesis_experiments.py`, GPU, `artifacts/reports/thesis_experiments.md`):
  a daily kecamatan model of our own on BPBD flood dates + IMERG rain (train 2020-2021, validate 2022, test 2023 to
  Sep 2025, test prevalence 0.024). Tuned XGBoost test ROC-AUC 0.839 [0.819-0.857], PR-AUC 0.162 vs rain-that-day
  0.743 / 0.082 (paired CIs exclude 0); logistic regression and random forest are as good (CIs include 0); place and
  season lift AUC 0.72 -> 0.83, the model family does not. At equal alarm volume it catches 32 % of floods vs 22 % for a
  rain threshold. Rules vs model vs hybrid on real 2025 DSDA daily water levels (`data/raw/tinggi-muka-air-...xls`, 19
  posts, every day of 2025): hybrid catches more flood days than rules alone (>= Alert recall 0.32 -> 0.45, CI of the
  difference [0.075, 0.186]) at lower precision (0.84 -> 0.64). Drivers from the literature (`scripts/fetch_flood_drivers.py`,
  `scripts/driver_ablation.py`: ERA5-Land soil moisture, MJO OMI, ENSO ONI, northerly wind, spring tide) add nothing
  same-day beyond rain; day ahead (no same-day rain) they lift ROC-AUC 0.78 -> 0.80 (CI [0.001, 0.041]) but not on 2022.
  Nothing is served yet.
- `data/bundled/awlr_stations.json` (AWLR FeatureServer) holds Siaga limits on another scale for several posts
  (Manggarai Siaga 1 250 cm vs 950 cm in the live DSDA feed; Depok has Katulampa's 80/150/200). The live app reads the
  feed's own limits and is not affected; experiments use `data/bundled/dsda_siaga_limits_2026-11-10.json`. In the 2025 file,
  Marina (Laut/Kali), Ancol Flushing and PA. Hek sit at Siaga 3+ on more than half of the days.

- More data and longer tests (2026-11-11). IMERG now 2013 onward (`fetch_imerg_history.py --history`), so BPBD dated
  events 2013-2019 (`events_clean.csv`) train the daily model; `scripts/long_experiments.py` tests every year 2016-2025 on
  models trained on earlier years only: XGBoost F4 ROC-AUC 0.841 [0.822-0.858] pooled 2016-2022 and 0.869 on 2023-Sep 2025
  (rain alone 0.75 / 0.74); XGBoost beats logistic (+0.008-0.053); hourly intensity and the literature drivers add nothing.
  DSDA water levels 2016-2021 from Satu Data Jakarta (`scripts/fetch_satudata_tma.py`, 2.2 M readings with the official
  status_siaga; the 2020 dataset also holds Aug-Dec 2021; 2016-2017 are patchy) -> `scripts/dsda_history.py` ->
  `data/processed/dsda_tma_daily_2016_2020.csv`. `scripts/water_level_experiments.py`: city water features lift the
  kecamatan model on 2019-2021 (ROC-AUC 0.778 -> 0.810, PR-AUC 0.078 -> 0.131, CIs exclude 0). Rules on every river post
  warn on 94 % of days: P.A. Hek, Jembatan Merah and Istiqlal sit at Siaga 3+ on 58-94 % of days (gate-operated); without
  them the rules warn on 47 %. A depth-3 learned decision layer + Siaga-1 safety rule matches the informative-post hybrid at
  Watch/Alert and catches more large floods at Danger (recall 0.71 vs 0.58, CI [0.026, 0.242]); at equal warning days no
  approach ranks days significantly better than the official statuses. PetaBencana: flooded-area archive is open but ends
  Oct 2022 with no public area map; the reports archive needs a key (`scripts/fetch_petabencana_reports.py`, PETABENCANA_API_KEY
  in .env, request at info@petabencana.id).

- Daily model candidate (2026-11-12, `scripts/daily_model_candidate.py`, `artifacts/reports/daily_model_candidate.md`):
  XGBoost F4 out of sample per year, isotonic map fitted on earlier years only: ECE 0.169 -> 0.0055 (2017-2025, every
  year 0.005-0.019), Brier 0.094 -> 0.021; alarm-budget thresholds Waspada 0.051 / Siaga 0.092 / Bahaya 0.141.
  Bundle (not served, gitignored folder) `models/candidates/daily_f4/` with model_card.json. City-wide water features are
  enough: per-post status + location adds nothing (`scripts/local_water_experiment.py`). IMERG Early (and Late) answer
  from Giovanni about a day behind (`GPM_3IMERGHHE_07_precipitation`), so live serving is possible. Chapter 5 draft:
  https://claude.ai/artifact/Nwsqz6vKWR8t975ETZHQPx

- News-derived flood days (2026-11-12, `scripts/fetch_news_flood_days.py` -> `data/processed/news_flood_reports_*.csv`,
  `scripts/news_label_experiment.py`, `artifacts/reports/news_label_experiment.md`): detik.com reports quoting BPBD,
  mapped to the 42 kecamatan (noisy: some articles are about other cities, so only days inside a BPBD-flooded
  kecamatan-month are kept). They add 320 flood kecamatan-days to 2023-Sep 2025 (990 -> 1310); training on them changes
  nothing (ROC-AUC 0.869 vs 0.865, CIs overlap). Nothing served; the raw cache (data/raw/news/) is not committed.

- 2026 news (2026-11-25, `fetch_news_flood_days.py --start 2026-01 --end 2026-11 --out data/processed/news_flood_reports_2026.csv`):
  276 candidate detik.com reports, 195 mapped to a model kecamatan; other cities slipped in (Kendari, Padang), so
  `news_flood_reports_2026_clean.csv` keeps titles naming Jakarta or a Jakarta place (conservative: some real reports such as
  Kelapa Gading and Daan Mogot titles were dropped). 34 flood days, Jan 15 / Feb 5 / Mar 5 / Apr 3 / May 6, none Jun-Nov (nothing
  reported 1-25 Nov either). Largest: 22 Jan (132 RT), 8 Mar (148 RT), 5 May (80 RT). Not used for training (the 2023-2025 test
  of the same idea changed nothing).
  Out-of-time test (`scripts/news_2026_retrospective.py`, `artifacts/reports/news_2026_retrospective.md`: every 2026 day replayed
  through the served daily model, lag 1, no water inputs; positives only, so ranking not precision): city ROC-AUC 0.844 [0.792,
  0.889] (same as the by-year 0.84), but the plain 7-day city rain total scores 0.821 and the difference [-0.017, 0.064]
  includes 0; at the same 77 alarm days (24 % of days) both catch exactly the same 62 % of flood days and 82 % of the 11 large
  ones. The model raises Waspada on 26 of 31 January and 26 of 28 February days. Misses include the two largest: 8 Mar (22
  kecamatan, 148 RT, chance 9 %, 7-day rain 91 mm) and 29 Jan (21 kecamatan, 9 %): rain-driven flooding is caught, floods
  without a rain signal (upstream "kiriman", tide) are not; the river-post layer might catch some, but there are no DSDA posts
  before Apr 2026 to replay. Within a flood day the reported kecamatan sit at only the 0.70 mean percentile of 42 (0.5 =
  random): the model finds the day better than the place.
- Large flood days (2026-11-17, `scripts/large_flood_experiment.py`, `artifacts/reports/large_flood_experiment.md`): can the
  live daily model (lag 1/2) justify Siaga on days with BPBD floods in >= 5 kecamatan (6.8 % of days 2016-2022)? It ranks
  them better than "any flood" (lag 1 ROC-AUC 0.74 vs 0.70; 2023-2025 0.80) but is not precise enough: at 2 alarm days a
  month, lag 1, 26 % of alarm days are large floods (2016-2022; 32 % in 2023-2025) and half have no flood at all. Sum of
  kecamatan probabilities = max (CIs include 0); a city model trained on the large label is worse. For comparison the
  informative-post water rules at Alert: any-flood precision 0.70. Siaga/Bahaya stay with the water-level rules; the
  model stays capped at Waspada.

- Decision-layer experiments (2026-11-17, `scripts/decision_layer_experiments.py`, `artifacts/reports/decision_layer_experiments.md`;
  lag 1, test 2019-2021 + 2025, nothing served). (1) Today's rain so far (IMERG half-hours that started by H-5 h) + the hour:
  ROC-AUC 0.786 vs 0.775 (CI of the difference [-0.01, 0.033]) but Siaga recall 0.174 -> 0.22 ([0.006, 0.085]) and Bahaya
  0.082 -> 0.117 ([0.01, 0.064]) at higher precision (0.74 -> 0.76, 0.77 -> 0.84), and fewer Waspada (44 % -> 36 % of
  snapshots, precision 0.38 -> 0.43). (2) One status per wilayah: a layer with the wilayah's highest kecamatan chance and its
  own river posts beats the city level copied to every wilayah: ROC-AUC 0.803 vs 0.762 ([0.026, 0.057]); Siaga recall +0.04-0.12
  and precision +0.05-0.14, Bahaya both better; more Waspada. (3) Ablation: the daily model matters most (ROC-AUC -0.02 to
  -0.05 without it), upstream posts a little, yesterday's posts not significantly; the served chance runs low in the 10-40 %
  range (mean 0.14 -> 0.27 observed; ECE 0.075, 0.17-0.18 in 2020 and 2025). (5) Lead time, 46 flood days 2020-2021 with BPBD
  + news (first report ~12:00 WIB median): Waspada before the first report on 85 % (learned, median 16.7 h) vs 83 % (rules,
  13.1 h); Siaga 30 % vs 22 % (CI [-0.022, 0.217]). Snapshot spacing is 5-7 h, so leads are coarse.
- Live validation (`scripts/live_validation.py`, `artifacts/reports/live_validation.md`): replays the 15-minute history rows
  through the served code and compares each day's highest level with news-reported floods
  (`fetch_news_flood_days.py --start 2026-11 --end <month> --out data/processed/news_flood_reports_2026.csv`). 5-17 Nov 2026:
  no flood reported; Waspada on 7 days (learned) and 7 (rules), not the same days. Re-run monthly through the season.

- Low ground from DEMNAS (2026-11-30, `scripts/build_low_ground.py`, `artifacts/reports/low_ground.md`): simplified HAND (height
  above the nearest OSM river/canal), raw elevation and local hollows (TPI 0.3-2 km) checked against BPBD's 154 flood-prone
  points and kelurahan flood days 2013-2025. Points sit at the 0.43-0.51 mean percentile (0.5 = random) and every measure
  ranks kelurahan the wrong way (Spearman -0.13 to -0.39): DEMNAS carries buildings in the city, the low north is pumped
  polder, and recorded floods sit in the river valleys (Kampung Melayu comes out 14 m above its river). Not served.

## Release
- v1.0 (2026-12-03): final thesis product, see `RELEASE_NOTES.md`. Freeze: no new experiments or features,
  only bug fixes; the monthly validation task keeps running.

## Resolved
- 2026-12-17 (branch `feat/zh-bilingual-ui`, local commit, not pushed or deployed): 中文 + English mode for the course's
  user manual (the lecturer asks for a UI like "登录 login"). The language button now cycles ID -> EN -> 中文; in 中文 mode
  the app runs in English and `lib/zhOverlay.js` puts the Chinese in front of every English text it knows ("首页 Home"),
  from `lib/zhDictionary.js` (662 entries; `{1}` = any text, `{#1}` = a number). Unknown texts (post names, AI answers,
  backend sentences) stay English. Leaving 中文 reloads the page. Test: `lib/zhOverlay.test.js`.
- 2026-12-16 (348d258, deployed Fly + Vercel): the home map showed only part of the posts. `stations_summary` was cut to
  the 20 highest Siaga ratios (31 scored posts, so the 11 calmest never reached the map), `_valid_jakarta_lat` dropped
  Katulampa/Cibalok (-6.63/-6.65, bound was -6.6, now -6.75), and the map sat at zoom 12 in the DKI box at 58vh (coast and
  Depok cut off). `FloodMap` now fits Jakarta plus posts north of -6.45 (legend padding on wide maps), lets the view pan
  to every post, and is `clamp(420px, min(74vh, 125vw), 860px)` tall. After a deploy the first minute serves the image's
  bundled `data/clean/realtime_snapshot.json` (29 Oct, 18 posts) until the startup refresh runs.
- 2026-12-14 (v1.0.5, branch `fix/v1.0.5-track-record`, local commit, not pushed): news through 13 Dec. Floods 1, 2 and
  13 Dec (32 RT, Petogogan/Pondok Labu, Kali Krukut + Kali Anak Cideng). 13 Dec: Sangat tinggi from 14:28 WIB via the
  Siaga-1 rule on "Rumah Pompa Atma Jaya" and "Rumah Pompa Kemang-2" (both on Kali Krukut, at Siaga 1 only that day in
  29 Nov-13 Dec); BPBD: water rising in Pondok Labu from 13:50 (`ONSET`), first news 16:40. "Rumah Pompa" posts are NOT
  pump stations for `_is_pump_station` (only names starting "Pompa"): filtering them turned 13 Dec into Sedang in the
  replay, so they stay (test). Sangat tinggi on 5-11 Dec without a news report all came from Jembatan Kali Krukut: Siaga 1
  (107 cm) on 5 days, the fast-rise rule on 7 and 9 Dec (daily peaks 103-144 cm; it read only 96 cm on 13 Dec): not changed (freeze, two weeks of data). `build_flood_reports.py`
  drops "titik rawan"/"rawan banjir" titles (7 Dec article about flood-prone spots). Decision rows keep `siaga1` (non-chronic
  posts at Siaga 1). Beranda Rendah sentence counts every Siaga 3 post (was "1 dari 20" beside a card saying 3).
  `floodReports.json` rebuilt 14 Dec morning, so checked through 12 Dec: rebuild after 12:00 WIB to include 13 Dec.
  Riwayat copy pass the same day (asked for: residents did not follow it): one count per kind of day in the summary,
  "Apakah situs ini benar?" for the track record, day detail as "Status tertinggi: X, mulai pukul ..., selama ...", a
  "Penyebabnya:" sentence, a plainer chart note, Bogor named as upstream. Phone day tiles: R/S/T/ST (Sedang and Sangat
  tinggi were both "S"). Flood days now name their areas (`areas` in floodReports.json): BPBD's kelurahan list where an
  article quotes it (`AREAS`, by hand: 24 Nov, 1, 2, 13 Dec), else places the titles name (river/post names cut first;
  "Muara Angke" before kelurahan Angke). Riwayat: "13 Des, banjir di Petogogan, Cipete Utara dan 3 daerah lain: ..." and
  "Daerah yang terdampak: ... (menurut BPBD)" / "(disebut di judul berita; bisa ada daerah lain)".
- 2026-12-07 (local commit, not pushed): frontend copy pass for residents. Plain words in both languages (no
  "waterlogging", no "Alert 1/2/3": posts say Siaga 1/2/3 in English too; no dashes or arrows in UI text), unused
  translation keys removed (`lib/translations.js`), the safety rules on Tentang written as sentences, the offline chat
  (`lib/floodAgent.js`) describes the current pages. Bug: on a Rendah status the Beranda counted a chronic post at Siaga 2
  as "mendekati batas siaga"; `buildStatusDesc` now says such posts are often high and do not raise the status (test
  added). Phone weather cards on the map 11 -> 12 px. Backend texts (`risk_interpretation`, Telegram) not changed.
- 2026-12-06 (v1.0.4, local commit, not pushed): (1) Host header: `TrustedHostMiddleware` had `allowed_hosts=["*"]` since
  the May refactor (`ALLOWED_HOSTS` was read nowhere). `api/main._allowed_hosts`: `ALLOWED_HOSTS` (comma list) wins; on Fly
  the default is `<FLY_APP_NAME>.fly.dev` + localhost + 127.0.0.1, so another Host gets 400; locally `*` (the local `.env`
  sets `ALLOWED_HOSTS`, which load_dotenv fills in when the shell leaves it unset). `/healthz` and `/health` skip the check
  (`_HealthExemptTrustedHost`: Fly's checker calls the machine by its private address). Rollback without a deploy:
  `flyctl secrets set ALLOWED_HOSTS=*`. (2) CI also runs every Monday 01:00 UTC, so pip-audit / npm audit catch new
  advisories without a push. (3) `scripts/backup_snapshot_store.py`: the whole `realtime_snapshot_store` (history, decision,
  latest, daily_state) to `data/raw/backup/snapshot_store_YYYY-MM.jsonl.gz` (gitignored), finished months kept, the
  current month fetched again; 6 Dec: 6,100 rows, 6.4 MB (Nov) + 0.9 MB (Dec). The monthly task runs it (step 6).
- 2026-12-06 (branch `fix/audit-hardening`, pushed and deployed up to 6cff344): audit. (1) Security: CORS allow-list
  (`RawCORSMiddleware`, `CORS_ORIGINS`), no `/docs` or `/metrics` on Fly without `API_DOCS_ENABLED` / `INTERNAL_SECRET`,
  constant-time key checks, CSP and other headers in `frontend/vercel.json` (the root `vercel.json` is ignored by Vercel).
  (2) BNPB kelurahan mapping (above). (3) `scripts/evaluate_status_levels.py` -> `artifacts/reports/status_evaluation.md`:
  served city status vs TMA rules vs persistence, out of time (test 2019-2021 + 2025, lag 1); isotonic on the year before
  lowers ECE 0.099 -> 0.049 but ROC-AUC 0.724 -> 0.689 and is worse in 2021, so the layer stays uncalibrated (ECE 0.08).
  (4) Fail-safe (`tests/test_live_failsafe.py`): a failed source arrives as {} or [] and counted as present, so an empty
  feed or data > 60 min old gave Rendah; `domain.decide` now turns such a SAFE into UNKNOWN (`STALE_FOR_SAFE_MIN`, page
  `STALE_STATUS_MIN` 60). The scheduler no longer stores an all-empty snapshot; a failed Supabase save or Telegram
  state read no longer stops the decision and its alert; a non-numeric level is set aside instead of crashing.
  Live 6 Nov-6 Dec: 19 of 2,918 snapshots had an empty post feed, 17 an empty weather block.
  Follow-ups the same day (pushed and deployed, d571161): (5) a failed BMKG fetch is `bmkg_alerts: null` (missing, lowers
  completeness), an empty list stays "no alert". (6) `kelurahan_flood_history.json` files each kelurahan under its
  kecamatan's kota (`scripts/build_kelurahan_flood_history.py`; BPBD filed whole South Jakarta kecamatan such as Tebet
  under Barat; 32 kelurahan moved; event counts and kecamatan frequencies unchanged, so no retrain). (7) Learned layer:
  Manggarai / upstream posts missing now take yesterday's value instead of 0 (`decision_layer.city_features`), and a kota
  with no post reporting takes `local_d1`; the wilayah Siaga 1 rule reads only posts reporting now. Live 6 Nov-6 Dec this
  only happened in the 19 empty-feed snapshots (Kaliduri missing in 2,696, Karet 1,214; w_max/w_frac use the posts
  present). (8) Calibration retried on the leave-one-year-out scores of all earlier years (the thresholds' data): Platt
  ROC-AUC 0.652 (2019's map came from 2016-2018 scores with AUC 0.47, slope -0.11), isotonic ECE 0.085; served Brier 0.145
  is still the best, so the layer stays uncalibrated. (9) INA219 does not occur in the repo. (10) Dependencies vs OSV.dev
  (pip-audit's database; uvx was blocked here): 18 of 142 packages have advisories, `artifacts/reports/dependency_audit.md`.
  Live path: starlette 0.52.1, certifi, urllib3, anyio, cryptography, and Pillow + python-multipart (`/reports` is on by
  default; only SOS/family need `COMMUNITY_API_ENABLED`). Upgraded anyio 4.16.0, certifi 2026.11.20, cryptography 51.0.1,
  requests 2.34.2, urllib3 2.8.0 (+ typing_extensions 4.16.0): 191 vulnerabilities in 18 packages -> 175 in 13.
  (11, v1.0.3, local commit, not pushed) `requirements.txt` = the 85 runtime packages the Dockerfile installs;
  `requirements-dev.txt` (`-r requirements.txt` + 62) for scripts/tests/CI. FastAPI 0.165.2 + Starlette 1.10.0 (+
  prometheus-fastapi-instrumentator 8.1.0; included routers are `_IncludedRouter`, so tests read `app.openapi()["paths"]`),
  Pillow 13.0.0, python-multipart 0.0.34, PyJWT 2.15.0, filelock 4.3.0, multidict 6.9.1, h2 4.4.1, hpack 4.2.0, fsspec
  2026.6.0; dev: tornado 6.6.1, soupsieve 4.0.0, setuptools 84.1.0, dnspython 2.9.2. `uvx pip-audit -r requirements.txt`:
  "No known vulnerabilities found" (requirements-dev.txt too). CI runs it plus `npm audit --omit=dev`. `refresh-snapshot.yml` adds a watchdog step
  (fails when `snapshot_fetched_at` > 60 min or `daily_model_last_refresh.at` > 90 min old; the workflow is still disabled
  in GitHub until re-enabled). `INTERNAL_SECRET` generated into `.env`, staged on Fly (applies at the next deploy); GitHub
  repo secrets `INTERNAL_SECRET` + `REFRESH_URL` still to set (gh not logged in here). Thesis rev 423: persistence baseline,
  calibration retry, five audit rows in the failures table.
- 2026-12-06 (v1.0.2): a Tinggi flash after WIB midnight (00:07 on 4 and 5 Dec, layer L3_ML; 5 Dec 00:22 held at Tinggi).
  `daily_model.current()` serves only a state dated today, so from 00:00 WIB until the next 30-minute refresh the
  status came from the monthly fallback. `_scheduled_refresh` now runs `daily_model.refresh` first when
  `daily_model.day_changed(fetched_at)`, and a cron job refreshes the daily model at 17:00:10 UTC. Riwayat rows of 4-5 Dec
  keep what was shown. Also seen 5 Dec: Jembatan Kali Krukut 52 -> 106 cm 20:18-20:48 WIB, peak 134 cm at 22:03 (Siaga 1
  107), slow fall: Sangat tinggi from 20:48 via L1_SIAGA; a smooth hydrograph like 1 Dec. News fetched 6 Dec 19:54 WIB
  (`floodReports.json` through 5 Dec): no flood reported 3-5 Dec, so 5 Dec is a high day without a report.
  Same day: Riwayat marks 4 Dec as a known issue (its only Tinggi was the 00:07 L3_ML flash); a day whose top rows are all
  L3_ML gets the fallback sentence, not the safety-rule one (`summariseDay` `fallback`). `build_flood_reports.checked_through`:
  news fetched before 12:00 WIB counts only through two days before (the 6 Dec 02:35 fetch had nothing yet on 5 Dec evening).
  News 3-4 Dec: no flood reported.
- 2026-12-04: "Rekam jejak" on Riwayat (asked for: the model against outside information, not internal metrics). The
  site's live status per day against detik.com flood reports quoting BPBD (`scripts/build_flood_reports.py` ->
  `frontend/src/data/floodReports.json`, `lib/trackRecord.js`): flood days, the site's level and how long before the first
  report it was shown; a blue dot on the calendar tile; the picked day links its articles. A day in `KNOWN_ISSUES` is not
  judged; a flood still reported from the day before gets no lead time; days after `through` (the day before the news was
  fetched) are "not checked yet". `fetch_news_flood_days.py` now saves each report's time (WIB) and re-fetches a search page
  saved before its month was over: the 3 Dec run had reused the November pages of 25 Nov, so 26-30 Nov were never checked.
  The refetch found a flood on 24 Nov (3 RT in Cibubur/Pekayon, Kali Cipinang, BPBD, 20:37 WIB; the layer's own Sangat tinggi
  came at 22:19, after it) and a tidal flood at Muara Angke on 27 Nov (gate-error day); 20 Nov was a celebrity story
  (hot.detik.com, now dropped). 12 Nov (Katulampa 2 read 540 cm) added to `KNOWN_ISSUES`. 30 days to 3 Dec: 4 flood days,
  2 not judged, 1 Dec Sangat tinggi 4.7 h before the first report (3.8 h before Kali Krukut
  overflowed at 20:00, the time BPBD gives; residents say the water came in the afternoon, no time; articles rarely say when a
  flood began, `ONSET` in `build_flood_reports.py` holds those read by hand and the lead is measured against it, thesis rev 419),
  2 Dec the same flood going on; of 9 high days 2 had a
  report and 7 were fixed system errors. New months show only after the two scripts run and the frontend is redeployed.
  Follow-up the same night (v1.0.1): `build_flood_reports.py` also skips kelurahan named like ordinary words (Tengah, Gunung,
  Karet; "Anomali Banjir di Tengah Kemarau", 19 Jul, was about Sumatra). `scripts/live_validation.py` now takes its flood days
  from `floodReports.json` (same filter as the site). Rerun 5 Nov-3 Dec: flood days 24 Nov, 27 Nov, 1 and 2 Dec; replay
  Bahaya on 24 Nov, 1 and 2 Dec, Waspada on 27 Nov (tidal, no rain or river signal); the one Bahaya without a report is 3 Dec
  (the replay's overstated Waduk Kaja Ciracas rise). The monthly task now fetches `--start 2026-01` into
  `news_flood_reports_2026.csv` and rebuilds `floodReports.json`. Thesis rev 416: 24 Nov is a late Sangat tinggi, not a false
  one; 27 Nov rob; a "Track record against outside reports" paragraph in 5.8. `RELEASE_NOTES.md` has v1.0.1.
- 2026-12-03 (v1.0 check): Riwayat named a pump ("Siaga 1 di ... RW 01 Semanan") as a cause on 1 Dec: `history_service._bands_of`
  skipped only posts without limits, and Pompa RW 01 Semanan has DSDA limits; pumps are now skipped by name (`_is_pump_station`).
  Leaving Beranda with a map popup open threw `setMaxBounds` on the removed map (`PopupKeeper`, now guarded). Tentang and
  Riwayat still showed the layer's figures from before the 5.5 h retrain (0.786, Tinggi 76 % / 22 %, Sangat tinggi 84 %,
  threshold 80 %): now 0.789, 77 % / 23 %, 83 %, 79 % (Riwayat reads `LEVEL_FROM` = the bundle's lag-1 thresholds), as in
  the thesis (rev 409). Vite's dev proxy lacked `/history`. README rewritten for v1.0; `context.md` (now `docs/history/context.md`) marked historical.
- 2026-12-03 (night, later): Siaga-2 floor tested, NOT served (`scripts/siaga2_floor_experiment.py`,
  `artifacts/reports/siaga2_floor_experiment.md`; asked after Waduk Kaja Ciracas reached Siaga 2 on 3 Dec at Sedang). Rule: a river
  post at Siaga 2 -> city at least Tinggi. Archive lag 1 (2019-2021 + 2025): 44 of 3,090 snapshots raised (flood that day 55 %,
  large 23 %); Tinggi recall 0.228 -> 0.264 (CI [0.022, 0.050]), precision 0.772 -> 0.732 ([-0.079, -0.007]); flood days with Tinggi
  0.35 -> 0.42 at day precision 0.73 -> 0.69. Live 5 Nov-3 Dec (every post): Tinggi+ snapshots 0.7 % -> 2.4 %, no day's highest level
  changes. `live_validation` with `--labels data/processed/news_flood_reports_2026_11_12.csv` (detik 1-2 Dec, Cilandak/Jagakarsa/Pasar
  Minggu): both flood days Bahaya (learned + safety rules), rules on the 14 posts miss both; Bahaya days 24 Nov, 1, 2, 3 Dec.
- 2026-12-03 (late): (1) a restart no longer serves the monthly model first: each daily-model refresh also upserts its state to
  `realtime_snapshot_store` id `daily_state`, and `api/main._startup_jobs` restores today's copy (`daily_model.restore`)
  before the cold refresh. (2) `scripts/live_validation.py` (and `backfill_decision_log.py`) now apply the live post rules
  L1/L1.6 to EVERY post (`inference.safety_floor`, the same `analyze_hydrology` call as the engine), not only the 14 archive
  posts: 1-2 Dec now replay Bahaya (Jembatan Kali Krukut, Waduk Kaja Ciracas, Posko SDA Palmerah), as the site showed. History
  rows keep `tinggi_air_sebelumnya` from now on; older rows get it from the row before (`with_previous`), which can overstate a
  rise (DSDA reads every ~10 min, rows are 15 min apart): 3 Dec 20:10 WIB Waduk Kaja Ciracas 83 -> 97 cm (Siaga 2) replays
  Bahaya, the site said Sedang. The replay's flood labels end with the news fetched (Nov), so 1 Dec shows no report yet.
  (3) `awlr_stations.json` marks the 10 posts whose AWLR Siaga limits differ from the DSDA feed (`dsda_live`, `_meta.siaga_note`).
  (4) `openpyxl` + `et-xmlfile` pinned in requirements.txt; the local `.env` GROQ_MODEL line is commented out. Upstream
  posts (Katulampa -6.63, Cibalok -6.65) lie outside the map's Jakarta bounds, so a set-aside Cibalok has no marker, like
  Katulampa when normal.
- 2026-12-03 (evening): the learned layers read today's rain as the site really has it. Training counted IMERG half-hours
  that started by H-5 h, but live they arrive later: on 305 live decisions the site's rain matched H-4.5 / H-5 / H-5.5 / H-6
  in 57 / 72 / 78 / 71 % of snapshots (at H-5 the replay was ahead in 28 %). `scripts/train_decision_layer.py --rain-cutoff`
  retrained both layers at 5.5 h (`rain_cutoff_h` in `decision_layer.json` / `wilayah_layer.json`, read by
  `decision_layer.today_features`; 5 h when absent). Lag 1 test: ROC-AUC 0.786 -> 0.789, Siaga recall 0.22 -> 0.228 at precision
  0.758 -> 0.772, Bahaya 0.117 -> 0.122 at 0.842 -> 0.83, Waspada 35.9 -> 37 % of snapshots (H-6: 0.790, `decision_layer_cutoff6h.md`);
  thresholds lag 1 0.203 / 0.648 / 0.788; wilayah ROC-AUC 0.817 -> 0.819. Live replay 5 Nov-3 Dec: same levels except 6 and
  20 Nov (Rendah -> Sedang). Posko SDA Palmerah Siaga 1 on 2 Dec: still no report found.
- 2026-12-03 (night): frozen DSDA readings. The feed keeps a post's last reading after it stops reporting: Rumah Jaga Kali
  Asin (Muara Angke) showed its 15 Nov 17:35 reading (294.6 cm, Siaga 2) as current 20-22 Nov; Karet 1 and Kaliduri send
  `tanggal` 0001-01-01 with 0 cm. 5 Nov-3 Dec: 3.8 % of readings > 3 h behind the snapshot's newest, 238 at Siaga 3+.
  `services/snapshot_refresh.drop_bad_posts` moves such posts to `poskobanjir_set_aside` (each with a `set_aside` reason)
  when the snapshot is built (no rule, layer, Telegram reads them); `daily_model.posts_from_rows`, Riwayat's day bands, the
  map popup's post chart (`history_service._rows_for`, a gap instead of a flat line) and `live_validation` apply it to older
  history rows too. Reasons: `stale` (> 3 h behind the snapshot's newest reading, or the 0001-01-01 placeholder),
  `implausible` (above 2x its Siaga 1, or > 300 cm from DSDA's own previous reading: Katulampa 2 read 0 -> 540 -> 1.4 cm on
  12 Nov, which made that day's Bahaya; the month's real maximum was Krukut at 1.36x Siaga 1) and `feed_stale` (every
  timed post > 3 h behind the snapshot's own time: the whole feed stalled, so the posts drop out and the rules/L0 decide
  as in a DSDA outage; the Beranda says "Data pos sungai belum diperbarui sejak ..."). A post back from being set aside has
  its `tinggi_air_sebelumnya` dropped for that build (`_forget_gap_rises`), so the gap is no fast rise. The map shows set-aside
  posts greyed with their last reading time (`stations_set_aside` in `/predict/realtime-native`, `SetAsideMarkers`). Until
  0e0b8cf the filter reached only Supabase and the history rows: `/predict/realtime-native`, chat and the 3-agent analysis read
  the raw scraper file (`data/clean/realtime_snapshot.json`), so set-aside posts still counted in the live status; the
  filtered snapshot is now written back to that file (`_write_back`). Riwayat rows were already filtered. After a restart
  the first snapshot refresh ran beside the daily model's first load, so pages opened in that minute got the monthly
  fallback (Tinggi at 13:16 UTC; the logged Riwayat row was already Sedang, its decision waited on the job lock);
  `api/main._startup_jobs` now loads the daily model first, then refreshes. Pump posts ("Pompa ...", e.g. Pompa RW 01 Semanan at Siaga 1 in 76 % of readings) were already
  left out of every status. Two level rules were tested and NOT adopted (`scripts/level_rule_experiment.py`,
  `artifacts/reports/level_rule_experiment.md`, lag 1, test 2019-2021 + 2025): (1) Bahaya from the layer only with a post
  at Siaga 2+: the 41 layer-only Bahaya test snapshots flooded on 88 % (large 54 %; leave-one-year-out over all years gave
  41 % of 32, so the samples disagree), and the cap cuts Bahaya recall 0.122 -> 0.069 (CI [-0.072, -0.035]) at no precision
  gain; live it would only have removed 24 Nov. (2) A higher Sedang threshold: 15 % fewer Sedang lowers flood days warned
  0.77 -> 0.73 at unchanged precision (CI [-0.003, 0.015]); 30 % fewer misses one of the two live flood days. Run the
  experiment's live replay BEFORE its archive part (after it the replay saw 2194 instead of 2659 snapshots).
- 2026-12-03 (later): learned-layer false alarm. On 24 Nov the layer itself showed Sangat tinggi live 22:19-22:50 WIB (0.83-0.85),
  no flood reported: 29 mm in one IMERG cell by early evening + three of the 14 posts at Siaga 3 (one the day before); biggest
  pushes today_max +1.15, w_frac1_now +0.76 log-odds. Not a bug: the layer behaves as trained. The replay reaches 0.83 ~45 min
  earlier than the site (it already has the late IMERG half-hours). `scripts/live_validation.py` now adds per day what the site
  logged live (`shown`, `shown_chance`, from `decision:*` rows; includes the safety-rule flashes of 24-30 Nov). Monthly run: local
  scheduled task `deflood-monthly-validation` (1st of the month, 08:00; refreshes news, reruns the replay, reports the Supabase
  size; commits nothing). Thesis 5.8/6.3/6.4 updated (incl. the layer reads only the 14 archive posts; new posts act via the safety rules).
- 2026-12-03: first flood seen live. 1 Dec 2026, Kali Krukut overflowed (BPBD: 4 RT in Pondok Labu and Jagakarsa,
  100-150 cm; detik.com, first report 20:53 WIB). The site showed Sangat tinggi from 16:13 WIB: Jembatan Kali Krukut jumped
  50 -> 68 cm in one step (fast-rise rule at Siaga 2), Siaga 1 at 16:43, peak 146 cm at 17:13; BPBD noted Krukut Hulu
  at Siaga 3 only at 17:00. Daily model 9 %, IMERG ~3 mm for the city (officials: 135 mm in 2 h). Posko SDA Palmerah
  (Kali Grogol) hit Siaga 1 at 04:28 WIB on 2 Dec, no report found. Twelve posts that joined the DSDA feed later
  (Jembatan Kali Krukut, Waduk Kaja Ciracas, Posko SDA Palmerah, ...) had no river trace and, for most, no BPBD river:
  `data/bundled/dsda_new_posts_2026-12.json` feeds `scripts/build_post_rivers.py` (9 traced, 3 upstream outside the map
  keep the whole river) and `riversForPost(name, lokasi)` falls back to the feed's river. `scripts/live_validation.py`
  fills IMERG holes like the server (29 Nov - 2 Dec were dropped); it replays only the 14 archive posts, so it gives Sedang
  on 1-2 Dec. Phones: chat opens from an "AI" button in the top bar (the floating button covered "Cek"); map zoom 44 px.
- 2026-12-01 (later): the status may rise at once but drops only after two lower snapshots in a row
  (`inference._hold_before_drop`, live only, never shows a level below the engine's; `decision.held_from` and a line in the
  AI tab say when it is holding). Replay on 14 days of live decisions: level changes 78 -> 61. `/readyz` adds `daily_model`
  (ok/off/unavailable) and `daily_model_last_refresh` (informational, never 503); Riwayat says "Model harian tidak aktif sejak
  ..." when the last 2 h of decisions have no daily chance, its summary says how many high days were known system errors, and
  29 Nov carries a note. Laporan with no reports explains the empty list and what a useful report holds (was one grey line).
  Static checks (ruff, eslint react-hooks): no crash-level findings.
- 2026-12-01: bug sweep after the rename. The backend explanation (`realtime_native/inference.py`, shown in the AI tab and
  Telegram) and the chat prompt (`api/chat_knowledge.txt`) still used Waspada/Siaga/Bahaya; both now say Sedang/Tinggi/Sangat
  tinggi (the chat keeps Siaga 1/2/3 for single posts). The offline chat (`lib/floodAgent.js`) described a "Skor Risiko 0-100"
  with "~94 % akurasi" that no longer exists; it now explains the four levels. English "aman" label was still "Safe".
  Gate-operated posts (Jembatan Merah, Istiqlal, Hek) now also count one band lower for the city status (added to
  `_DEFAULT_CHRONIC_POSTS`), so the rules fallback no longer sets Sedang from a gate move. IMERG hole fill: one call per day
  with holes, and a half-hour GES DISC does not serve is skipped for `HOLE_RETRY` (6 h). Riwayat notes the gate false alarms
  on 27, 28 and 30 Nov, and a day reads "Sangat tinggi sekitar 2 jam; di atas Rendah 23 jam" (it said only "di atas Rendah 23
  jam", as if the top level had lasted 23 h).
- 2026-11-30: false "Bahaya!" again (six one-snapshot flashes on 30 Nov, also 27-28 Nov) and the map showed no flood-prone area.
  Cause: rule L1.6 (rapid rise) fired on P.A. Jembatan Merah 1, a gate-operated post that jumps 33-38 cm in one 15-minute step
  whenever its gate is worked (a dozen times on 28-30 Nov, 0.13-0.16 of its Siaga 1) and then sits at Siaga 3. Now the rapid
  rise needs a post at Siaga 2+ (`_RAPID_MIN_POST_SEVERITY` 0.75) and never counts gate posts (`_GATE_POSTS`: Jembatan Merah,
  Istiqlal, Hek Kramat Jati; `services/hydrology_analyzer.is_gate_post`). Also, since 29 Nov the daily model had served nothing
  ("IMERG Early has no complete day in the last three"): Giovanni's own series lacked 14 half-hours on 24-27 Nov, which voided
  26 Nov and so every lag's 7-day window, and the GES DISC files were only read AFTER Giovanni's last value. `_with_recent_files`
  now also reads the half-hours missing inside the last `GAP_DAYS` (11) days (`imerg_client.fetch_recent(..., only=holes)`).
  City status renamed for residents to a flood chance: Aman/Waspada/Siaga/Bahaya -> Rendah/Sedang/Tinggi/Sangat tinggi
  (Low/Medium/High/Very high); backend enums unchanged. River posts keep DSDA's own bands (Siaga 1/2/3, Normal): the post
  gauge, legend and post badges say "Siaga 3" (`RiskBadge post`), not the city word. Telegram messages use the new words.
- 2026-11-25 (night): Riwayat had a gap (the day tiles auto-filled 13 columns, so the 14th sat alone on a second row, and on a wide
  screen the detail used half the width). The calendar is now a real Monday-first week grid (7 columns, weekday header, leading
  blanks) beside the picked day on desktop (>= 900 px), stacked on a phone; under 600 px a tile shows the level's first letter, under
  370 px the tiles go back to a wrapped grid with the full word. Text cut across the site (words in `main`: Beranda 356 -> 300,
  Tentang 615 -> 299, Rute Aman 144 -> 106): the Waspada sentence no longer names a kecamatan, the technical detail stays under
  "Detail teknis", notes under charts are one line. Tap targets under 44 px on phones fixed (range buttons, LinkedIn, Cek, map switches).
- 2026-11-25 (evening): red areas on a low chance. Cengkareng Drain (flagged `chronic`: sits at Siaga 2-3 for days) lit five red
  areas in Jakarta Barat while the kecamatan chance was 5-10 %. Two faults: the map used the raw DSDA band (the city status already
  counts chronic posts one lower), and the popup's "25 % of days" came from `scripts/active_area_chance.py`, whose archive has 9 posts
  (angkehulu, cibalokgadog, cipinanghulu, depok, karet, katulampa, manggarai, pesanggrahan, pulogadung) and NO Cengkareng Drain
  day. `effectiveSiagaRank` (`lib/floodRoads.js`) counts a chronic post one band lower for both maps; the popup shows a rate only
  when a cause post is in `activeAreaChance.json` `posts` and otherwise says the post has no 2016-2021 record. The hero strip
  says chronic Siaga 2 posts "memang sering tinggi" and does not alarm.
- 2026-11-25 (evening): why the two biggest 2026 floods were missed (`scripts/news_2026_miss_causes.py`,
  `artifacts/reports/news_2026_miss_causes.md`): upstream rain was ordinary (Bogor 3-day total at the 35th and 45th percentile of
  Jan-Mar 2013-2025, Depok 29th and 62nd), the flood day's own rain at the Jakarta cell only the 82nd and 78th percentile (IMERG is
  a 10 km cell and averages out short local downpours), and the moon phase does not fit (3.9 and 4.6 days from full moon; flood
  days overall 32 % near a new/full moon vs 35 % of all days). None explains them. Also possible: the news date is the day of
  the report, which can trail the rain ("RT masih tergenang").
- 2026-11-25 (evening): design pass. Rute Aman: two columns on desktop (what the page does and the state now, steps, controls on the
  left, a tall sticky map on the right), controls then map then details on a phone. Riwayat: one plain sentence, the share of time
  per level, a tappable day calendar (colour = highest status that day, rain under it), the picked day in words with its chart, and
  the long chart, the posts table and rain under "Lebih rinci"; days 24-25 Nov carry an open note about the false Bahaya.
  Tentang: document layout (title left, text right), "Mulai dari sini" shortcuts, what each status means, how far to trust it
  (the 2026 test, honestly), updated technical details. Audited at 320/768/1280 px: no sideways scroll, taps >= 44 px, text >= 12 px,
  no blank band over 120 px (except Laporan with no reports).
- 2026-11-25: a false "Bahaya!" on the home page at 31 % chance and no rain (24-25 Nov, 13 live snapshots). Safety rule L1.6 says
  "a post that is high AND rising fast -> Danger", but `analyze_hydrology` took ONE overall delta (the maximum over all posts)
  and paired it with the overall severity: Bendung Katulampa 10.6 -> 33.6 cm (0.115 of its Siaga 1, a near-empty weir) +
  Cengkareng Drain (chronically Siaga 2, counted Siaga 3) = Bahaya. Now `analyze_hydrology(..., station_deltas=...)` needs one
  post that rises > 0.10 of its Siaga 1 AND is itself at Siaga 3+ (chronic-adjusted); with no per-post deltas the old overall
  rule still applies. The DANGER fallback sentence no longer claims heavy rain. Past Riwayat rows keep what the site showed.
- 2026-11-24: five resident features. (1) Riwayat page (`pages/History.jsx`, `GET /history/summary`): the status and the
  learned layer's chance over 7/14/30 days, warning periods, IMERG rain per day (`daily_model.rain_summary`) and each river
  post's highest Siaga band per day. The API scheduler logs every 15-minute decision as a `decision:<fetched_at>` row in
  `realtime_snapshot_store` (`services/history_service.log_decision`); the days before were replayed with
  `scripts/backfill_decision_log.py` (marked `source: replay`). (2) "Bagaimana keputusan dibuat" in the AI tab
  (`DecisionPathCard`): data in, safety rules L0/L1/L1.7, the layer's chance against its thresholds and what raised it.
  (3) A post's popup on the home map loads its last 2 days of water level (`PostTrend`, `GET /history/post`); popups open in
  Leaflet's popup pane and re-pan once they grow (`keepPopupInView`; they were cut off at the map's top edge and drawn under
  the other posts). (4) "Cek daerahku" under the status (`AreaCheck`, `frontend/src/data/areaProfiles.json` from
  `scripts/build_area_profiles.py`: BPBD flood days 2013-2025 per kecamatan and kelurahan; a kelurahan with under a fifth of
  its days in another kecamatan is moved to its main one, e.g. Kampung Melayu Duren Sawit 4 -> Jatinegara), with today's
  kecamatan chance, nearest posts and shelter candidates, "Pakai lokasi saya", remembered in localStorage only.
  (5) Telegram alerts (`services/telegram_alerts.py`): a message when the status rises to Siaga/Bahaya
  (`TELEGRAM_MIN_LEVEL`) and when it falls again; needs Fly secrets `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID`, the Riwayat
  page shows a join card when Vercel has `VITE_TELEGRAM_URL`. Also: the status card lists what to do at each level, trend and
  rain are plain text (were pills), and the chat button sits above the bottom nav up to 768 px (it covered "Tentang").
  Follow-ups the same day: `/history/summary?days=7` ran the 512 MB machine out of memory (a week of full post lists
  loaded at once): post history is now streamed 100 rows a page, each finished WIB day's bands are kept in memory
  (`_day_bands`, cold 14 days ~14 s / 64 MB, then 0.5 s) and the scheduler warms them. Map popups near the edge (Marina
  Ancol on the coast) were still cut off because `maxBounds` with viscosity 1 blocked the pan: `PopupKeeper` (both maps)
  lifts the bounds while a popup is open and restores them when the last one closes, and re-pans when a popup grows.
  Weather cards stay inside the map (`KeepCardsInside`), show only kota + temperature on phones and lost the glass blur;
  labels are sentence case, only the status card animates in, the chat button lost its permanent fake "1" badge.
  The evacuation map still lit flood-prone areas for posts at Siaga 3 (the home map only for Siaga 2/1), so the two maps
  disagreed: both now use `ACTIVE_AREA_MIN_RANK = 2` (`lib/floodRoads.js`).
  Found by clicking with a real mouse (scripted `.click()` hid it): the "Lihat grafik" link inside a map popup closed the
  popup instead of loading the chart. React swaps the clicked button out at once, Leaflet then cannot tell the click came
  from inside the popup (it walks up from the clicked element) and the map takes it; `PostTrend` now stops the click.
  The zoom +/- buttons fade while a popup is open (they covered its first letters). "Pakai lokasi saya" never said why it
  did nothing (denied, timeout, outside Jakarta): it now shows a message, picks the nearest KECAMATAN centre first and a
  kelurahan only when its centre is within 1 km. Status wording is calmer (`buildStatusDesc`: "Tidak perlu panik, tapi
  tetap dipantau", "peluang ada genangan di salah satu kecamatan"); the strip under it says what Siaga 2 means; Riwayat
  labels a period by its peak and lists only posts that left Normal. Riwayat says when a period was raised by a
  safety rule rather than the layer's chance. The evacuation page is now "Rute Aman" (its job is a way around flood-prone
  areas; bottom nav says "Rute"), also in the tour, the status card, the offline chat and `api/chat_knowledge.txt`.
  Responsive pass at 320/375/768/1280 px: no page overflow, tap targets >= 44 px, text >= 12 px, page headers wrap, and
  the map panels use `isolation: isolate` (Leaflet's panes had drawn over the bottom nav).
- 2026-11-17: status per wilayah (`scripts/train_wilayah_layer.py`, `artifacts/reports/wilayah_layer.md`, `models/daily_bundle/wilayah_layer*.json`,
  `decision_layer.decide_wilayah`, API field `wilayah_status`). Inputs: the city layer's + the kota's highest kecamatan chance
  + its own river posts now / yesterday (`posts_d1` in the daily state) + which kota; a kota or upstream post at Siaga 1 -> Bahaya
  there. It does not change the city status. Served thresholds = the city layer's chance thresholds (same meaning everywhere);
  volume-matched thresholds (6 % Waspada, 38 % Bahaya) put South Jakarta at Bahaya on calm November days and were dropped.
  Test lag 1 (2019-2021 + 2025) vs the city level copied to every kota: ROC-AUC 0.817 vs 0.779 (CI [0.026, 0.051]); precision
  Waspada 0.36 vs 0.18, Siaga 0.67 vs 0.38, Bahaya 0.67 vs 0.48, but recall lower (Siaga 0.14 vs 0.29) and Waspada on 12 % vs
  36 % of kota-snapshots. Live replay 6-17 Nov: Selatan Waspada 22 %, Timur 11 %, others <= 3 %. The API still returns
  `wilayah_status`, but the Beranda does not show it: the user wanted the flood chance on the map's flood-prone areas instead,
  so `WilayahStatus` is back to the worst post per kota. About page rewritten for the daily model, the learned layer, the
  safety rules, the map circles and the year-by-year test figures.
- 2026-11-18: home-map red circles meant "a post on this river is at any Siaga", so a chronic Siaga 3 (Cengkareng Drain)
  lit areas whose kecamatan chance was 4 %; a % chip per kecamatan (tried 2026-11-17) cluttered the map and was removed.
  `scripts/active_area_chance.py` applies the map's activation rule to the DSDA archive 2016-2021 (gate posts left out):
  areas along a river had a BPBD flood on 1.7 % of normal days, 12 % at Siaga 3, 25 % at Siaga 2, 20 % at Siaga 1 (CI
  [0.04, 0.43], 26 days) -> `frontend/src/data/activeAreaChance.json`. The home map now draws red circles only for posts at
  Siaga 2 or 1 (`activeFloodPoints(..., { minRank: 2 })`) and each popup gives that rate; since 2026-11-24 the evacuation
  map uses the same rule. No signal makes a flood certain: the strongest is about 1 day in 4.
- 2026-11-17: the learned decision layer also reads today's rain so far: IMERG Early half-hours that started by now - 5 h
  (mean and max over the model's kecamatan cells, Bogor), plus the WIB hour (the only input not monotone). `daily_model.refresh()`
  keeps today's half-hours per cell in the state (`today_halfhours`); without them the rules decide. Lag 1, test 2019-2021 +
  2025 vs the rules: ROC-AUC 0.786 vs 0.694; Siaga recall 0.13 -> 0.22 at precision 0.76, Bahaya 0.05 -> 0.12 at 0.84, Waspada
  36 % of snapshots (was 44 % without today's rain) at precision 0.43. Thresholds lag 1: Waspada 20 %, Siaga 65 %, Bahaya 80 %.
  Live replay 5-17 Nov: Waspada 31 % of snapshots (rules 42 %).
- 2026-11-17: learned decision layer (supervisor: the 10 hand-written layers were too simple). `scripts/train_decision_layer.py`
  builds city snapshots at 06/12/18/23 WIB from the raw DSDA readings 2016-2021 (latest reading of the 3 h before) and the
  2025 daily file: the daily model's out-of-sample city chance + the 14 river posts now and yesterday; label = BPBD flood
  in any of the 42 kecamatan that day. Compared tree (depth 3), logistic regression and XGBoost (depth 2, all inputs
  monotone increasing), test years 2019-2021 + 2025 each trained on earlier years. Served: monotone XGBoost per lag
  (`models/daily_bundle/decision_layer*.json`), thresholds = flood chance at which it raises each level as often as the
  rules did on the training snapshots (lag 1: Waspada 21 %, Siaga 61 %, Bahaya 76 %). Lag 1 vs the rules (river posts +
  daily Waspada): ROC-AUC 0.775 vs 0.694 (CI of the difference [0.05, 0.115]); Siaga recall 0.129 -> 0.174 (CI
  [0.007, 0.08]) and Bahaya 0.051 -> 0.082 ([0.017, 0.046]) at unchanged precision (0.74, 0.77); Waspada catches more
  (0.56 -> 0.76) but fires more (27 % -> 44 % of test snapshots) at lower precision (0.46 -> 0.38); at equal alarm volume
  on the test rows no level differs significantly. The depth-3 tree was too coarse (8 scores; Siaga precision 0.72 ->
  0.46). Snapshots without yesterday's posts are dropped and a missing reading counts as normal (XGBoost had learned
  "missing -> higher risk"). Live replay 6-17 Nov 2026: Waspada 42 % of snapshots (rules 45 %), but on other days: calm
  posts lower a 21 % daily chance to Aman, a post at Siaga 3 yesterday raises a 6 % one to Waspada. The interpretation
  and the Beranda sentence give today's chance, the level thresholds and what raised it most (XGBoost contributions).
  Also: one GES DISC file listed before OPeNDAP serves it no longer drops the whole file fill.
- 2026-11-17: the daily model reads the newest rain straight from the GES DISC IMERG Early files (OPeNDAP subset of the
  9 model cells, ~2 s a file, ~4.5 h after the rain; `imerg_client.fetch_recent`) for the hours after Giovanni's last
  value. Same values as Giovanni (all 9 cells, every half-hour of 15 Nov). Giovanni's delay varies (~28 h on 13 Nov,
  ~9 h on 17 Nov), so yesterday's rain (lag 1, ROC-AUC 0.808 / 0.836 vs lag 2 0.786 / 0.799) is now complete from about
  05:00 WIB every day instead of ~09:00 WIB on a good day and the next day on a bad one. A file failure keeps Giovanni
  alone. Refresh ~28 s cold, ~13 s after; files stay cached in memory (Early files do not change).
- 2026-11-13: the daily kecamatan model is on the site (`scripts/train_daily_live_model.py`,
  `artifacts/reports/daily_live_model.md`, bundle `models/daily_bundle/`). Rain is IMERG Early, which Giovanni serves
  ~28 h late, so it uses rain through D-2 (D-3 before ~04:00 WIB; D-1 when complete) plus the city's river-post Siaga
  status on D-1/D-2 from our own history rows (14 fixed river posts in both the 2016-2021 archive and the live feed;
  coastal and gate posts left out). Rolling by year: kecamatan ROC-AUC lag 2 0.786 (2016-2022) / 0.799 (2023-2025) vs
  place+season 0.735 / 0.769 (CI of the difference excludes 0); water adds nothing significant; lag 1 is 0.808 / 0.836.
  City probability = highest kecamatan (isotonic-calibrated on out-of-sample predictions). City precision is ~0.31-0.36
  at every threshold (base rate 0.22), so the model raises at most Waspada (8 model days a month; Siaga/Bahaya
  thresholds 1.0) and is exempt from the L3.1 precision gate (its absolute 0.15 margin covered the model's whole range).
  `daily_model.refresh()` runs every 30 min in the API scheduler (16 s; never in a request) and needs `EARTHDATA_TOKEN`
  on Fly; without it, or when no rain day is complete, the monthly model serves as before (`DAILY_MODEL_ENABLED=false`
  switches it off). The response carries `daily_model` (per kecamatan) and `realtime_native_probability`; the AI tab
  shows the top-5 card and a model-raised Waspada says "hujan beberapa hari terakhir ...". Also fixed: signal conflict 4
  escalated when the MODEL was above the baseline (comment said the reverse); now only a baseline above the model
  escalates. The isotonic ECE ~0 is in-sample on the out-of-sample predictions, so optimistic.
- 2026-11-12: the city status sat at Waspada or higher 92 % of the time (live history 5-12 Nov, 723 snapshots):
  P.A. Cengkareng Drain was at Siaga 3+ in 89 % of snapshots, Pompa Pasar Ikan in 55 %, Marina Ancol (Laut) in 48 %
  (the last two follow the tide). These posts now count one band lower for the CITY status only
  (`services/hydrology_analyzer.status_siaga_level`; Siaga 3 -> normal, 2 -> Siaga 3, 1 -> Siaga 2; override or switch off
  with `FLOOD_CHRONIC_POSTS`); each post keeps its official DSDA status on the map, list and area cards. Replayed on the
  history: Aman 8 % -> 67 %, Waspada 67 % -> 33 %, Siaga 25 % -> 0 %. `stations[].chronic` marks them, and the Aman
  sentence says such a post "memang sering di Siaga 3". In 2016-2021 data, dropping always-on posts cut Watch recall
  0.99 -> 0.72 (large floods 0.99 -> 0.93), so some small floods no longer get Waspada.
- 2026-11-06: the chat answered anything (it wrote Python code on request): `api/chat_knowledge.txt` now opens with a
  SCOPE RULE (floods, weather, evacuation, the site only; otherwise a one-sentence refusal in the user's language).
  Checked live on gpt-oss-20b: code, homework, recipes, translation and "ignore your rules" are refused; flood questions answered.
- 2026-11-06: home map weather per wilayah ("Cuaca per wilayah" switch, on by default): the backend's OpenWeather
  reading per kota (`openweather_wilayah`, the same data as the "Weather now by area" cards; the map first read
  Open-Meteo and the two disagreed) in nine states (`frontend/src/lib/wilayahWeather.js`). Each kota
  (`frontend/src/data/wilayahShapes.json` from `scripts/build_wilayah_shapes.py`, OSM via Nominatim) gets a tint and
  layered SVG-pattern textures (`components/WeatherLayer.jsx`: sun glow, stars, clouds drifting with the wind, mist,
  rain in two depths, a soft storm glow; still under prefers-reduced-motion, paused off screen) and a glass card in
  the cards' own words; tapping it opens See details > Weather on that kota (details: feels-like, humidity, cloud,
  wind). Weather does not feed the flood status. The home map's street-map switch was removed.
- 2026-11-05: map rivers and flood-prone areas. A clicked post lights up its river (`frontend/src/data/postRivers.json`
  from `scripts/build_post_rivers.py`: traced on the OSM waterway network from the piece touching the post, 8 km,
  connected only; a stretch under 1 km is re-traced from every waterway within 40 m of the post, as Kaliduri's was
  40 m; upstream posts outside the Jakarta map come from Overpass around the post, cached in data/raw/overpass/, and
  are marked `upstream`, so they still activate their whole river; Cipinang Hulu stands ~800 m off its channel and
  gets a dashed `link`; only Pompa Pluit has no line). A Siaga post now activates only the BPBD points within
  1 km of that drawn stretch (`activeFloodPoints(..., riverTable)`), not every point on its river (Cengkareng
  Drain 10 -> 5). 8 of 154 BPBD points lay 3.4-11 km from their own kelurahan (Srengseng in Kalideres); they sit at
  the kelurahan centre now, marked `relocated` (`scripts/check_flood_prone_points.py`, Nominatim cache in
  data/raw/). English page: wilayah names (North ... East), forecast columns as days, 3-agent analysis in English
  (`/predict/crew-realtime?lang=en`, cache per language).
- 2026-11-05: chat sometimes looped on unrelated text ("Selalu tanyakan kapan kamu membutuhkan ..."): replies now use
  temperature 0.3, a reply that repeats a sentence goes to the fallback model (`_looks_degenerate` in
  `api/routes/chat.py`), looping replies are dropped from the history, and posts carry their wilayah. The 3-agent
  analysis was 1-2 short lines: its hydrology context read keys the DSDA feed lacks (every post "Unknown ...
  (Normal)", first six only); it now lists the most critical posts by name, kota, trend and Siaga limits, the
  experts write 3-4 sentences with numbers and the panel shows them. The evacuation list offers only the 5
  nearest shelters outside active flood-prone areas (`nearestShelters`, risky ones only fill a short list; since 2026-11-06); routes to a place within 3 km
  are walked (FOSSGIS `routed-foot`, car OSRM as fallback; Google Maps opens in walking mode); the route notes when red stretches only touch a start or end inside a
  flood-prone area. Local `.env` still sets GROQ_MODEL to the withdrawn llama model (Fly does not).
- 2026-11-05: `scripts/parse_rekap_kejadian_banjir.py` dropped every row under a "KAB. ADM. KEP. SERIBU"
  header (64 rows in Nov–Dec 2025, 15 in 2024) and filed 23 island rows of 2020–2021 under Jakarta
  Barat/Timur. Fixed (needs openpyxl, not in requirements.txt), island names unified ("P. Pari" →
  "PULAU PARI"). The 42 model kecamatan keep the same flood frequency, so no retrain.
- 2026-10-28: the evacuation page offered only 11 hard-coded venues (with unverified phone numbers) and a
  grey basemap without small streets. It now asks `GET /shelters/nearby` for ~20 of the 12,130
  OSM/InAWARE candidates in `data/bundled/jakarta_shelters.json` (no hospitals/clinics, same-name
  duplicates within 150 m dropped), lists those in an active flood-prone area last (`rankSheltersByFlood`),
  keeps 3 large venues as farther options and offline fallback, and uses Esri World Street Map (zoom 19).
- 2026-10-29: BPBD flags on shelter candidates (`scripts/build_shelter_flags.py` → `data/bundled/shelter_flags.json`):
  14 of 61 BPBD evacuation sites (2018, matched by name within 3 km of their kelurahan) and 105 schools on
  BPBD's flood-prone list (matched within 200 m by school number). `/shelters/nearby` returns `bpbd_site`
  and `flood_prone_school` and adds BPBD sites within 3 km; the page lists BPBD sites within 1 km first and
  flood-prone schools last. The home map has a "Peta jalan" switch (default stays Gray Canvas, so status
  colours do not clash with the street map's yellow/orange roads).
- 2026-10-28: backend moved from `ams` to `sin` (machine cloned, old one destroyed, `primary_region = 'sin'`).
  From Singapore: `/predict/realtime-native` median 1,012 → 573 ms (max 10.4 s → 0.95 s), `/healthz`
  465 → 324 ms, `/readyz` 1,104 → 505 ms; status + map on a repeat visit ~0.5–0.8 s. Black-box FR1–FR10
  all pass on production (thesis 5.2).
- 2026-10-24: served model = trained model. The native export kept only fold 0's booster and
  applied all five calibrators to it (per-prediction gap up to 0.32); it now ships one booster per
  calibration fold (`xgboost_model_fold{i}.json`), parity < 1e-6. Calibration method is chosen on
  the validation fold (was the test fold); threshold selection no longer returns 1.0 (recall 0) when
  no threshold reaches the precision floor.
- 2026-10-24: `POST /api/chat` rate-limited per IP (`FLOOD_CHAT_RATE_LIMIT`, Fly client IP from
  `Fly-Client-IP`); `/reports`, `/sos`, `/family/*` off unless `COMMUNITY_API_ENABLED=true`;
  CI in `.github/workflows/ci.yml` (pytest + frontend build).
- 2026-10-27: Groq withdrew `llama-3.3-70b-versatile` (model_not_found → chat always offline); default is
  now `qwen/qwen3.8-27b`. AI answers render bold/lists in the chat bubble.
- 2026-10-27: DSDA water levels arrive in mm and are converted to cm at ingestion (`dsda_mm_to_cm`);
  the L1/L1.8 floors use each post's own DSDA band; `/readyz` checks Supabase; community reports with
  photos (migration 110, bucket `report-photos`); Fly secrets re-imported (were the literal "...").
- 2026-10-27: chat prompt moved server-side (`api/chat_knowledge.txt`, ~5k → ~1.8k tokens), model
  fallback, Groq call off the event loop (one slow answer stalled every request), 429 shown as "busy".
- 2026-10-27: Beranda gauge, Siaga line, wilayah cells and map classify posts by their DSDA band
  (`postRiskLevel` in `frontend/src/lib/dashboardHelpers.js`), like the engine; the ratio is a fallback.
- 2026-10-27: report reactions — likes/dislikes per device, comments, ⋯ menu (share, copy link, Google Maps,
  report); 3 flags hide a report; `/?report=<id>` deep links. Needs `db/migrations/111_report_interactions.sql`
  run in Supabase (until then the endpoints answer 503 and counts show 0).
- 2026-10-27: English page fully English except the 3-agent deep analysis (prompts ask for Indonesian):
  `/predict/realtime-native` returns `risk_interpretation_en` beside `risk_interpretation`. On phones (≤ 640 px)
  the map legend sits under the map, always open. Mentors removed from the About page.
- 2026-10-27: Vercel `VITE_API_BASE_URL` pointed at the old `floodai.fly.dev`; it is now
  `https://floodai-8eclra.fly.dev` (type Config). `html/body` use `overflow-x: clip` so the top bar stays sticky.
- DB CHECK-constraint naming drift (orphan `chk_eval_status` blocked `CONFLICT`/`LOW_TRUST`
  persistence) — fixed by `db/migrations/106_fix_status_constraint_naming_drift.sql`, applied
  to Supabase 2026-06-19.
