# deFlood.ai — Peluang Banjir & Rute Aman Jakarta

Aplikasi web untuk warga DKI Jakarta: peluang banjir kota hari ini (Rendah / Sedang / Tinggi / Sangat tinggi),
peta pos pantau air, rute yang menghindari area rawan banjir, riwayat status, dan laporan warga.
Situs: https://deflood.vercel.app · Backend: https://floodai-8eclra.fly.dev

Versi 1.0 (3 Desember 2026) adalah produk akhir skripsi: sejak versi ini tidak ada eksperimen atau fitur baru,
hanya perbaikan bug. Validasi bulanan (berita banjir vs. status yang ditampilkan situs) tetap berjalan.

**Keputusan status tidak pernah diambil oleh LLM.** LLM (Groq `qwen/qwen3.8-27b`) hanya menulis penjelasan
dan menjawab chat; jika gagal, dipakai teks templat.

---

## Cara kerja

```
DSDA DKI (pos pantau, tiap 15 mnt) ─┐
BMKG peringatan cuaca               ├─► snapshot ─► aturan pengaman (L0, L1, L1.6, L1.7)
OpenWeather (5 wilayah)            ─┘                │
                                                     ▼
NASA GPM IMERG Early (tiap 30 mnt) ─► model harian ─► lapisan keputusan terlatih (L3_LEARNED)
                                      per kecamatan     monoton XGBoost → peluang Jakarta
                                                     │
                                                     ▼
                         Supabase ◄── log keputusan ── GET /predict/realtime-native ──► React (Vercel)
```

1. **Data pos sungai** (DSDA, tiap 15 menit). Pos yang bacaannya beku atau mustahil disisihkan
   (`services/snapshot_refresh.drop_bad_posts`). Pos pompa tidak pernah dihitung. Pos yang kronis tinggi
   (pasang surut, pintu air) dihitung satu tingkat lebih rendah.
2. **Model harian per kecamatan** (`realtime_native/daily_model.py`, bundle `models/daily_bundle/`): hujan satelit
   IMERG beberapa hari terakhir, musim, dan riwayat banjir BPBD menghasilkan peluang genangan untuk 42 kecamatan.
3. **Lapisan keputusan terlatih** (`realtime_native/decision_layer.py`): gabungan peluang harian, 14 pos sungai
   (sekarang dan kemarin), hujan hari ini, dan jam. Setiap input monoton naik, kecuali jam. Ambang lag 1:
   Sedang 20 %, Tinggi 65 %, Sangat tinggi 79 %.
4. **Aturan pengaman** selalu berlaku di atasnya:
   - data rusak, hilang, atau lebih tua dari 60 menit → tidak pernah Rendah, melainkan Tidak diketahui
     (tingkat yang sudah naik tetap; lihat *Kasus gagal*);
   - pos di Siaga 1 → Sangat tinggi;
   - pos di Siaga 2+ yang naik > 10 % batas Siaga 1 dalam satu bacaan → Sangat tinggi;
   - peringatan BMKG parah → minimal Tinggi.
5. Tanpa data model harian, hierarki aturan lama dan model bulanan (`models/realtime_native_bundle/`) yang memutuskan.
   Status naik langsung, tetapi turun baru setelah dua snapshot lebih rendah berturut-turut.

Halaman: Beranda · Rute Aman · Riwayat · Laporan · Tentang. Dwibahasa ID/EN, mode terang/gelap, responsif dari 320 px,
panduan 13 langkah (tombol "?").

---

## Evaluasi (jujur)

### Status kota, uji di luar waktu

`python scripts/evaluate_status_levels.py` → `artifacts/reports/status_evaluation.md`. Tahun uji 2019, 2020, 2021, dan
2025 (3.090 snapshot pada 1.062 hari, lag 1). Setiap tahun diuji dengan model yang dilatih hanya pada tahun sebelumnya.
Label: banjir BPBD di salah satu dari 42 kecamatan hari itu (22,1 % snapshot; banjir besar, 5+ kecamatan: 7,6 %).
Interval 95 % dengan resampling per hari.

Pembanding:
- **Aturan TMA**: tingkat dari pita Siaga pos sungai saja.
- **Persistence**: banjir kemarin → Siaga; 5+ kecamatan kemarin → Bahaya. Pembanding ini optimistis: catatan BPBD
  kemarin jarang sudah lengkap pagi harinya.

Setiap tingkat berarti "pada tingkat ini atau lebih tinggi". FN = snapshot banjir yang tidak mencapai tingkat itu
(dari 683 snapshot banjir).

