# deFlood.ai v1.0.4 — 6 Desember 2026

Pengerasan kecil, tanpa fitur baru.

- Server hanya menjawab nama host-nya sendiri (`floodai-8eclra.fly.dev`, localhost). Host lain mendapat 400.
  `/healthz` tetap menjawab apa pun host-nya, untuk health check Fly. `ALLOWED_HOSTS` bisa mengganti daftarnya.
- CI juga berjalan tiap Senin, jadi pip-audit dan npm audit menangkap kerentanan baru walau tidak ada push.
- Cadangan riwayat live: `scripts/backup_snapshot_store.py` menyimpan seluruh tabel `realtime_snapshot_store` ke
  `data/raw/backup/` (per bulan, gzip). Tugas bulanan menjalankannya. 6 Des: 6.100 baris, 7,3 MB.
- Pemeriksaan: 750 tes backend lulus.

# deFlood.ai v1.0.3 — 6 Desember 2026

Audit dan pengerasan, tanpa fitur baru.

- Gagal aman (fail-safe): sumber yang gagal dulu tiba sebagai `{}` atau `[]` dan dihitung ada.
  - Feed pos kosong atau data lebih dari 60 menit memberi **Rendah**. Sekarang status itu menjadi **Tidak diketahui**.
  - Scheduler tidak lagi menyimpan snapshot yang seluruhnya kosong.
  - Gagal menyimpan ke Supabase atau membaca status Telegram tidak lagi menghentikan keputusan dan alarmnya.
  - Pos dengan bacaan bukan angka disisihkan, tidak membuat server galat.
  - 6 Nov–6 Des 2026: 19 dari 2.918 snapshot punya feed pos kosong, 17 punya data cuaca kosong.
- BMKG yang gagal diambil dicatat sebagai hilang (menurunkan kelengkapan data), bukan "tidak ada peringatan".
- Lapisan terlatih: Manggarai atau pos hulu yang hilang memakai tingkat kemarin, bukan normal. Wilayah tanpa pos
  yang melapor memakai tingkat kemarin, tetapi tidak memicu aturan Siaga 1.
- Pemetaan kelurahan: 32 kelurahan dipindah ke kota kecamatannya (BPBD mencatat mis. Tebet di Jakarta Barat).
  Jumlah kejadian tidak berubah, jadi model tidak dilatih ulang.
- Kalibrasi dicoba lagi (Platt dan isotonic pada skor leave-one-year-out tahun sebelumnya). Peluang yang dilayani
  tetap terbaik (ROC-AUC 0,789, Brier 0,145), jadi tetap tanpa kalibrasi.
- Keamanan:
  - CORS dengan daftar asal yang diizinkan; `/docs` dan `/metrics` tertutup di Fly; pemeriksaan kunci waktu-konstan;
    CSP dan header lain di `frontend/vercel.json`.
  - `requirements.txt` kini hanya paket runtime (yang dipasang Dockerfile); alat skrip dan tes ada di
    `requirements-dev.txt`.
  - Upgrade: FastAPI 0.165.2 + Starlette 1.10.0, Pillow 13.0.0, python-multipart 0.0.34, certifi, urllib3, requests,
    anyio, cryptography, PyJWT, filelock, multidict, h2/hpack, fsspec. pip-audit: 191 kerentanan di 18 paket menjadi
    0 ("No known vulnerabilities found").
  - CI menjalankan `pip-audit -r requirements.txt` dan `npm audit --omit=dev`.
- Pengawas (watchdog): workflow `refresh-snapshot.yml` gagal (GitHub mengirim email) bila snapshot lebih dari 60 menit
  atau refresh model harian lebih dari 90 menit.
- Pemeriksaan: 746 tes backend dan 43 tes frontend lulus.

# deFlood.ai v1.0.2 — 6 Desember 2026

Perbaikan bug, tanpa fitur baru.

