import { API_BASE } from "./api";

// ─── Offline Knowledge Base ────────────────────────────────────────────────────
// Used when Groq AI is unreachable. Answers should be detailed and actionable.
const OFFLINE_KB = {
  id: {
    evakuasi: `Langkah evakuasi saat banjir datang:
1. Siapkan tas darurat: KTP/KK/SIM, BPJS, buku tabungan (foto/scan di Google Drive), obat rutin, pakaian 3 hari, air minum 1,5L, senter, power bank, uang tunai. Semua dalam kantong plastik kedap air.
2. Matikan listrik di meteran (MCB) dan tutup katup gas sebelum keluar.
3. Beritahu RT/RW setempat dan anggota keluarga titik kumpul.
4. Buka halaman Rute Aman di menu atas dan masukkan alamatmu untuk mendapat rute ke tempat pengungsian.
5. Kalau tidak bisa evakuasi mandiri: hubungi BPBD 117 atau minta bantuan RT/RW.
Jangan menunggu air masuk rumah: kalau sudah Siaga 2 di wilayahmu, mulai persiapan sekarang.`,

    status: `Status banjir Jakarta diperbarui tiap 15 menit dari tinggi air di pos pantau sungai (Dinas SDA DKI), hujan satelit, dan peringatan BMKG.
Cara membacanya di situs ini:
• Kotak status di atas: peluang banjir Rendah, Sedang, Tinggi, atau Sangat tinggi, beserta langkah yang perlu dilakukan
• Cek daerahku: ketik kelurahan atau kecamatan untuk melihat peluang hari ini dan riwayat banjir di sana
• Peta: tiap titik adalah pos pantau air, warnanya sesuai status pos (Normal, Siaga 3, 2, 1). Lingkaran merah adalah area rawan banjir yang sedang aktif
• Lihat detail: ketinggian air tiap pos, cuaca, dan analisis AI
Kalau semua hijau, keadaan tenang. Kalau ada oranye atau merah, cek lebih sering.`,

    wilayah: `Wilayah Jakarta yang paling rawan banjir berdasarkan data historis:

Sangat Rawan:
• Jakarta Utara: Penjaringan (Pluit, Muara Baru), Pademangan, Cilincing. Kombinasi rob + banjir kiriman.
• Jakarta Timur: Jatinegara/Kampung Melayu (aliran Ciliwung dari Bogor), Cakung

Rawan:
• Jakarta Barat: Kalideres (Kali Semanan), Cengkareng, Tambora (Kali Angke)
• Jakarta Selatan: Tebet/Bukit Duri (bantaran Ciliwung), Pesanggrahan, Pasar Minggu

Waspada Saat Hujan Deras:
• Jakarta Pusat: Kemayoran, Sawah Besar (genangan lokal, biasanya cepat surut)

Cek kondisi wilayahmu di peta deFlood.ai atau tanyakan ke RT/RW setempat.`,

    tanda: `Tanda-tanda banjir akan datang. Perhatikan ini:
• Hujan tidak berhenti >30 menit, intensitas makin kencang
• Air selokan/got naik dan warnanya keruh kecoklatan
• Bau tanah basah dan lumpur yang kuat
• Status Katulampa Bogor naik ke Siaga 2 atau 1 (cek di situs BPBD)
• Warga di RT/RW hulu mulai mengungsi
• Ada notifikasi dari BPBD atau alert BMKG di ponsel

Kalau kamu di Jakarta Timur/Selatan: Katulampa Siaga 1 = air tiba di Kampung Melayu dalam 6–8 jam.
Kalau kamu di Jakarta Utara: pantau kondisi pasang laut + intensitas hujan lokal secara bersamaan.
Lihat 2–3 tanda sekaligus? Langsung siapkan tas darurat dan cek rute evakuasi.`,

    shelter: `Titik pengungsian di Jakarta (buka/tutup sesuai kondisi darurat; selalu konfirmasi ke BPBD 117):

Jakarta Utara: GOR Tanjung Priok (Jl. Enggano No.1, Tanjung Priok), SD/SMP Negeri di Kec. Penjaringan, Kantor Kec. Cilincing
Jakarta Barat: GOR Kalideres (Jl. Daan Mogot Km.19, Kalideres), Gedung Serbaguna Kec. Tambora
Jakarta Timur: GOR Cakung, Kantor Walikota Jakarta Timur (Jl. D.I. Panjaitan, Matraman)
Jakarta Selatan: Stadion Lebak Bulus (Kec. Cilandak), Balai Rakyat Kec. Pasar Minggu
Jakarta Pusat: Gedung Walikota Jakarta Pusat (Kec. Menteng), GOR Kemayoran

Cara cepat: buka halaman Rute Aman di menu atas dan masukkan alamatmu untuk mendapat rute ke tempat pengungsian terdekat.
Nomor BPBD Jakarta: 117 (24 jam, tahu tempat pengungsian aktif terkini).`,

    kontak: `Nomor darurat Jakarta, simpan sekarang:
• BPBD Jakarta (Badan Penanggulangan Bencana): 117
• Basarnas (SAR nasional): 115
• Ambulans (Dinkes DKI): 119 atau 112
• Call Center DKI Jakarta: 112
• Dinas SDA (pompa & pintu air): 021-3855555
• PMI Jakarta: 021-3006767
• Posko Banjir Dinas SDA DKI: cek di dsdadki.web.id

Kalau air naik cepat dan tidak bisa evakuasi mandiri: hubungi BPBD 117 dan RT/RW setempat. Koordinasi lewat RT/RW lebih cepat untuk evakuasi lokal.`,

    durasi: `Perkiraan lama banjir bertahan di Jakarta:
• Banjir kilat / genangan lokal (hujan >50mm/jam, tidak ada kiriman): surut 2–6 jam setelah hujan berhenti. Jakarta Pusat biasanya paling cepat.
• Banjir kiriman dari Bogor (via Kali Ciliwung):
  - Katulampa Siaga 3: air tiba di Kampung Melayu ~4–6 jam, genangan 12–24 jam
  - Katulampa Siaga 2: tiba ~5–8 jam, genangan bisa 24–36 jam
  - Katulampa Siaga 1: tiba ~6–8 jam, genangan 24–72 jam atau lebih
• Banjir rob Jakarta Utara (musim pasang Oktober–April): 4–12 jam per siklus, bisa berulang tiap hari
• Banjir campuran (hujan + kiriman + rob sekaligus): terparah, bisa 2–4 hari

Pantau status Katulampa Bogor untuk prakiraan banjir kiriman. Cek peta di situs ini untuk kondisi terkini.`,

    dokumen: `Dokumen penting yang harus diamankan sebelum evakuasi:
• Identitas: KTP, KK, SIM, Paspor
• Kepemilikan: sertifikat tanah/rumah, BPKB kendaraan
• Keuangan: buku tabungan, kartu ATM, kartu kredit
• Kesehatan: BPJS/asuransi, resep obat rutin, catatan golongan darah
• Pendidikan anak: ijazah, rapor (kalau mudah dijangkau)

Cara aman:
1. Foto atau scan semua dokumen, lalu simpan di Google Drive atau kirim ke email sendiri sekarang, sebelum banjir datang
2. Asli masukkan ke plastik zip-lock kedap air, simpan di tas darurat
3. Bawa di badan saat evakuasi, bukan ditinggal di rumah

Kalau sudah keburu banjir: selamatkan diri dulu, dokumen bisa diurus ulang.`,

    cuaca: `Untuk prakiraan cuaca dan hujan Jakarta:
• BMKG resmi: bmkg.go.id atau aplikasi Info BMKG (gratis di Play Store/App Store)
• Prakiraan per kecamatan: cuaca.bmkg.go.id
• Radar cuaca real: iklim.bmkg.go.id/iklim/radar

deFlood.ai menggunakan data cuaca BMKG untuk kondisi per wilayah (lihat Cuaca di bagian Lihat detail, atau cuaca per wilayah di peta), tapi tidak meramal hujan ke depan. Untuk itu, pakai BMKG.

Skala curah hujan yang perlu diwaspadai:
• 0–5 mm/jam: ringan, aman
• 5–20 mm/jam: sedang, pantau selokan
• 20–50 mm/jam: lebat, waspadai genangan
• >50 mm/jam: sangat lebat atau ekstrem, bisa banjir kilat dalam 1–2 jam`,

    pasca: `Yang harus dilakukan setelah banjir surut:

Sebelum masuk rumah:
• Matikan aliran listrik di meteran (MCB) sampai rumah benar-benar kering dan dicek teknisi
• Cek kondisi struktur dari luar: retak dinding, fondasi ambles, atap miring
• Gunakan sepatu bot dan sarung tangan saat masuk

Saat bersih-bersih:
• Buang semua makanan, minuman, obat yang terkena air banjir
• Bersihkan dengan air bersih + disinfektan (campuran air + pemutih 1:9)
• Jemur perabotan dan furnitur minimal 2–3 hari di bawah sinar matahari

Kesehatan:
• Waspadai leptospirosis. Gejalanya demam tinggi, sakit kepala, nyeri otot betis, dan mata merah. Kalau mengalaminya, segera ke Puskesmas
• Waspadai diare, hepatitis A dari air kotor: masak air dulu, cuci tangan pakai sabun
• Anak-anak dan lansia prioritaskan pemeriksaan kesehatan

Laporan kerusakan: hubungi RT/RW, yang akan meneruskannya ke kelurahan untuk pendataan bantuan.`,

    prediksi: `Cara membaca status di deFlood.ai:

Status adalah peluang banjir Jakarta hari ini, diperbarui tiap 15 menit dari:
• Tinggi air di pos pantau sungai (Dinas SDA DKI)
• Hujan satelit NASA (IMERG) beberapa hari terakhir dan hari ini
• Peringatan BMKG
• Model harian per kecamatan, dilatih dengan catatan banjir BPBD 2013–2025

Skala:
• Rendah (hijau): beraktivitas seperti biasa
• Sedang (kuning): belum perlu bersiap, cukup dipantau
• Tinggi (oranye): mulai bersiap, pindahkan dokumen dan barang ke tempat tinggi
• Sangat tinggi (merah): ikuti arahan BPBD, pindah ke tempat aman bila air naik

Siaga 1/2/3 adalah status resmi Dinas SDA untuk satu pos pantau air, bukan status Jakarta.
Catatan: ini perkiraan, bukan kepastian. Gabungkan dengan kondisi di sekitarmu.`,

    pompa: `Infrastruktur banjir Jakarta:
• Jakarta punya 600+ pompa banjir yang dikelola Dinas Sumber Daya Air (SDA) DKI
• Titik pompa utama: Pluit (kapasitas besar), Ancol, Muara Baru, Manggarai, Sunter, Sentiong, Waduk Ria Rio
• Pintu air penting yang dipantau deFlood.ai: Manggarai, Katulampa, Depok, Cengkareng Drain

Kalau ada pompa mati atau saluran mampet di lingkunganmu:
• Lapor ke Call Center DKI: 112
• Lapor ke Dinas SDA: 021-3855555
• Lapor ke RT/RW, yang meneruskannya ke kelurahan dan Sudin SDA setempat

Lihat peta deFlood.ai untuk pos yang airnya sedang naik.`,

    jalan: `Jalan & kawasan rawan banjir di Jakarta:

Jakarta Utara (paling rawan):
• Jl. Pluit Raya, Jl. Muara Baru, Jl. Muara Angke: rob + kiriman, sering 50–150 cm
• Jl. Yos Sudarso (Penjaringan–Pademangan): rob saat pasang tinggi
• Jl. Cilincing Raya, Jl. Kalibaru Timur: bantaran kali, kiriman dari hulu
• Jl. Bandengan Utara/Selatan, Jl. Pademangan Raya

Jakarta Timur:
• Jl. Kampung Melayu Besar: paling cepat tergenang saat banjir kiriman Ciliwung
• Jl. Otista Raya, Jl. Matraman Raya, Jl. D.I. Panjaitan: Jatinegara/Matraman
• Jl. Cipinang Muara: bantaran Kali Cipinang
• Jl. Pulogebang, Jl. Cakung Drain: kiriman dari Bekasi

Jakarta Barat:
• Jl. Daan Mogot Raya (Km.10–Km.20): sering macet + banjir kiriman Semanan
• Jl. Raya Semanan, Jl. Pegadungan: bantaran Kali Semanan
• Jl. Kapuk Raya, Jl. Cengkareng Raya: dekat Kali Angke
• Jl. Kyai Tapa, Jl. S. Parman: Kali Sekretaris

Jakarta Selatan (banjir kiriman Ciliwung):
• Jl. Dr. Saharjo, Jl. Bukit Duri Tanjakan: Tebet, bantaran Ciliwung
• Jl. Pesanggrahan Raya, Jl. Petukangan: bantaran Kali Pesanggrahan
• Jl. Pasar Minggu Raya: genangan sesekali

Relatif Aman:
• Kawasan Sudirman–Thamrin, Senayan/GBK, Menteng (Jl. Imam Bonjol, Jl. Diponegoro)
• Jl. TB Simatupang (JakSel selatan), Jl. Fatmawati, Jl. Ragunan
• Kawasan Monas (Jl. Medan Merdeka): dataran tinggi

Untuk rute yang menghindari area rawan banjir, buka halaman Rute Aman dan masukkan alamat.`,

    web: `deFlood.ai memperkirakan peluang banjir di Jakarta dan membantu mencari jalan yang menghindari area rawan banjir. Halamannya:

Beranda:
• Peluang banjir Jakarta saat ini (Rendah sampai Sangat tinggi) dan apa yang perlu dilakukan
• Cek daerahku: peluang hari ini, riwayat banjir, pos air dan tempat aman terdekat untuk daerah Anda
• Peta pos pantau air dan area rawan banjir yang sedang aktif. Ketuk pos untuk melihat grafik 2 hari terakhir
• Lihat detail: analisis AI, ketinggian air tiap pos, dan cuaca

Rute Aman: jalan dari lokasi Anda ke rumah, tempat aman terdekat, atau alamat lain, yang menghindari area rawan banjir. Bisa dibuka di Google Maps.
Riwayat: status dan hujan hari-hari lalu, dan rekam jejak situs dibandingkan dengan berita banjir.
Laporan: kabar dan foto kondisi air dari warga (belum diverifikasi).
Tentang: cara kerja situs dan seberapa jauh bisa dipercaya.

Saya, Flo, bisa ditanya soal kondisi banjir, daerah rawan, tempat pengungsian, nomor darurat, atau cara membaca situs ini.

Data diperbarui tiap 15 menit dari Dinas SDA DKI, BMKG, OpenWeather, dan hujan satelit NASA.`,

    rtrw: `RT/RW rawan banjir di Jakarta berdasarkan data historis BPBD:

Jakarta Utara, Kec. Penjaringan:
• Kel. Pluit: RT 001–021/RW 001–017 (Muara Baru, Muara Angke; rob + kiriman, paling parah)
• Kel. Pejagalan: RT 001–008/RW 001–003
• Kel. Penjaringan: RT 001–010/RW 001–004

Jakarta Utara, Kec. Pademangan:
• Kel. Pademangan Barat: RT 001–020/RW 001–009 (dekat Kali Sentiong, ~40–80 cm)

Jakarta Utara, Kec. Cilincing:
• Kel. Semper Barat: RT 001–018/RW 001–008 | Kel. Kalibaru: RT 001–012/RW 001–005

Jakarta Timur, Kec. Jatinegara:
• Kel. Kampung Melayu: RT 001–016/RW 001–007 (paling cepat tergenang saat kiriman Ciliwung)
• Kel. Cipinang Muara: RT 001–014/RW 001–006 | Kel. Bidara Cina: RT 001–012/RW 001–005

Jakarta Timur, Kec. Matraman:
• Kel. Utan Kayu Selatan: RT 001–010/RW 001–004 | Kel. Kebon Manggis: RT 001–009/RW 001–004

Jakarta Barat, Kec. Kalideres:
• Kel. Kalideres: RT 001–018/RW 001–008 | Kel. Semanan: RT 001–015/RW 001–006

Jakarta Barat, Kec. Cengkareng:
• Kel. Cengkareng Barat: RT 001–020/RW 001–010 | Kel. Kapuk: RT 001–025/RW 001–011

Jakarta Selatan, Kec. Tebet:
• Kel. Bukit Duri: RT 001–012/RW 001–005 (bantaran Ciliwung, bisa 1–2 meter)
• Kel. Kebon Baru: RT 001–010/RW 001–004

Jakarta Selatan, Kec. Pesanggrahan:
• Kel. Petukangan Utara: RT 001–016/RW 001–007 | Kel. Pesanggrahan: RT 001–014/RW 001–006

Nomor RT/RW adalah rentang: tidak semua nomor di rentang itu selalu terdampak. Yang paling berisiko adalah RT yang langsung di bantaran kali. Cek kondisi aktual ke ketua RT/RW setempat.`,

    landmark: `Status rawan banjir tempat-tempat umum di Jakarta:

Mall / Pusat Perbelanjaan:
Rawan: Pluit Village & Emporium Pluit (Penjaringan; area rob), ITC Roxy Mas (Grogol), Mangga Dua Square (Sawah Besar), Seasons City (Tambora)
Pantau: Mall Ambassador (Tebet, dekat Ciliwung), Ciputra Mall (Grogol Petamburan)
Aman (bangunan tinggi atau drainase baik): Grand Indonesia, Plaza Indonesia, Senayan City, Pondok Indah Mall, Taman Anggrek, Central Park, Lippo Mall Kemang, Kota Kasablanka, MOI Kelapa Gading

Rumah sakit (gedungnya umumnya tinggi meski areanya rawan):
Dekat area rawan: RSUD Koja (Cilincing), RSUD Jatinegara, RS Pelabuhan (Penjaringan)
Aman sebagai rujukan darurat: RSCM (Gambir), RSUD Tarakan (Gambir), RS Carolus (Senen), RSPI Sulianti Saroso (Tanjung Priok), RS Fatmawati (JakSel), RS Budi Kemuliaan (JakPus)

Sekolah (sering jadi posko evakuasi):
SDN Pluit 01–05 (Kec. Penjaringan) · SDN Kampung Melayu 01–03 (Kec. Jatinegara)
SDN Kalideres 01–04 (Kec. Kalideres) · SDN Cengkareng 01–06 (Kec. Cengkareng)
• Hubungi BPBD 117 atau RT/RW untuk status posko aktif saat kejadian

Tempat Lain:
Rawan genangan: Pasar Ikan Muara Baru, Pasar Jatinegara, Pasar Kalideres, Terminal Kalideres, Terminal Pulo Gadung (pantau saat kiriman)
Aman / dataran tinggi: Monas, Senayan/GBK, TMII, Kemang Village, kawasan Sudirman-Thamrin`,

    jarak: `Estimasi jarak dari titik rawan ke tempat pengungsian terdekat (perkiraan; untuk rute akurat buka halaman Rute Aman):

Dari Pluit (Kel. Pluit, JakUt):
• GOR Tanjung Priok (Jl. Enggano No.1): ~4 km, ~10 mnt kendaraan

Dari Pademangan Barat:
• GOR Tanjung Priok: ~3 km, ~8 mnt kendaraan

Dari Kampung Melayu (Kec. Jatinegara):
• Kantor Walikota JakTim: ~4,5 km, ~12 mnt
• GOR Cakung: ~6 km, ~15 mnt

Dari Bukit Duri / Tebet:
• Balai Rakyat Kec. Pasar Minggu: ~3 km, ~8 mnt
• Stadion Lebak Bulus: ~7 km, ~20 mnt

Dari Kalideres (Kel. Kalideres):
• GOR Kalideres (Jl. Daan Mogot Km.19): ~1,5 km, ~5 mnt (paling dekat)

Dari Semanan / Cengkareng Barat:
• GOR Kalideres: ~3–4 km, ~8–10 mnt

Dari Cilincing / Semper Barat:
• Kantor Kec. Cilincing: ~1–2 km, bisa jalan kaki kalau tidak terputus banjir

Dari Cakung:
• GOR Cakung: ~2 km, ~6 mnt

Dari Kemayoran:
• GOR Kemayoran: ~1 km, ~3 mnt

Saat banjir: jalan normal sering terputus. Hubungi BPBD 117 untuk evakuasi pakai perahu atau kendaraan khusus. Untuk rute yang menghindari area rawan banjir, buka halaman Rute Aman di menu atas.`,
  },

  en: {
    evakuasi: `Evacuation steps when flooding starts:
1. Pack an emergency bag: ID, health insurance card, bank book (scan to Google Drive now), meds, 3 days of clothes, 1.5L water, flashlight, power bank, cash. All in waterproof zip-locks.
2. Turn off electricity at the main breaker and close the gas valve.
3. Inform your RT/RW leader and family about your evacuation plan.
4. Open the Safe route page in the top menu and type your address to get a route to the nearest shelter.
5. Can't evacuate alone? Call BPBD at 117. They coordinate boat evacuations in flooded areas.
Don't wait for water to enter your house. If your area is at Siaga 2, start preparing now.`,

    status: `Jakarta's flood status is updated every 15 minutes from the water level at the river posts (Jakarta water agency), satellite rain and BMKG warnings.
How to read it here:
• Status box at the top: the chance of flooding, Low, Medium, High or Very high, with what to do
• Check my area: type a kelurahan or kecamatan to see today's chance and its flood history
• Map: each dot is a water post, coloured by its status (Normal, Siaga 3, 2, 1). Red circles are flood-prone areas that are active now
• See details: the water level at every post, the weather and the AI analysis
All green means things are calm. If you see orange or red, check more often.`,

    wilayah: `Jakarta's most flood-prone areas based on historical data:

High Risk:
• North Jakarta: Penjaringan (Pluit, Muara Baru), Pademangan, Cilincing. Tidal + upstream flooding.
• East Jakarta: Jatinegara/Kampung Melayu (Ciliwung river from Bogor), Cakung

At Risk:
• West Jakarta: Kalideres (Kali Semanan), Cengkareng, Tambora (Kali Angke)
• South Jakarta: Tebet/Bukit Duri (Ciliwung riverside), Pesanggrahan, Pasar Minggu

Watch during heavy rain:
• Central Jakarta: Kemayoran, Sawah Besar (local flooding, usually drains faster)

Check your area on the deFlood.ai map or ask your local RT/RW leader.`,

    tanda: `Warning signs that flooding is coming:
• Rain hasn't stopped for 30+ minutes and is intensifying
• Drains/canals rising and turning murky brown
• Strong smell of wet earth and mud
• Katulampa dam (Bogor) status rising to Siaga 2 or 1 (check BPBD website)
• Neighbors in upstream areas already evacuating
• BPBD notification or BMKG alert on your phone

For East/South Jakarta: Katulampa at Siaga 1 = water arrives at Kampung Melayu in 6–8 hours.
For North Jakarta: watch tidal conditions + local rainfall intensity simultaneously.
See 2–3 signs at once? Start preparing your emergency bag and check evacuation routes.`,

    shelter: `Jakarta emergency shelter locations (open/close based on emergency; always confirm with BPBD 117):

North Jakarta: GOR Tanjung Priok (Jl. Enggano No.1), Penjaringan sub-district schools, Cilincing sub-district office
West Jakarta: GOR Kalideres (Jl. Daan Mogot Km.19), Tambora community hall
East Jakarta: GOR Cakung, East Jakarta City Hall (Jl. D.I. Panjaitan, Matraman)
South Jakarta: Lebak Bulus Stadium (Cilandak), Pasar Minggu community center
Central Jakarta: Central Jakarta City Hall (Menteng), GOR Kemayoran

Fastest way: open the Safe route page from the top menu and enter your address to get a route to the nearest shelter.
BPBD Jakarta: 117 (24 hours, real-time shelter availability).`,

    kontak: `Emergency numbers for Jakarta. Save these now:
• BPBD Jakarta (Disaster Management): 117
• Basarnas (National SAR): 115
• Ambulance (Jakarta Health Office): 119 or 112
• Jakarta Emergency Call Center: 112
• Jakarta water agency, Dinas SDA (pumps and water gates): 021-3855555
• Indonesian Red Cross (PMI Jakarta): 021-3006767

If water is rising fast and you can't evacuate alone: call BPBD 117 and your local RT/RW leader. Local coordination is often faster for neighborhood evacuations.`,

    durasi: `How long flooding typically lasts in Jakarta:
• Flash flooding / local pooling (rain >50mm/h, no upstream): clears 2–6 hours after rain stops. Central Jakarta usually fastest.
• Upstream flooding from Bogor (via Ciliwung River):
  - Katulampa Alert 3: arrives at Kampung Melayu in ~4–6 hrs, flooding lasts 12–24 hrs
  - Katulampa Alert 2: arrives ~5–8 hrs, flooding 24–36 hrs
  - Katulampa Alert 1: arrives ~6–8 hrs, flooding 24–72+ hrs
• Tidal flooding in North Jakarta (Oct–Apr): 4–12 hours per cycle, can repeat daily
• Mixed flooding (rain + upstream + tidal): worst case, can last 2–4 days

Monitor Katulampa dam status for upstream flood predictions. Check the deFlood.ai map for the latest conditions.`,

    dokumen: `Important documents to secure before evacuating:
• Identity: national ID (KTP), family card, driver's license, passport
• Property: land/house certificate, vehicle registration (BPKB)
• Financial: bank books, ATM cards, credit cards
• Medical: BPJS/insurance card, prescription meds, blood type note
• Children: school certificates if easily accessible

How to protect them:
1. Scan or photograph everything, then save it to Google Drive or email it to yourself now, before a flood comes
2. Originals in waterproof zip-lock bags, kept in your emergency bag
3. Carry them on your person when evacuating. Don't leave them in the house

If flooding has already started: save yourself first. Documents can be replaced.`,

    cuaca: `For Jakarta weather forecasts:
• Official BMKG: bmkg.go.id or the Info BMKG app (free on Play Store/App Store)
• Per sub-district forecast: cuaca.bmkg.go.id
• Real-time radar: iklim.bmkg.go.id/iklim/radar

deFlood.ai uses BMKG data for current conditions (see Weather under See details, or the weather on the map), but does not forecast rain. Use BMKG for that.

Rainfall intensity scale to watch:
• 0–5 mm/h: light, safe
• 5–20 mm/h: moderate, watch drains
• 20–50 mm/h: heavy, watch for pooling
• >50 mm/h: very heavy or extreme, flash floods possible within 1–2 hours`,

    pasca: `What to do after flooding recedes:

Before entering your home:
• Keep electricity off at the main breaker until the house is dry and inspected
• Check the structure from outside: cracks in walls, sinking foundation, tilted roof
• Use rubber boots and gloves when entering

During cleanup:
• Throw away ALL food, drinks, and medicine that touched floodwater
• Clean surfaces with water + disinfectant (bleach solution, 1:9 ratio)
• Air out furniture and belongings for 2–3 days in sunlight

Health risks:
• Watch for leptospirosis: high fever, severe headache, muscle pain in the calves and red eyes. If you have these, see a clinic at once
• Diarrhea, Hepatitis A from contaminated water: boil water, wash hands with soap
• Prioritize health checks for children and elderly

Report damage to your RT/RW leader for government assistance registration.`,

    prediksi: `How to read the status on deFlood.ai:

The status is Jakarta's chance of flooding today, updated every 15 minutes from:
• Water levels at the river posts (Jakarta water agency)
• NASA satellite rain (IMERG) over the last days and today
• BMKG warnings
• A daily model per kecamatan, trained on BPBD flood records 2013–2025

Scale:
• Low (green): go about your day
• Medium (yellow): no need to get ready yet, just keep watch
• High (orange): start getting ready, move papers and valuables up high
• Very high (red): follow BPBD, move somewhere safe if the water rises

Siaga 1/2/3 is the Jakarta water agency's official status for one water post, not Jakarta's status.
Note: this is an estimate, not a certainty. Combine it with what you see around you.`,

    pompa: `Jakarta's flood infrastructure:
• 600+ flood pumps managed by the Jakarta water agency (Dinas SDA)
• Major pump stations: Pluit (largest), Ancol, Muara Baru, Manggarai, Sunter, Sentiong, Ria Rio Reservoir
• Critical monitored water gates: Manggarai, Katulampa, Depok, Cengkareng Drain

If a pump is broken or a canal is blocked in your area:
• Report to DKI Emergency: 112
• Report to the Jakarta water agency (Dinas SDA): 021-3855555
• Report to your RT/RW, who pass it on to the kelurahan and the local water office

See the deFlood.ai map for posts where the water is rising.`,

    jalan: `Flood-prone streets and districts in Jakarta:

North Jakarta (highest risk):
• Jl. Pluit Raya, Jl. Muara Baru, Jl. Muara Angke: tidal + upstream, 50–150 cm common
• Jl. Yos Sudarso (Penjaringan–Pademangan): tidal flooding at high tide
• Jl. Cilincing Raya, Jl. Kalibaru Timur: riverbank, upstream flooding
• Jl. Bandengan Utara/Selatan, Jl. Pademangan Raya

East Jakarta:
• Jl. Kampung Melayu Besar: fastest to flood during Ciliwung overflow
• Jl. Otista Raya, Jl. Matraman Raya, Jl. D.I. Panjaitan: Jatinegara/Matraman
• Jl. Cipinang Muara: Kali Cipinang riverside
• Jl. Pulogebang, Jl. Cakung Drain: upstream from Bekasi

West Jakarta:
• Jl. Daan Mogot Raya (Km.10–Km.20): upstream flooding + traffic jams
• Jl. Raya Semanan, Jl. Pegadungan: Kali Semanan riverside
• Jl. Kapuk Raya, Jl. Cengkareng Raya: near Kali Angke
• Jl. Kyai Tapa, Jl. S. Parman: Kali Sekretaris area

South Jakarta (Ciliwung upstream):
• Jl. Dr. Saharjo, Jl. Bukit Duri Tanjakan: Tebet, Ciliwung riverside
• Jl. Pesanggrahan Raya, Jl. Petukangan: Kali Pesanggrahan
• Jl. Pasar Minggu Raya: occasional flooding

Relatively Safe:
• Sudirman–Thamrin corridor, Senayan/GBK, Menteng (Jl. Imam Bonjol, Jl. Diponegoro)
• Jl. TB Simatupang (South Jakarta), Jl. Fatmawati, Jl. Ragunan
• Monas area (Jl. Medan Merdeka): elevated ground

For a route around flood-prone areas, open the Safe route page and enter your address.`,

    web: `deFlood.ai estimates the chance of flooding in Jakarta and helps you find roads around flood-prone areas. Its pages:

Home:
• Jakarta's flood chance right now (Low to Very high) and what to do
• Check my area: today's chance, flood history, and the nearest water posts and safe places for your area
• A map of the water posts and the flood-prone areas that are active now. Tap a post for its last 2 days
• See details: AI analysis, the water level at every post, and the weather

Safe route: a way from where you are to home, the nearest safe place or any address that avoids flood-prone areas. You can open it in Google Maps.
History: the status and rain on past days, and the site's track record against flood news.
Reports: updates and photos of the water from residents (unverified).
About: how the site works and how far to trust it.

You can ask me, Flo, about the flood situation, flood-prone areas, shelters, emergency numbers or how to read this site.

Data updates every 15 minutes from the Jakarta water agency, BMKG, OpenWeather and NASA satellite rain.`,

    rtrw: `Flood-prone RT/RW in Jakarta (based on BPBD historical data):

North Jakarta, Kec. Penjaringan:
• Kel. Pluit: RT 001–021/RW 001–017 (Muara Baru, Muara Angke; tidal + upstream, worst area)
• Kel. Pejagalan: RT 001–008/RW 001–003 | Kel. Penjaringan: RT 001–010/RW 001–004

North Jakarta, Kec. Pademangan:
• Kel. Pademangan Barat: RT 001–020/RW 001–009 (near Kali Sentiong, ~40–80 cm)

North Jakarta, Kec. Cilincing:
• Kel. Semper Barat: RT 001–018/RW 001–008 | Kel. Kalibaru: RT 001–012/RW 001–005

East Jakarta, Kec. Jatinegara:
• Kel. Kampung Melayu: RT 001–016/RW 001–007 (fastest to flood; Ciliwung overflow)
• Kel. Cipinang Muara: RT 001–014/RW 001–006 | Kel. Bidara Cina: RT 001–012/RW 001–005

East Jakarta, Kec. Matraman:
• Kel. Utan Kayu Selatan: RT 001–010/RW 001–004 | Kel. Kebon Manggis: RT 001–009/RW 001–004

West Jakarta, Kec. Kalideres:
• Kel. Kalideres: RT 001–018/RW 001–008 | Kel. Semanan: RT 001–015/RW 001–006

West Jakarta, Kec. Cengkareng:
• Kel. Cengkareng Barat: RT 001–020/RW 001–010 | Kel. Kapuk: RT 001–025/RW 001–011

South Jakarta, Kec. Tebet:
• Kel. Bukit Duri: RT 001–012/RW 001–005 (Ciliwung riverside, can reach 1–2 meters)
• Kel. Kebon Baru: RT 001–010/RW 001–004

South Jakarta, Kec. Pesanggrahan:
• Kel. Petukangan Utara: RT 001–016/RW 001–007 | Kel. Pesanggrahan: RT 001–014/RW 001–006

RT/RW numbers are ranges: not every number in the range floods. Highest risk is RTs directly on riverbanks. Confirm with your local RT/RW leader.`,

    landmark: `Flood risk status of key Jakarta locations:

Malls / Shopping Centers:
At risk: Pluit Village & Emporium Pluit (tidal flooding), ITC Roxy Mas (Grogol), Mangga Dua Square, Seasons City (Tambora)
WATCH: Mall Ambassador (Tebet, near Ciliwung), Ciputra Mall (Grogol)
SAFE (elevated/good drainage): Grand Indonesia, Plaza Indonesia, Senayan City, Pondok Indah Mall, Taman Anggrek, Central Park, Lippo Mall Kemang, Kota Kasablanka, MOI Kelapa Gading

Hospitals (buildings usually elevated even in flood-prone areas):
Near flood zones: RSUD Koja (Cilincing), RSUD Jatinegara, RS Pelabuhan (Penjaringan)
Safe emergency referrals: RSCM (Gambir), RSUD Tarakan, RS Carolus (Senen), RSPI Sulianti Saroso, RS Fatmawati

Schools (often become evacuation shelters):
SDN Pluit 01–05 · SDN Kampung Melayu 01–03 · SDN Kalideres 01–04 · SDN Cengkareng 01–06
• Call BPBD 117 or local RT/RW to confirm which schools are active shelters during flooding

Other Landmarks:
Flood-prone: Pasar Ikan Muara Baru, Pasar Jatinegara, Terminal Kalideres, Terminal Pulo Gadung
Safe / elevated: Monas, Senayan/GBK, TMII, Kemang Village, Sudirman-Thamrin corridor`,

    jarak: `Estimated distances from flood-prone areas to nearest shelters (use the Safe Route page for live routing):

From Pluit (Kel. Pluit, North Jakarta):
• GOR Tanjung Priok (Jl. Enggano No.1): ~4 km, ~10 min by vehicle

From Pademangan Barat:
• GOR Tanjung Priok: ~3 km, ~8 min

From Kampung Melayu (Kec. Jatinegara):
• East Jakarta City Hall: ~4.5 km, ~12 min | GOR Cakung: ~6 km, ~15 min

From Bukit Duri / Tebet:
• Balai Rakyat Pasar Minggu: ~3 km, ~8 min | Lebak Bulus Stadium: ~7 km, ~20 min

From Kalideres:
• GOR Kalideres (Jl. Daan Mogot Km.19): ~1.5 km, ~5 min (closest)

From Semanan / Cengkareng Barat:
• GOR Kalideres: ~3–4 km, ~8–10 min

From Cilincing / Semper Barat:
• Cilincing sub-district office: ~1–2 km, walkable if roads aren't cut off

From Cakung:
• GOR Cakung: ~2 km, ~6 min

From Kemayoran:
• GOR Kemayoran: ~1 km, ~3 min

During flooding: normal roads are often blocked. Call BPBD 117 for boat or special vehicle evacuation. For a route around flood-prone areas, open the Safe route page from the top menu.`,
  },
};