| Metode | Sedang: presisi / recall / FN | Tinggi: presisi / recall / FN | Sangat tinggi: presisi / recall / FN |
|---|---|---|---|
| Lapisan terlatih (dipakai situs) | 0,43 / 0,72 / 193 | 0,77 / 0,23 / 527 | 0,83 / 0,12 / 600 |
| Aturan TMA | 0,49 / 0,44 / 380 | 0,73 / 0,13 / 595 | 0,76 / 0,05 / 648 |
| Persistence | 0,49 / 0,47 / 363 | 0,49 / 0,47 / 363 | 0,67 / 0,22 / 532 |

| Peluang | ROC-AUC | Brier | ECE (10 bin) |
|---|---|---|---|
| Dipakai situs (tanpa kalibrasi) | 0,789 [0,759–0,820] | 0,145 | 0,080 [0,061–0,105] |
| Mentah (model tanpa tahun kalibrasi) | 0,724 [0,687–0,761] | 0,159 | 0,099 [0,075–0,125] |
| Sesudah kalibrasi (isotonic, tahun sebelum uji) | 0,689 [0,646–0,729] | 0,154 | 0,049 [0,044–0,074] |
| Platt pada skor leave-one-year-out tahun-tahun sebelumnya | 0,652 [0,609–0,698] | 0,159 | 0,062 [0,042–0,090] |
| Isotonic pada skor leave-one-year-out tahun-tahun sebelumnya | 0,765 [0,735–0,795] | 0,156 | 0,085 [0,063–0,108] |
| Persistence (banjir kemarin 0/1) | 0,666 [0,633–0,701] | 0,224 | 0,224 |

Diagram reliabilitas: `artifacts/reports/figures/status_reliability.png`.

Yang perlu dibaca dari tabel ini:
- Lapisan terlatih lebih baik dari aturan TMA: recall Tinggi 0,23 vs 0,13 dan Sangat tinggi 0,12 vs 0,05, dengan
  presisi yang sama atau lebih tinggi.
- Persistence menangkap lebih banyak hari banjir di Tinggi (recall 0,47) dan Sangat tinggi (0,22, banjir besar 0,39
  vs 0,23), tetapi separuh peringatannya keliru. Lagi pula, persistence butuh catatan BPBD kemarin, yang di lapangan
  belum tersedia.
- Sebagian besar banjir tetap terlewat di Tinggi ke atas (527 dari 683 snapshot).
- Kalibrasi menurunkan ECE (0,099 → 0,049), tetapi juga menurunkan ROC-AUC (0,724 → 0,689), dan per tahun hasilnya
  campur: pada 2021 ECE naik dari 0,063 menjadi 0,132. Data kalibrasinya hanya satu tahun (± 1.000 snapshot) per
  tahun uji, jadi **datanya tidak cukup** untuk kalibrasi yang stabil. Situs tetap memakai peluang tanpa kalibrasi;
  ECE-nya 0,08, dengan 0,15–0,18 pada 2020 dan 2025.
- Percobaan kedua memakai data yang lebih banyak: peta dipasang pada skor leave-one-year-out semua tahun sebelum tahun
  uji, data yang juga dipakai ambang situs. Hasilnya tidak lebih baik. Platt menurunkan ROC-AUC gabungan ke 0,652:
  skor 2016–2018 (data pos 2016–2017 bolong) punya ROC-AUC 0,47, sehingga kemiringan Platt untuk 2019 negatif dan
  urutan 2019 terbalik. Isotonic tidak menurunkan ECE (0,085). Brier terbaik tetap milik peluang tanpa kalibrasi
  (0,145). Bagian banjir per tahun berubah dari 9 % sampai 40 %, lebih besar dari yang bisa diikuti peta tetap mana pun.
- Cek kebocoran: tanggal latih dan tanggal kalibrasi selalu sebelum tahun uji, dan label bukan fitur. Peta isotonic
  model harian dipasang pada prediksi out-of-sample semua tahun, termasuk tahun uji. Tanpa peta itu ROC-AUC sama
  (0,790 vs 0,789), jadi pengaruhnya tidak terukur.

### Lainnya

- Model harian per kecamatan: ROC-AUC 0,836 (2023–2025, lag 1).
- Uji di luar waktu 2026 (hari banjir dari berita): ROC-AUC 0,844, tetapi jumlah hujan 7 hari saja memberi 0,821.
  Selisihnya tidak bermakna.