- Status sempat **Tinggi** sesaat setelah tengah malam (00.07 WIB pada 4 dan 5 Des 2026; 5 Des masih Tinggi pada
  00.22 karena status menunggu dua bacaan lebih rendah sebelum turun). Sebabnya: model harian hanya melayani
  perkiraan bertanggal hari ini. Begitu tanggal WIB berganti, perkiraan kemarin ditolak sampai refresh 30 menit
  berikutnya, sehingga status memakai model bulanan cadangan.
  - Snapshot pertama di hari baru sekarang menghitung model harian dulu (`daily_model.day_changed`).
  - Model harian juga dihitung tepat setelah tengah malam WIB (17.00 UTC).
  - Riwayat 4 dan 5 Des tetap mencatat apa yang tampil saat itu.
  - Riwayat memberi 4 Des catatan galat sistem (tidak dinilai di Rekam jejak). Hari yang puncaknya datang dari model
    bulanan cadangan tidak lagi dijelaskan sebagai aturan keselamatan (pos naik cepat atau BMKG).
- Rekam jejak: berita diambil 6 Des 02.35 WIB, tidak ada laporan banjir 3-4 Des. Berita yang diambil sebelum 12.00 WIB
  kini hanya menilai sampai dua hari sebelumnya, karena banjir malam hari (5 Des, Kali Krukut) biasanya baru
  diberitakan esok paginya.
- Pemeriksaan: 701 tes backend dan 42 tes frontend lulus.

# deFlood.ai v1.0.1 — 4 Desember 2026

Satu tambahan setelah freeze, atas permintaan: bukti dari luar situs, bukan angka internal.

- Riwayat punya kartu **Rekam jejak**: status yang benar-benar ditampilkan situs tiap hari dibandingkan berita
  banjir detik.com yang mengutip BPBD DKI.
  - Hari banjir ditampilkan dengan level situs dan selisih waktunya terhadap berita pertama.
  - Hari dengan galat sistem yang sudah diperbaiki tidak dinilai.
  - Banjir lanjutan dari hari sebelumnya tidak diberi selisih waktu.
  - Hari setelah pengecekan berita terakhir ditandai "belum dicek".
  - Kalender memberi titik biru pada hari yang ada beritanya; hari yang dipilih menautkan artikelnya.
- Hasil 30 hari sampai 3 Des 2026: banjir diberitakan pada 4 hari.
  - 24 dan 27 Nov tidak dinilai (galat sistem).
  - 1 Des: Sangat tinggi sejak 16.13 WIB, 3,8 jam sebelum Kali Krukut meluap pukul 20.00 WIB menurut BPBD
    (4,7 jam sebelum berita pertama). Warga Pondok Labu menyebut air sudah masuk sejak sore, tanpa jam.
  - Bila artikel menyebut jam banjir mulai, selisih waktu diukur dari jam itu (`ONSET` di `build_flood_reports.py`,
    dibaca manual); selain itu dari jam berita pertama.
  - 2 Des: banjir yang sama berlanjut.
  - Dari 9 hari Tinggi ke atas, 2 ada beritanya dan 7 adalah galat sistem yang sudah diperbaiki.
- Perbaikan: `fetch_news_flood_days.py` memakai ulang halaman pencarian November yang disimpan 25 Nov, sehingga
  26–30 Nov belum pernah dicek. Halaman bulan yang belum selesai sekarang diambil ulang.
  - Ternyata ada banjir kecil pada 24 Nov (3 RT Cibubur/Pekayon, Kali Cipinang). Sebelumnya hari itu dianggap tanpa banjir.
  - Ada juga banjir rob di Muara Angke pada 27 Nov.
- 12 Nov (Katulampa 2 terbaca 540 cm) ditambahkan ke daftar galat sistem.
- Pemeriksaan: 42 tes frontend dan build lulus; dicek dengan klik sungguhan di 1280 px dan 375 px, juga di production.
- Pembaruan bulanan: `fetch_news_flood_days.py --start 2026-01 --end <bulan>`, lalu `build_flood_reports.py`, lalu
  commit `frontend/src/data/floodReports.json` dan push.