// ─── Offline Matcher ───────────────────────────────────────────────────────────
function _matchOffline(text, lang) {
  const t = text.toLowerCase()
    // typo corrections
    .replace(/bnjir|banjr|bajir/g, "banjir")
    .replace(/\bevak\w*/g, "evakuasi")
    .replace(/kmna|kemaa|kemane/g, "kemana")
    .replace(/gmn|gmna|bgmn/g, "gimana")
    .replace(/klo|kl\b/g, "kalau")
    .replace(/hrs\b/g, "harus")
    .replace(/skrg|skrang/g, "sekarang")
    .replace(/tlp|tlpon|telpn/g, "telepon")
    .replace(/pasca|abis banjir|sesudah banjir/g, "setelah banjir")
    .replace(/skor risiko|scr risiko/g, "skor")
    .replace(/web(site|app)?|aplikasi|app\b|fitur/g, "website")
    // Jakarta wilayah abbreviations
    .replace(/\bpik\b/g, "pluit penjaringan")
    .replace(/\bjak[\s-]?ut\b|\bjakut\b/g, "jakarta utara")
    .replace(/\bjak[\s-]?bar\b|\bjakbar\b/g, "jakarta barat")
    .replace(/\bjak[\s-]?tim\b|\bjaktim\b/g, "jakarta timur")
    .replace(/\bjak[\s-]?sel\b|\bjaksel\b/g, "jakarta selatan")
    .replace(/\bjak[\s-]?pus\b|\bjakpus\b/g, "jakarta pusat")
    // area / kecamatan informal
    .replace(/\bkampmel\b|\bkamp[\s.]?mel\b|\bk[\s.]melayu\b/g, "kampung melayu")
    .replace(/\bkalder\b|\bkalidrs\b/g, "kalideres")
    .replace(/\bpenjar\b|\bpenjrng\b/g, "penjaringan")
    .replace(/\bcengkrng\b|\bcengkrg\b/g, "cengkareng")
    .replace(/\bpadam\b|\bpdmgn\b/g, "pademangan")
    .replace(/\bmangdu\b/g, "mangga dua")
    .replace(/\bkalgading\b|\bkel[\s.]gading\b/g, "kelapa gading")
    .replace(/\btpi\b/g, "tanjung priok");
  const kb = OFFLINE_KB[lang] ?? OFFLINE_KB.id;

  // Street / road names
  if (t.includes("jalan") || t.includes("jl.") || /\bjl\s+[a-z]/.test(t) || t.includes("street") || t.includes("road") || t.includes("kawasan") || t.includes("perumahan") || t.includes("komplek") || t.includes("kali ") || t.includes("sungai")) return kb.jalan;
  // Website / app explanation
  if (t.includes("website") || t.includes("ini apa") || t.includes("cara pakai") || t.includes("cara baca") || t.includes("penjelasan") || t.includes("explain") || t.includes("what is") || t.includes("how does") || t.includes("fitur")) return kb.web;
  // Flood duration / Katulampa
  if (t.includes("berapa lama") || t.includes("lamanya") || t.includes("lama nya") || t.includes("kapan surut") || t.includes("how long") || t.includes("durasi") || t.includes("katulampa")) return kb.durasi;
  // Distances to shelters
  if (t.includes("berapa jauh") || t.includes("jarak") || t.includes("how far") || t.includes("distance") || t.includes("dekat") || t.includes("km dari") || t.includes("menit dari") || t.includes("berapa menit")) return kb.jarak;
  // Landmarks (mall, school, hospital, etc.)
  if (t.includes("mall") || t.includes("plaza") || t.includes("rs ") || t.includes("rumah sakit") || t.includes("puskesmas") || t.includes("sekolah") || t.includes("sdn") || t.includes("smpn") || t.includes("sman") || t.includes("pasar") || t.includes("terminal") || t.includes("hospital") || t.includes("school") || t.includes("landmark")) return kb.landmark;
  // RT/RW numbered data
  if (/\brt\b|\brw\b|rt\/rw|nomor rt|rukun tetangga/.test(t) || t.includes("rt 0") || t.includes("rw 0")) return kb.rtrw;
  // Wilayah / area / kecamatan general
  if (t.includes("wilayah") || t.includes("kecamatan") || t.includes("kelurahan") || t.includes("mana yang rawan") || t.includes("area") || t.includes("daerah") || t.includes("district")) return kb.wilayah;
  // Evacuation / where to go
  if (/kemana|harus kemana|pergi ke mana|ke mana/.test(t) || t.includes("evakuasi") || t.includes("evacuati") || t.includes("bawa") || t.includes("tas darurat") || t.includes("langkah") || t.includes("steps") || t.includes("pack") || t.includes("bring")) return kb.evakuasi;
  // Status / current conditions
  if (t.includes("status") || t.includes("sekarang") || t.includes("current") || t.includes("kondisi") || t.includes("condition") || t.includes("aman") || t.includes("safe")) return kb.status;
  // Warning signs
  if (t.includes("tanda") || t.includes("sign") || t.includes("gejala") || t.includes("ciri") || t.includes("akan datang") || t.includes("coming") || t.includes("mau banjir")) return kb.tanda;
  // Shelter locations
  if (t.includes("shelter") || t.includes("pengungsian") || t.includes("tempat aman") || t.includes("refuge") || t.includes("lokasi") || t.includes("kemana")) return kb.shelter;
  // Emergency contacts
  if (t.includes("kontak") || t.includes("contact") || t.includes("nomor") || t.includes("telepon") || t.includes("hubungi") || t.includes("call") || t.includes("phone") || t.includes("darurat")) return kb.kontak;
  // Documents
  if (t.includes("dokumen") || t.includes("document") || t.includes("surat") || t.includes("amankan") || t.includes("berkas") || t.includes("ktp") || t.includes("secure")) return kb.dokumen;
  // Weather / forecast
  if (t.includes("cuaca") || t.includes("weather") || t.includes("prakiraan") || t.includes("forecast") || t.includes("hujan") || t.includes("rain") || t.includes("bmkg") || t.includes("mm")) return kb.cuaca;
  // Post-flood
  if (t.includes("setelah banjir") || t.includes("after flood") || t.includes("surut") || t.includes("bersih") || t.includes("pasca") || t.includes("sakit") || t.includes("leptospir") || t.includes("cleanup")) return kb.pasca;
  // Risk score / how to read
  if (t.includes("skor") || t.includes("score") || t.includes("siaga") || t.includes("waspada") || t.includes("prediksi") || t.includes("akurasi") || t.includes("model")) return kb.prediksi;
  // Pumps / infrastructure
  if (t.includes("pompa") || t.includes("pump") || t.includes("drainase") || t.includes("drainage") || t.includes("saluran") || t.includes("pintu air") || t.includes("dsdadki")) return kb.pompa;
  // Jakarta location keyword fallback — catches questions like "banjir di pik?" or "pluit aman?"
  // after abbreviation normalization above (e.g. "pik" → "pluit penjaringan")
  if (/\b(penjaringan|pluit|pademangan|cilincing|kalideres|cengkareng|tambora|grogol|kampung melayu|jatinegara|matraman|cakung|kramat jati|tebet|pesanggrahan|pasar minggu|kemayoran|sawah besar|tanjung priok|sunter|kelapa gading|ancol|muara baru|muara angke|kapuk|semanan|bukit duri|cipinang|mangga dua)\b/.test(t)) return kb.wilayah;
  return null;
}