- Rekam jejak di halaman Riwayat: status yang benar-benar ditampilkan situs dibandingkan berita banjir detik.com yang
  mengutip BPBD. Perbarui tiap bulan:
  `python scripts/fetch_news_flood_days.py --start 2026-01 --end <bulan> --out data/processed/news_flood_reports_2026.csv`,
  lalu `python scripts/build_flood_reports.py`, lalu commit `frontend/src/data/floodReports.json`.

Laporan lengkap ada di `artifacts/reports/` (`status_evaluation.md`, `decision_layer.md`, `daily_live_model.md`,
`news_2026_retrospective.md`, `live_validation.md`). Riwayat temuan ada di [`CLAUDE.md`](CLAUDE.md).
[`docs/history/context.md`](docs/history/context.md) menggambarkan keadaan 24 Oktober 2026, sebelum model harian dan lapisan terlatih.

---

## Kasus gagal

Prinsipnya: data yang hilang tidak pernah dibaca sebagai Rendah. Tingkat yang sudah naik tidak diturunkan oleh data
yang hilang. Tes: `tests/test_live_failsafe.py` (24 tes).

| Kasus | Yang terjadi |
|---|---|
| Semua sumber mati | Snapshot kosong tidak disimpan; snapshot lama tetap dipakai dan menua. Status: Tidak diketahui. |
| Feed pos sungai atau cuaca kosong | Status Tidak diketahui, kecuali aturan lain sudah menaikkan tingkatnya. |
| Data lebih tua dari 60 menit, atau tanpa waktu | Tidak pernah Rendah. Halaman menulis "Data terakhir masuk … lalu" dan memudarkan status. |
| Satu pos beku (> 3 jam di belakang) atau seluruh feed macet | Pos disisihkan, tampil abu-abu di peta dengan waktu bacaan terakhirnya. |
| Nilai di luar rentang | Bacaan bukan angka atau di atas 2× Siaga 1 disisihkan; hujan > batas fisik → Tidak diketahui. Level negatif di pos pesisir dianggap wajar (arsip DSDA sampai −226 cm). |
| Database (Supabase) mati | Keputusan dan peringatan Telegram tetap jalan. Tingkat terakhir yang dikirim disimpan di memori. Yang hilang hanya baris riwayat. |
| LLM lambat atau mati | Status tidak terpengaruh. Penjelasan dan analisis 3 agen memakai templat; Telegram selalu memakai teks templat. Chat: model cadangan, lalu 429 `ai_busy`. |
| Model harian tanpa data IMERG | Model bulanan dan aturan lama yang memutuskan. |
| BMKG gagal diambil | Dicatat sebagai data hilang (`null`), bukan "tidak ada peringatan". Kelengkapan turun, jadi status tidak bisa Rendah. Daftar kosong dari BMKG yang berhasil diambil tetap berarti tidak ada peringatan. |
| Manggarai atau kedua pos hulu tidak melapor | Lapisan terlatih memakai tingkat pos itu kemarin, bukan "normal". Status per wilayah juga. Aturan Siaga 1 hanya membaca pos yang melapor sekarang. |

---

## Batasan

- Kurang dari seperempat snapshot banjir mencapai Tinggi. Banjir kecil dan banjir tanpa sinyal hujan atau sungai
  (kiriman dari hulu, pasang laut) sering terlewat.
- Label uji adalah catatan BPBD per kecamatan per hari, bukan pengamatan per jam. Waktu mulai banjir jarang tercatat,
  jadi waktu tunggu (lead time) hanya kasar.
- Lapisan terlatih membaca 14 pos sungai. Tingkat tertinggi dan bagian pos di Siaga dihitung dari pos yang melapor;
  Manggarai dan pos hulu yang hilang memakai tingkat kemarin. Jika kurang dari 8 pos tersedia, aturan lama yang
  memutuskan. Pos baru hanya bekerja lewat aturan pengaman. 6 Nov–6 Des 2026: Kaliduri hilang di 92 % snapshot,
  Karet 42 %; Manggarai dan pos hulu hanya hilang saat seluruh feed kosong (19 dari 2.919 snapshot).
- Kalibrasi peluang belum bisa dibuktikan stabil, juga dengan data leave-one-year-out (lihat di atas). Angka peluang
  adalah urutan risiko, bukan frekuensi pasti.
- Data riwayat langsung (live) baru ada sejak 5 November 2026. Validasi di musim hujan masih berjalan tiap bulan.
- pip-audit (6 Des 2026, `artifacts/reports/dependency_audit.md`): 191 kerentanan di 18 paket menjadi 0 ("No known vulnerabilities found")
  setelah upgrade (FastAPI 0.165 + Starlette 1.10, Pillow 13, python-multipart, certifi, urllib3 dan lainnya). CI
  menjalankan `pip-audit -r requirements.txt` dan `npm audit --omit=dev`.