# deFlood.ai v1.0 — 3 Desember 2026

Produk akhir skripsi. Mulai versi ini tidak ada eksperimen atau fitur baru, hanya perbaikan bug.

## Yang dilayani
- Peluang banjir Jakarta tiap 15 menit dalam empat tingkat: Rendah, Sedang, Tinggi, Sangat tinggi.
  - Sumbernya lapisan keputusan terlatih (monoton XGBoost) di belakang aturan pengaman: Siaga 1, kenaikan cepat
    di pos Siaga 2+, dan BMKG.
- Model harian per kecamatan dari hujan satelit NASA IMERG Early, diperbarui tiap 30 menit.
  Tanpa model ini, aturan lama dan model bulanan yang memutuskan.
- Halaman:
  - Beranda: status, Cek daerahku, peta pos dengan grafik 2 hari, alasan keputusan;
  - Rute Aman;
  - Riwayat (7/14/30 hari);
  - Laporan warga;
  - Tentang.
- Chat AI (Groq) hanya menjelaskan dan tidak menentukan status.

## Angka utama (uji per tahun 2019–2021 + 2025, lag 1)
- ROC-AUC 0,789; aturan lama 0,694.
- Tinggi: presisi 0,77, recall 0,23 (aturan lama: 0,73 dan 0,13).
- Sangat tinggi: presisi 0,83, recall 0,12 (aturan lama: 0,76 dan 0,05).
- Uji 2026 (berita): ROC-AUC 0,844 vs. hujan 7 hari 0,821; selisihnya tidak bermakna.

## Batasan yang diketahui
- Banjir kecil dan banjir tanpa sinyal hujan (kiriman dari hulu, pasang laut) sering terlewat.
- Pos yang baru masuk feed DSDA tidak dibaca lapisan terlatih; pos itu hanya bekerja lewat aturan pengaman.
- Kuota gratis Groq cukup untuk sekitar 4–8 pertanyaan chat per menit.
- Refresh cadangan dari GitHub Actions butuh secret `INTERNAL_SECRET` dan `REFRESH_URL`. Keduanya belum diisi.

## Perbaikan dalam pemeriksaan rilis
- Riwayat tidak lagi menyebut pos pompa (Pompa RW 01 Semanan) sebagai penyebab Siaga 1.
- Peta tidak lagi melempar galat saat halaman ditinggal dengan popup pos masih terbuka.
- Tentang dan Riwayat memakai angka lapisan terlatih yang sekarang dilayani:
  - ROC-AUC 0,789;
  - Tinggi: presisi 77 %, recall 23 %;
  - Sangat tinggi: presisi 83 %;
  - ambang Sangat tinggi 79 %.
- README ditulis ulang untuk v1.0. Proxy dev Vite sekarang meneruskan `/history`.

## Pemeriksaan
- 699 tes backend, 40 tes frontend, dan build frontend lulus.
- Uji black-box di production dengan klik sungguhan di layar 1280 px dan 375 px, tanpa scroll ke samping:
  - Beranda: Cek daerahku, popup pos, grafik, detail keputusan;
  - Rute Aman: alamat, tempat aman, rute jalan kaki;
  - Riwayat: kalender dan detail hari;
  - Laporan, Tentang, chat, panduan, EN, mode gelap.

## Rollback
- Backend: `flyctl releases -a floodai-8eclra`, lalu `flyctl deploy -a floodai-8eclra --image <image rilis sebelumnya>`.
- Frontend: Vercel → Deployments → deploy sebelumnya → *Promote to Production*.
- Tanpa deploy: secret Fly `LEARNED_DECISION_ENABLED=false` atau `DAILY_MODEL_ENABLED=false`.
  Dengan itu, hierarki aturan lama yang memutuskan.