function compactStations(stations = []) {
  return stations
    .filter(Boolean)
    .slice()
    .sort((a, b) => (b.ratio ?? 0) - (a.ratio ?? 0))
    .slice(0, 6)
    .map((s) => ({
      nama: s.nama,
      lokasi: s.lokasi,
      wilayah: s.wilayah_jakarta,
      status_siaga: s.status_siaga,
      ratio: s.ratio,
      tinggi_air: s.tinggi_air,
    }));
}

function compactWilayahSummary(wilayahSummary = []) {
  return wilayahSummary
    .filter(Boolean)
    .slice(0, 6)
    .map((w) => ({
      wilayah: w.wilayah,
      worst_status: w.worst_status,
      worst_rank: w.worst_rank,
      tma_count: w.tma_count,
      forecast: (w.forecast ?? []).slice(0, 3).map((f) => ({
        local_datetime: f.local_datetime,
        weather_desc: f.weather_desc,
        tmin: f.tmin,
        tmax: f.tmax,
        humin: f.humin,
        humax: f.humax,
      })),
    }));
}

function buildAgentContext(riskContext = {}) {
  return {
    level: riskContext.level,
    riskScore: riskContext.riskScore,
    rainfall: riskContext.rainfall,
    rainfallAcc3h: riskContext.rainfallAcc3h,
    rainfallAcc6h: riskContext.rainfallAcc6h,
    rainfallTrendMmH: riskContext.rainfallTrendMmH,
    humidity: riskContext.humidity,
    temperature: riskContext.temperature,
    waterLevelRatio: riskContext.waterLevelRatio,
    waterLevelDelta: riskContext.waterLevelDelta,
    bmkgAlerts: riskContext.bmkgAlerts,
    snapshotFetchedAt: riskContext.snapshotFetchedAt,
    tmaStationsActive: riskContext.tmaStationsActive,
    recommendedActions: (riskContext.recommendedActions ?? []).slice(0, 3),
    stations: compactStations(riskContext.stations ?? []),
    wilayahSummary: compactWilayahSummary(riskContext.wilayahSummary ?? []),
  };
}

