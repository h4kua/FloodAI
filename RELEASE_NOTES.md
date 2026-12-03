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