---

## Menjalankan secara lokal

```bash
# Backend (Python 3.12)
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements-dev.txt  # runtime (requirements.txt) + skrip dan tes
copy .env.example .env            # isi kunci API di .env (jangan di-commit)
uvicorn api.main:app --host 0.0.0.0 --port 8080 --reload

# Frontend (terminal lain; Vite mem-proxy /predict, /api, /healthz, /shelters, /reports, /history → :8080)
cd frontend
npm ci
npm run dev                        # http://localhost:3000
```

Swagger UI: `http://localhost:8080/docs` (lokal saja; di Fly mati kecuali `API_DOCS_ENABLED=true`).

---

## Endpoint utama

| Endpoint | Keterangan |
|---|---|
| `GET /predict/realtime-native` | Status kota, pos, pos yang disisihkan, model harian, penjelasan (dipakai UI) |
| `GET /history/summary?days=7\|14\|30` | Riwayat status, peluang, hujan, dan pita Siaga per pos per hari |
| `GET /history/post` | Tinggi air satu pos selama 2 hari terakhir (grafik di popup peta) |
| `GET /shelters/nearby` | ≤ 20 calon tempat aman terdekat (OSM/InAWARE, tanda BPBD) |
| `POST /api/chat` | Chat Groq, dibatasi per IP; model cadangan, lalu 429 `ai_busy` |
| `GET /reports`, `POST /reports`, `POST /reports/photo` | Laporan warga (6 jam terakhir, tidak mengubah status) |
| `GET /healthz`, `GET /readyz` | Liveness; readiness (Supabase + status model harian) |
| `GET /predict/realtime` | Dipensiunkan (410 Gone) |

---

## Variabel lingkungan

Hanya nama; nilainya ada di `.env` / secret Fly / Vercel dan tidak pernah di-commit.

| Variabel | Fungsi |
|---|---|
| `SUPABASE_URL`, `SUPABASE_KEY` | Snapshot, riwayat, log keputusan, laporan |
| `EARTHDATA_TOKEN` | Hujan IMERG untuk model harian (tanpa ini: model bulanan) |
| `OPENWEATHER_API_KEY` | Cuaca per wilayah |
| `GROQ_API_KEY`, `GROQ_MODEL` | Penjelasan dan chat (`GROQ_MODEL` kosong = `qwen/qwen3.8-27b`) |
| `DAILY_MODEL_ENABLED`, `LEARNED_DECISION_ENABLED` | `false` mematikan model harian / lapisan terlatih |
| `FLOOD_CHRONIC_POSTS` | Ganti daftar pos yang dihitung satu tingkat lebih rendah |
| `FLOOD_IP_RATE_LIMIT`, `FLOOD_CHAT_RATE_LIMIT` | Batas per IP |
| `COMMUNITY_REPORTS_ENABLED`, `COMMUNITY_API_ENABLED` | Laporan warga (default aktif); `/sos`, `/family/*` (default mati) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `TELEGRAM_MIN_LEVEL` | Opsional: peringatan Telegram |
| `INTERNAL_SECRET` | `POST /internal/refresh-snapshot` (cadangan dari GitHub Actions) dan `/metrics` di Fly |
| `CORS_ORIGINS`, `API_DOCS_ENABLED` | Origin tambahan di luar situs dan localhost; dokumentasi API di Fly |
| `VITE_API_BASE_URL`, `VITE_TELEGRAM_URL` (frontend) | URL backend; tautan grup Telegram (opsional) |

---

## Deploy & rollback

- Backend: `flyctl deploy` (app `floodai-8eclra`, region `sin`, satu mesin, `auto_stop_machines = 'off'`).
  Rollback: `flyctl releases`, lalu `flyctl deploy --image <image rilis sebelumnya>`.
- Frontend: Vercel membangun setiap push ke `main`. Rollback: Vercel → Deployments → deploy sebelumnya → *Promote*.
- Mematikan bagian yang bermasalah tanpa deploy: set secret `LEARNED_DECISION_ENABLED=false` atau
  `DAILY_MODEL_ENABLED=false` di Fly (aturan lama yang memutuskan).

---

## Tes & CI

```bash
python -m pytest tests -q        # 750 tes backend
cd frontend && npm test          # 43 tes frontend (node --test)
```

GitHub Actions (`.github/workflows/ci.yml`) menjalankan tes backend, tes frontend, dan build frontend pada setiap
push ke `main`. Tes tidak butuh kunci API: Supabase, LLM, dan scraper di-mock.

---

## Lisensi

MIT