export async function sendToFloodAgent(message, history = [], riskContext = {}, lang = "id") {
  const context = buildAgentContext(riskContext);

  const controller = new AbortController();
  const chatTimer = setTimeout(() => controller.abort(), 28000);
  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        history: history.map((m) => ({ role: m.role, content: m.content })),
        context,
        lang,
      }),
      signal: controller.signal,
    });

    if (res.ok) {
      const data = await res.json();
      const reply = data.reply ?? data.content;
      if (reply) return { success: true, reply, isAI: true };
    }
    if (res.status === 429) {
      // Groq's per-minute quota (or the per-IP limit): busy for a moment, not offline.
      const offline = _matchOffline(message, lang);
      const busy = lang === "en"
        ? "The AI is busy right now (too many questions this minute). Try again in about a minute. Emergencies: BPBD 117 · Basarnas 115."
        : "AI sedang sibuk (terlalu banyak pertanyaan dalam satu menit). Coba lagi sekitar satu menit lagi. Darurat: BPBD 117 · Basarnas 115.";
      return { success: Boolean(offline), reply: offline || busy, isAI: false, busy: true };
    }
    console.warn("[deFlood] chat backend returned", res.status);
  } catch (err) {
    console.warn("[deFlood] chat backend unreachable:", err?.message ?? err);
  } finally {
    clearTimeout(chatTimer);
  }

  const offline = _matchOffline(message, lang);
  if (offline) return { success: true, reply: offline, isAI: false };

  const generic = lang === "en"
    ? "I'm offline right now. For emergencies: BPBD 117 · Basarnas 115 · Ambulance 119.\nYou can ask about: flood-prone areas by kecamatan, shelter locations, evacuation steps, how long flooding lasts, emergency contacts, or how to use this website."
    : "AI lagi offline. Darurat: BPBD 117 · Basarnas 115 · Ambulans 119.\nCoba tanya: wilayah/kecamatan rawan banjir, lokasi shelter, langkah evakuasi, berapa lama banjir berlangsung, kontak darurat, atau penjelasan fitur website ini.";
  return { success: false, reply: generic, isAI: false };
}

export const quickReplies = [
  "Kondisi banjir Jakarta sekarang?",
  "Harus pergi ke mana kalau banjir?",
  "Apa yang harus dibawa saat evakuasi?",
  "Nomor darurat yang harus dihubungi?",
];
