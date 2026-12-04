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
   - data rusak → Tidak diketahui;
   - pos di Siaga 1 → Sangat tinggi;
   - pos di Siaga 2+ yang naik > 10 % batas Siaga 1 dalam satu bacaan → Sangat tinggi;
   - peringatan BMKG parah → minimal Tinggi.
5. Tanpa data model harian, hierarki aturan lama dan model bulanan (`models/realtime_native_bundle/`) yang memutuskan.
   Status naik langsung, tetapi turun baru setelah dua snapshot lebih rendah berturut-turut.

Halaman: Beranda · Rute Aman · Riwayat · Laporan · Tentang. Dwibahasa ID/EN, mode terang/gelap, responsif dari 320 px,
panduan 13 langkah (tombol "?").

---

## Evaluasi (jujur)

Uji per tahun: tahun 2019, 2020, 2021, dan 2025 masing-masing diuji dengan model yang dilatih hanya pada tahun
sebelumnya. Label: banjir BPBD di salah satu kecamatan hari itu. Snapshot lag 1.

| | Aturan lama | Lapisan terlatih |
|---|---|---|
| ROC-AUC | 0,694 | 0,789 |
| Tinggi: presisi / recall | 0,73 / 0,13 | 0,77 / 0,23 |
| Sangat tinggi: presisi / recall | 0,76 / 0,05 | 0,83 / 0,12 |

- Model harian per kecamatan: ROC-AUC 0,836 (2023–2025, lag 1).
- Uji di luar waktu 2026 (hari banjir dari berita): ROC-AUC 0,844, tetapi jumlah hujan 7 hari saja memberi 0,821.
  Selisihnya tidak bermakna.
- Banjir kecil sering terlewat. Banjir tanpa sinyal hujan (kiriman dari hulu, pasang laut) juga tidak tertangkap.
- Rekam jejak di halaman Riwayat: status yang benar-benar ditampilkan situs dibandingkan berita banjir detik.com yang
  mengutip BPBD. Perbarui tiap bulan:
  `python scripts/fetch_news_flood_days.py --start 2026-01 --end <bulan> --out data/processed/news_flood_reports_2026.csv`,
  lalu `python scripts/build_flood_reports.py`, lalu commit `frontend/src/data/floodReports.json`.

Laporan lengkap ada di `artifacts/reports/` (`decision_layer.md`, `daily_live_model.md`,
`news_2026_retrospective.md`, `live_validation.md`). Riwayat temuan dan batasan ada di [`CLAUDE.md`](CLAUDE.md).
[`context.md`](context.md) menggambarkan keadaan 24 Oktober 2026, sebelum model harian dan lapisan terlatih.

---

## Menjalankan secara lokal

```bash
# Backend (Python 3.12)
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # isi kunci API di .env (jangan di-commit)
uvicorn api.main:app --host 0.0.0.0 --port 8080 --reload

# Frontend (terminal lain; Vite mem-proxy /predict, /api, /healthz, /shelters, /reports, /history → :8080)
cd frontend
npm ci
npm run dev                        # http://localhost:3000
```

Swagger UI: `http://localhost:8080/docs`.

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
| `INTERNAL_SECRET` | `POST /internal/refresh-snapshot` (cadangan dari GitHub Actions) |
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
python -m pytest tests -q        # 699 tes backend
cd frontend && npm test          # 42 tes frontend (node --test)
```

GitHub Actions (`.github/workflows/ci.yml`) menjalankan tes backend, tes frontend, dan build frontend pada setiap
push ke `main`. Tes tidak butuh kunci API: Supabase, LLM, dan scraper di-mock.

---

## Lisensi

MIT
