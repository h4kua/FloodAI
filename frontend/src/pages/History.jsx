/* ── Riwayat — what the site said over the last days, one tile per day ─────
   Backend /history/summary (services/history_service.py): the decision log (one row per 15-minute refresh), the
   satellite rain per day and each river post's highest Siaga band per day. Tap a day for its detail; the long
   chart and the post table sit under "Lebih rinci". Rows before the server logged its own decisions were replayed
   from the stored snapshots with the current models.
*/
import { useEffect, useMemo, useState } from "react";
import { useApp } from "../lib/appContext";
import { API_BASE } from "../lib/api";
import { LEVEL_COLOR, formatChance, formatWibAt } from "../lib/dashboardHelpers";
import { TimeLine } from "../components/charts";
import LoadingSpinner from "../components/LoadingSpinner";
import { firstAt, leadMinutes, trackRecord } from "../lib/trackRecord";
import floodReports from "../data/floodReports.json";

const RANGES = [7, 14, 30];
const TELEGRAM_URL = (import.meta.env.VITE_TELEGRAM_URL ?? "").trim();
const LEVELS = ["SAFE", "PRE_ALERT", "WARNING", "DANGER"];
const RANK = { SAFE: 0, PRE_ALERT: 1, WARNING: 2, DANGER: 3 };
const NAMES = {
  id: { SAFE: "Rendah", PRE_ALERT: "Sedang", WARNING: "Tinggi", DANGER: "Sangat tinggi" },
  en: { SAFE: "Low", PRE_ALERT: "Medium", WARNING: "High", DANGER: "Very high" },
};
// The learned layer's chance at which it raises each level; a level above what the chance reached was set by a
// safety rule (a post at Siaga 1, water rising fast on a high post, or a BMKG warning). Lag-1 thresholds of
// models/daily_bundle/decision_layer.json (retrained 3 Dec 2026, 5.5 h rain cutoff).
const LEVEL_FROM = { PRE_ALERT: 0.203, WARNING: 0.6475, DANGER: 0.788 };
const BAND_COLOR = ["var(--safe)", "var(--wsp)", "var(--s2)", "var(--s1)"];
const BAND_NAME = ["Normal", "Siaga 3", "Siaga 2", "Siaga 1"];
const CHART_NOTE = {
  id: "Cara membaca grafik: garisnya adalah peluang ada genangan di setidaknya satu kecamatan Jakarta. Garis mendatar menandai batas tiap status. Bagian berwarna menandai jam saat aturan keselamatan menaikkan status, dan pita di bawah adalah status yang tampil di situs.",
  en: "How to read the chart: the line is the chance of some flooding in at least one Jakarta district. The flat lines mark where each status starts. Coloured blocks mark the hours a safety rule raised the status, and the band at the bottom is the status the site showed.",
};

// Days whose recorded status is known to be wrong, with the reason: shown under the day instead of rewriting the log.
const GATE_NOTE = {
  id: "Status Sangat tinggi tanggal ini salah. Pintu air Jembatan Merah dibuka-tutup, dan situs mengira air sungai naik cepat. Sudah kami perbaiki 30 Nov.",
  en: "The Very high status on this date was wrong. The Jembatan Merah gate was opened and closed, and the site took it for a fast river rise. We fixed it on 30 Nov.",
};
const KNOWN_ISSUES = {
  "2026-11-27": GATE_NOTE,
  "2026-11-28": GATE_NOTE,
  "2026-11-30": GATE_NOTE,
  "2026-11-29": {
    id: "Status sempat Tinggi sebentar karena data hujan dari satelit NASA terputus, jadi situs memakai cara hitung cadangan yang lebih kasar. Tidak ada laporan banjir. Sudah kami perbaiki 30 Nov.",
    en: "The status was briefly High because the rain data from NASA's satellite broke off, so the site fell back on a rougher way of counting. No flood was reported. We fixed it on 30 Nov.",
  },
  "2026-12-04": {
    id: "Status Tinggi pukul 00.07 WIB salah: saat ganti hari, perkiraan harian belum dihitung ulang. Tidak ada laporan banjir. Sudah kami perbaiki 6 Des.",
    en: "The High status at 00:07 WIB was wrong: at the change of day the daily forecast had not been recomputed yet. No flood was reported. We fixed it on 6 Dec.",
  },
  "2026-11-12": {
    id: "Status Sangat tinggi tanggal ini salah. Alat ukur di pos Katulampa 2 sempat mencatat 540 cm, padahal biasanya di bawah 2 cm. Angka yang tidak masuk akal seperti ini sekarang diabaikan.",
    en: "The Very high status on this date was wrong. The gauge at Katulampa 2 once read 540 cm, where it usually reads under 2 cm. Readings that make no sense like this are now ignored.",
  },
  "2026-11-24": {
    id: "Status Sangat tinggi tanggal ini sebagian besar salah: kenaikan kecil di Katulampa dikira banjir kiriman dari hulu. Sudah kami perbaiki 25 Nov. Meski begitu, hari itu memang ada banjir kecil di 3 RT di Jakarta Timur.",
    en: "The Very high status on this date was mostly wrong: a small rise at Katulampa was taken for a flood coming down from upstream. We fixed it on 25 Nov. Still, a small flood did hit 3 RT in East Jakarta that day.",
  },
  "2026-11-25": {
    id: "Status Sangat tinggi sampai pukul 09.35 WIB salah karena masalah yang sama, dan sudah kami perbaiki. Setelah itu statusnya Sedang.",
    en: "The Very high status until 09:35 WIB came from the same problem, which we have fixed. After that it was Medium.",
  },
};

const wibKey = (ts) => new Date(ts).toLocaleDateString("sv-SE", { timeZone: "Asia/Jakarta" });
const keyDate = (key) => new Date(`${key}T12:00:00+07:00`);
const fmt = (key, isId, opts) => keyDate(key).toLocaleDateString(isId ? "id-ID" : "en-GB", { timeZone: "Asia/Jakarta", ...opts });
const mm = (v) => (v == null ? "–" : `${Math.round(v)} mm`);
const shortPost = (name) => (name || "").replace(/^(P\.A\.|P\.S\.|Pompa|Rumah Pompa|Bendung\.?)\s*/i, "").replace(/\s+\d+$/, "");

const WEEKDAYS = { id: ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"], en: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] };
/** Monday-first column of a WIB day (0 = Monday). */
const weekdayCol = (key) => (keyDate(key).getUTCDay() + 6) % 7;

function lastDays(n) {
  const out = [];
  const now = Date.now();
  for (let i = n - 1; i >= 0; i -= 1) out.push(wibKey(now - i * 86400000));
  return out;
}

/** One WIB day from its decision rows: highest level, chance, time above Safe. */
function summariseDay(rows) {
  if (!rows.length) return null;
  let top = "SAFE";
  rows.forEach((r) => { if ((RANK[r.level] ?? 0) > RANK[top]) top = r.level; });
  const atTop = rows.filter((r) => r.level === top);
  const chances = rows.map((r) => r.chance).filter((c) => c != null);
  const peak = chances.length ? Math.max(...chances) : null;
  const ruled = top !== "SAFE" && !atTop.some((r) => r.chance != null && r.chance >= (LEVEL_FROM[top] ?? 0));
  // The monthly fallback (daily model unavailable) logs no chance either, but no safety rule raised it (4 Dec 00:07 WIB).
  const fallback = ruled && atTop.every((r) => r.layer === "L3_ML");
  const isAbove = (r) => r.level !== "SAFE" && r.level !== "UNKNOWN";
  const above = rows.filter(isAbove);
  const first = rows.findIndex(isAbove);
  const last = rows.findLastIndex(isAbove);
  return {
    top, peak, ruled, fallback, rows,
    aboveHours: above.length * 0.25,
    topHours: atTop.length * 0.25,
    topFrom: atTop[0]?.t ?? null,
    from: above[0]?.t ?? null,
    to: above[above.length - 1]?.t ?? null,
    steady: first >= 0 && rows.slice(first, last + 1).every(isAbove), // no Rendah between first and last
  };
}

/** "A, B dan C" / "A, B and C". */
const listWords = (xs, isId) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} ${isId ? "dan" : "and"} ${xs[xs.length - 1]}`);

function hoursText(h, isId) {
  const v = Math.max(0.25, h);
  const txt = v < 1 ? v.toFixed(2).replace(/0$/, "") : String(Math.round(v));
  return isId ? txt.replace(".", ",") : txt;
}

/** The rest of "Status sempat sampai <level>" for a day above Rendah, in words a resident reads at once. */
function dayText(s, isId) {
  const at = (t) => formatWibAt(t, isId, { date: false });
  // Under an hour in minutes ("45 menit"), not "0,75 jam".
  const dur = (v) => (v < 1 ? `${Math.max(15, Math.round(v * 60))} ${isId ? "menit" : "min"}` : `${hoursText(v, isId)} ${isId ? "jam" : "h"}`);
  const when = s.from === s.to
    ? (isId ? `pukul ${at(s.from)} WIB` : `at ${at(s.from)} WIB`)
    : s.steady
      ? (isId ? `dari pukul ${at(s.from)} sampai ${at(s.to)} WIB` : `from ${at(s.from)} to ${at(s.to)} WIB`)
      : (isId ? `naik-turun antara pukul ${at(s.from)} dan ${at(s.to)} WIB` : `on and off between ${at(s.from)} and ${at(s.to)} WIB`);
  if (s.topHours >= s.aboveHours) return isId ? `, sekitar ${dur(s.topHours)}, ${when}.` : `, for about ${dur(s.topHours)}, ${when}.`;
  return isId
    ? `, sekitar ${dur(s.topHours)} mulai pukul ${at(s.topFrom)} WIB. Hari itu status ${s.steady ? `bertahan di Sedang atau lebih dari pukul ${at(s.from)} sampai ${at(s.to)} WIB` : `naik-turun antara pukul ${at(s.from)} dan ${at(s.to)} WIB, totalnya sekitar ${dur(s.aboveHours)} di Sedang atau lebih`}.`
    : `, for about ${dur(s.topHours)} from ${at(s.topFrom)} WIB. That day the status ${s.steady ? `stayed at Medium or higher from ${at(s.from)} to ${at(s.to)} WIB` : `went up and down between ${at(s.from)} and ${at(s.to)} WIB, about ${dur(s.aboveHours)} in all at Medium or higher`}.`;
}

function Details({ title, children }) {
  return (
    <details className="hist-details">
      <summary>{title}</summary>
      <div className="hist-details-body">{children}</div>
    </details>
  );
}

export default function History() {
  const { lang } = useApp();
  const isId = lang === "id";
  const names = NAMES[isId ? "id" : "en"];
  const [days, setDays] = useState(14);
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const [picked, setPicked] = useState(null);

  useEffect(() => {
    const ctrl = new AbortController();
    setError(false);
    fetch(`${API_BASE}/history/summary?days=${days}`, { signal: ctrl.signal })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((d) => { setData(d); setPicked(null); })
      .catch((e) => { if (e.name !== "AbortError") setError(true); });
    return () => ctrl.abort();
  }, [days]);

  const decisions = useMemo(() => data?.decisions ?? [], [data]);
  const keys = useMemo(() => lastDays(days), [days]);
  const byDay = useMemo(() => {
    const groups = {};
    decisions.forEach((d) => { (groups[wibKey(d.t)] ??= []).push(d); });
    return Object.fromEntries(keys.map((k) => [k, summariseDay(groups[k] ?? [])]));
  }, [decisions, keys]);
  const rainBy = useMemo(() => {
    const m = Object.fromEntries((data?.rain?.days ?? []).map((d) => [d.date, d]));
    const t = data?.rain?.today;
    if (t) m[wibKey(Date.now())] = { jakarta_mean: t.jakarta_mean, jakarta_max: t.jakarta_max, bogor: t.bogor, partial: t.through };
    return m;
  }, [data]);

  const share = useMemo(() => {
    const n = Math.max(1, decisions.length);
    return LEVELS.map((l) => ({ level: l, share: decisions.filter((d) => d.level === l).length / n }));
  }, [decisions]);
  const dayCounts = useMemo(() => {
    const c = Object.fromEntries(LEVELS.map((l) => [l, 0]));
    keys.forEach((k) => { if (byDay[k]) c[byDay[k].top] += 1; });
    return c;
  }, [byDay, keys]);
  const worst = useMemo(() => {
    const logged = keys.filter((k) => byDay[k]);
    return logged.reduce((best, k) => (!best || RANK[byDay[k].top] >= RANK[byDay[best].top] ? k : best), null);
  }, [byDay, keys]);

  const selected = picked ?? (worst && byDay[worst].top !== "SAFE" ? worst : keys[keys.length - 1]);
  const sel = byDay[selected];
  const selRain = rainBy[selected];

  const logged = keys.filter((k) => byDay[k]).length;
  const hot = dayCounts.WARNING + dayCounts.DANGER;
  // High days that were a known system error (KNOWN_ISSUES), so the summary does not read as a run of real alarms.
  const hotErr = keys.filter((k) => byDay[k] && RANK[byDay[k].top] >= RANK.WARNING && KNOWN_ISSUES[k]).length;
  const summary = !logged
    ? (isId ? "Belum ada data untuk rentang ini." : "No data for this range yet.")
    : isId
      ? `Dalam ${logged} hari terakhir, ${dayCounts.SAFE ? `peluang banjir Rendah sepanjang hari pada ${dayCounts.SAFE} hari` : "tidak ada hari yang Rendah sepanjang hari"}.${hot ? ` Ada ${hot} hari yang sempat Tinggi atau Sangat tinggi${hotErr ? `, tapi ${hotErr} di antaranya karena kesalahan sistem kami yang sudah diperbaiki` : ""}.` : ""}`
      : `In the last ${logged} days, ${dayCounts.SAFE ? `the flood chance stayed Low all day on ${dayCounts.SAFE}` : "no day stayed Low all day"}.${hot ? ` ${hot} days reached High or Very high${hotErr ? `, but ${hotErr} of those came from mistakes in our system, now fixed` : ""}.` : ""}`;

  // Rekam jejak: the days the news reported a flood, against what the site showed (scripts/build_flood_reports.py).
  const track = useMemo(() => trackRecord(keys, byDay, floodReports, KNOWN_ISSUES), [keys, byDay]);
  const clock = (hhmm) => (isId ? hhmm.replace(":", ".") : hhmm);
  const short = (k) => fmt(k, isId, { day: "numeric", month: "short" });
  const floodLine = (k) => {
    const d = byDay[k];
    const rep = floodReports.days[k];
    const news = isId ? `Berita pertama muncul pukul ${clock(rep.first)} WIB` : `The first report came out at ${rep.first} WIB`;
    if (KNOWN_ISSUES[k]) return isId ? `${short(k)}: kami lewati, karena sistem kami sedang bermasalah hari itu. ${news}.` : `${short(k)}: skipped, because our system had a problem that day. ${news}.`;
    if (d.top === "SAFE") return isId ? `${short(k)}: situs tetap Rendah, jadi banjir ini terlewat. ${news}.` : `${short(k)}: the site stayed Low, so it missed this flood. ${news}.`;
    // A flood still reported from the day before began before this day's first report: no lead time.
    // Where an article quotes when the flooding began (rep.onset), the lead is measured against that instead.
    const goingOn = floodReports.days[wibKey(keyDate(k).getTime() - 86400000)];
    const onset = rep.onset;
    const lead = goingOn ? null : leadMinutes(k, d.rows, onset?.time ?? rep.first, d.top);
    const since = formatWibAt(firstAt(d.rows, d.top), isId, { date: false });
    const shown = isId ? `situs sudah ${names[d.top]} sejak pukul ${since} WIB` : `the site was at ${names[d.top]} from ${since} WIB`;
    if (goingOn || lead == null) {
      return isId
        ? `${short(k)}: ${goingOn ? "banjir kemarin masih berlanjut, dan " : ""}${shown}. ${news}.`
        : `${short(k)}: ${goingOn ? "the flood from the day before went on, and " : ""}${shown}. ${news}.`;
    }
    const h = (Math.abs(lead) / 60).toFixed(1);
    const hId = h.replace(".", ",");
    const first = isId ? clock(onset?.time ?? rep.first) : (onset?.time ?? rep.first);
    const what = onset ? onset[isId ? "what_id" : "what_en"] : (isId ? "berita pertama muncul" : "the first report came out");
    const gap = lead >= 30
      ? (isId ? `sekitar ${hId} jam sebelum ${what} (${first} WIB)` : `about ${h} h before ${what} (${first} WIB)`)
      : lead <= -30
        ? (isId ? `tapi baru sekitar ${hId} jam setelah ${what} (${first} WIB)` : `but only about ${h} h after ${what} (${first} WIB)`)
        : (isId ? `hampir bersamaan dengan saat ${what} (${first} WIB)` : `about when ${what} (${first} WIB)`);
    return `${short(k)}: ${shown}, ${gap}.${onset ? ` ${news}.` : ""}`;
  };
  const missed = track.floodJudged - track.floodWarned;
  const trackLead = !track.checked ? null : !track.floodDays.length
    ? (isId ? `Tidak ada berita banjir di Jakarta pada ${track.checked} hari yang sudah dicek.` : `No flood in Jakarta was reported in the news on the ${track.checked} days checked.`)
    : isId
      ? `Dalam ${track.checked} hari, berita melaporkan banjir di Jakarta pada ${track.floodDays.length} hari.${track.floodError ? ` ${track.floodError} hari kami lewati, karena saat itu sistem kami sedang bermasalah.` : ""}${!track.floodJudged ? "" : track.floodHigh === track.floodJudged ? ` Di ${track.floodJudged === 1 ? "hari" : "semua hari"} ${track.floodError ? "lainnya" : "itu"}, situs sudah menunjukkan Tinggi atau Sangat tinggi.` : ` Di ${track.floodJudged} hari ${track.floodError ? "lainnya" : "itu"}, situs menunjukkan Tinggi atau Sangat tinggi pada ${track.floodHigh} hari${track.floodWarned > track.floodHigh ? `, Sedang pada ${track.floodWarned - track.floodHigh} hari` : ""}${missed ? `, dan tetap Rendah pada ${missed} hari` : ""}.`}`
      : `In ${track.checked} days, the news reported a flood in Jakarta on ${track.floodDays.length}.${track.floodError ? ` We skip ${track.floodError} of them, because our system had a problem at the time.` : ""}${!track.floodJudged ? "" : track.floodHigh === track.floodJudged ? ` On ${track.floodJudged === 1 ? "the" : "every"} ${track.floodError ? "other " : ""}${track.floodJudged === 1 ? "day" : "one"}, the site was already at High or Very high.` : ` On the ${track.floodJudged} ${track.floodError ? "other " : ""}days, the site showed High or Very high on ${track.floodHigh}${track.floodWarned > track.floodHigh ? `, Medium on ${track.floodWarned - track.floodHigh}` : ""}${missed ? `, and stayed Low on ${missed}` : ""}.`}`;
  const trackHigh = !track.highDays ? null : isId
    ? `Sebaliknya, situs menunjukkan Tinggi atau Sangat tinggi pada ${track.highDays} hari: ${[track.highReported && `${track.highReported} hari memang ada berita banjir`, track.highError && `${track.highError} hari karena kesalahan sistem yang sudah kami perbaiki`, track.highNone && `${track.highNone} hari tidak ada berita banjir`].filter(Boolean).join(", ")}.`
    : `The other way round, the site showed High or Very high on ${track.highDays} days: ${[track.highReported && `${track.highReported} did have a flood in the news`, track.highError && `${track.highError} came from mistakes in our system, now fixed`, track.highNone && `${track.highNone} had no flood in the news`].filter(Boolean).join(", ")}.`;
  const selReport = floodReports.days[selected];

  // The daily model off for 2 h or more at the end of the log (it failed silently on 29-30 Nov 2026): say so.
  const modelOffSince = useMemo(() => {
    let i = decisions.length;
    while (i > 0 && decisions[i - 1].daily_p == null && decisions[i - 1].source !== "replay") i -= 1;
    const run = decisions.length - i;
    return run >= 8 ? decisions[i].t : null;
  }, [decisions]);

  const rainDays = data?.rain?.days ?? [];
  const postRows = useMemo(() => {
    const all = Object.entries(data?.posts_daily ?? {}).map(([name, d]) => ({ name, d, top: Math.max(0, ...Object.values(d)) }));
    return {
      moved: all.filter((p) => p.top > 0).sort((a, b) => b.top - a.top || a.name.localeCompare(b.name)),
      calm: all.filter((p) => p.top === 0).length,
    };
  }, [data]);
  const dupShort = useMemo(() => {
    const seen = new Set();
    const dup = new Set();
    postRows.moved.forEach((p) => { const k = shortPost(p.name); (seen.has(k) ? dup : seen).add(k); });
    return dup;
  }, [postRows]);
  const postLabel = (name) => (dupShort.has(shortPost(name)) ? name : shortPost(name));
  const postDays = useMemo(() => [...new Set(Object.values(data?.posts_daily ?? {}).flatMap((d) => Object.keys(d)))].sort(), [data]);

  const longPoints = useMemo(() => decisions.map((d) => ({ t: Date.parse(d.t), y: d.chance, level: d.level })), [decisions]);
  const selPoints = useMemo(() => (sel?.rows ?? []).map((d) => ({ t: Date.parse(d.t), y: d.chance, level: d.level })), [sel]);
  // A level above what the chance reached came from a safety rule (or the hold before a drop): shade those hours,
  // otherwise a Sangat tinggi day shows only a calm line.
  const ruledShade = (p) => (p.level && p.level !== "SAFE" && p.level !== "UNKNOWN" && (p.y == null || p.y < (LEVEL_FROM[p.level] ?? 0))
    ? LEVEL_COLOR[p.level] : null);
  const siaga1Posts = Object.entries(data?.posts_daily ?? {}).filter(([, d]) => d[selected] === 3).map(([name]) => postLabel(name));
  const thresholds = [
    { y: LEVEL_FROM.DANGER, label: `${names.DANGER} 79%`, color: "var(--s1)" },
    { y: LEVEL_FROM.WARNING, label: `${names.WARNING} 65%`, color: "var(--s2)" },
    { y: LEVEL_FROM.PRE_ALERT, label: `${names.PRE_ALERT} 20%`, color: "var(--wsp)" },
  ];

  const lead = weekdayCol(keys[0]);
  const wdNames = WEEKDAYS[isId ? "id" : "en"];

  return (
    <>
      <div className="page-header fade-in">
        <div>
          <h1 className="page-title">{isId ? "Riwayat" : "History"}</h1>
          <p className="page-sub">{isId ? "Catatan peluang banjir dari hari ke hari. Ketuk tanggal untuk melihat apa yang terjadi hari itu." : "A day-by-day record of the flood chance. Tap a date to see what happened that day."}</p>
        </div>
        <div className="history-range" role="group" aria-label={isId ? "Rentang waktu" : "Time range"}>
          {RANGES.map((r) => (
            <button key={r} type="button" className={`history-range-btn${r === days ? " active" : ""}`}
                    aria-pressed={r === days} onClick={() => setDays(r)}>
              {isId ? `${r} hari` : `${r} days`}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <p className="hist-note" role="alert">
          {isId ? "Riwayat belum bisa dimuat. Coba lagi sebentar lagi." : "The history could not be loaded. Try again shortly."}
        </p>
      )}
      {!data && !error && <LoadingSpinner message={isId ? "Memuat riwayat..." : "Loading history..."} />}

      {data && (
        <div className="hist fade-in">
          <section className="hist-summary" aria-label={isId ? "Ringkasan" : "Summary"}>
            <p className="hist-lead">{summary}</p>
            {modelOffSince && (
              <p className="hist-issue" role="note">
                {isId
                  ? `Sejak ${formatWibAt(modelOffSince, true)} WIB, data hujan dari satelit belum masuk. Sementara itu, status kami hitung dari tinggi air sungai saja.`
                  : `Since ${formatWibAt(modelOffSince, false)} WIB the satellite rain data has not come in. Until it does, we work out the status from the river water levels alone.`}
              </p>
            )}
            <p className="hist-muted">{isId ? "Kalau dihitung jamnya, status situs selama ini:" : "Counted in hours, the site's status so far:"}</p>
            <div className="hist-share" role="img"
                 aria-label={share.map((s) => `${names[s.level]} ${Math.round(s.share * 100)}%`).join(", ")}>
              {share.map((s) => (s.share > 0 ? <i key={s.level} style={{ flex: s.share, background: LEVEL_COLOR[s.level] }} /> : null))}
            </div>
            <ul className="hist-share-legend">
              {share.map((s) => (
                <li key={s.level}><i style={{ background: LEVEL_COLOR[s.level] }} />{names[s.level]} <b>{Math.round(s.share * 100)}%</b></li>
              ))}
            </ul>
          </section>

          {trackLead && (
            <section className="hist-track" aria-label={isId ? "Rekam jejak" : "Track record"}>
              <h2>{isId ? "Rekam jejak: dicocokkan dengan berita banjir" : "Track record: checked against flood news"}</h2>
              <p className="hist-muted">
                {isId
                  ? "Kami menguji situs ini dengan cara sederhana: saat berita melaporkan banjir di Jakarta, apakah situs sudah memberi tanda?"
                  : "We test the site in a simple way: when the news reported a flood in Jakarta, had the site already given a sign?"}
              </p>
              <p>{trackLead}</p>
              {track.floodDays.length > 0 && (
                <ul className="hist-track-days">
                  {track.floodDays.map((k) => (
                    <li key={k}>
                      <button type="button" onClick={() => setPicked(k)} aria-pressed={k === selected}>{floodLine(k)}</button>
                    </li>
                  ))}
                </ul>
              )}
              {trackHigh && <p>{trackHigh}</p>}
              <p className="hist-note">
                {isId
                  ? `Beritanya kami ambil dari detik.com yang mengutip BPBD DKI, dicek sampai ${short(floodReports.through)}${track.unchecked ? ` (${track.unchecked} hari terakhir belum)` : ""}. Banjir kecil sering tidak masuk berita, jadi anggap ini gambaran kasar.`
                  : `The news comes from detik.com reports quoting BPBD DKI, checked through ${short(floodReports.through)}${track.unchecked ? ` (${track.unchecked === 1 ? "not the last day yet" : `not the last ${track.unchecked} days yet`})` : ""}. Small floods often never make the news, so take this as a rough picture.`}
              </p>
            </section>
          )}

          <div className="hist-body">
            <section className="hist-calwrap" aria-label={isId ? "Kalender status" : "Status calendar"}>
              <div className="hist-cal-head" aria-hidden="true">{wdNames.map((w) => <span key={w}>{w}</span>)}</div>
              <div className="hist-cal">
                {Array.from({ length: lead }, (_, i) => <span key={`pad${i}`} className="hist-pad" aria-hidden="true" />)}
                {keys.map((k) => {
                  const d = byDay[k];
                  const rain = rainBy[k];
                  const level = d?.top ?? null;
                  return (
                    <button key={k} type="button" className={`hist-day${k === selected ? " is-selected" : ""}${d ? "" : " is-empty"}`}
                            style={level ? { "--c": LEVEL_COLOR[level] } : undefined} aria-pressed={k === selected}
                            aria-label={`${fmt(k, isId, { weekday: "long", day: "numeric", month: "long" })}: ${level ? names[level] : (isId ? "tidak ada data" : "no data")}${rain ? `, ${isId ? "hujan" : "rain"} ${mm(rain.jakarta_mean)}` : ""}${floodReports.days[k] ? (isId ? ", ada berita banjir" : ", flood reported") : ""}`}
                            onClick={() => setPicked(k)}>
                      <span className="hist-day-wd">{fmt(k, isId, { weekday: "short" })}</span>
                      <span className="hist-day-n">{fmt(k, isId, { day: "numeric" })}</span>
                      <span className="hist-day-level"><span className="hist-lv-full">{level ? names[level] : "–"}</span><span className="hist-lv-init" aria-hidden="true">{level ? names[level][0] : "–"}</span></span>
                      <span className="hist-day-rain">{rain ? mm(rain.jakarta_mean) : "–"}</span>
                      {floodReports.days[k] && <span className="hist-day-news" aria-hidden="true" />}
                    </button>
                  );
                })}
              </div>
              <p className="hist-legend-note">{isId ? "Warna kotak menunjukkan status tertinggi hari itu, angkanya hujan rata-rata di Jakarta, dan titik biru berarti ada berita banjir." : "The colour of a box is that day's highest status, the number is the average rain in Jakarta, and a blue dot means a flood was in the news."}</p>
            </section>

            <section className="hist-detail" aria-live="polite">
              <h2>{fmt(selected, isId, { weekday: "long", day: "numeric", month: "long" })}</h2>
              {sel ? (
                <>
                  <p className="hist-detail-main">
                    {sel.top === "SAFE" ? (isId ? "Peluang banjir " : "The flood chance was ") : (isId ? "Status sempat sampai " : "The status reached ")}
                    <b style={{ color: LEVEL_COLOR[sel.top] }}>{names[sel.top]}</b>
                    {sel.top === "SAFE" ? (isId ? " sepanjang hari." : " all day.") : dayText(sel, isId)}
                  </p>
                  {sel.top !== "SAFE" && (
                    <p className="hist-muted">
                      {sel.fallback
                        ? (isId
                          ? "Status ini datang dari cara hitung cadangan yang lebih kasar, karena perkiraan harian sedang tidak tersedia."
                          : "This status came from a rougher backup way of counting, because the daily forecast was not available.")
                        : sel.ruled
                        ? (isId
                          ? `Status ini naik karena ${siaga1Posts.length ? `air di pos ${listWords(siaga1Posts, true)} sudah mencapai Siaga 1, batas paling atas` : "air di salah satu pos sungai naik cepat, atau BMKG mengeluarkan peringatan cuaca"}. Dalam keadaan seperti itu situs langsung menaikkan status tanpa menunggu hitungan peluang, jadi garis di grafik bisa saja tetap rendah. Bagian berwarna di grafik menandai jam-jam itu.`
                          : `The status went up because ${siaga1Posts.length ? `the water at ${listWords(siaga1Posts, false)} reached Siaga 1, the top level` : "the water at a river post rose fast, or BMKG issued a weather warning"}. When that happens the site raises the status straight away without waiting for the chance, so the line in the chart can stay low. The coloured parts of the chart mark those hours.`)
                        : (isId ? `Peluang paling tinggi hari itu ${formatChance(sel.peak)}, yaitu peluang ada genangan di setidaknya satu kecamatan Jakarta.` : `The highest chance that day was ${formatChance(sel.peak)}: the chance of some flooding in at least one Jakarta district.`)}
                    </p>
                  )}
                  {KNOWN_ISSUES[selected] && (
                    <p className="hist-issue" role="note">{KNOWN_ISSUES[selected][isId ? "id" : "en"]}</p>
                  )}
                  {selPoints.length > 1 && sel.peak != null && (
                    <TimeLine points={selPoints} yMax={1} levelStrip shade={ruledShade} height={120} thresholds={thresholds}
                              xLabels={[selPoints[0].t, (selPoints[0].t + selPoints[selPoints.length - 1].t) / 2, selPoints[selPoints.length - 1].t].map((t) => formatWibAt(t, isId, { date: false }))}
                              ariaLabel={isId ? "Peluang banjir sepanjang hari" : "Flood chance through the day"} />
                  )}
                  {selPoints.length > 1 && sel.peak != null && (
                    <p className="hist-muted">{CHART_NOTE[isId ? "id" : "en"]}</p>
                  )}
                  {selReport ? (
                    <div className="hist-news">
                      <p>
                        <b>{isId ? "Ada berita banjir" : "A flood was in the news"}</b>
                        {isId
                          ? `, yang pertama muncul pukul ${clock(selReport.first)} WIB.`
                          : `; the first report came out at ${selReport.first} WIB.`}
                      </p>
                      {selReport.onset && <p><a href={selReport.onset.url} target="_blank" rel="noopener noreferrer">{selReport.onset[isId ? "id" : "en"]}</a></p>}
                      <ul>
                        {selReport.articles.map((a) => (
                          <li key={a.url}><a href={a.url} target="_blank" rel="noopener noreferrer">{a.title}</a> <small>{clock(a.time)} WIB</small></li>
                        ))}
                      </ul>
                    </div>
                  ) : sel.top !== "SAFE" && (
                    <p className="hist-muted">
                      {selected <= floodReports.through
                        ? (isId ? "Kami tidak menemukan berita banjir untuk tanggal ini." : "We found no flood news for this date.")
                        : (isId ? "Berita untuk tanggal ini belum kami cek." : "We have not checked the news for this date yet.")}
                    </p>
                  )}
                  {selRain && (
                    <p className="hist-muted">
                      {isId
                        ? `Hujan menurut satelit${selRain.partial ? ` (sampai ${selRain.partial})` : ""}: rata-rata ${mm(selRain.jakarta_mean)} di Jakarta dan ${mm(selRain.bogor)} di Bogor.`
                        : `Rain from satellite${selRain.partial ? ` (up to ${selRain.partial})` : ""}: ${mm(selRain.jakarta_mean)} on average in Jakarta and ${mm(selRain.bogor)} in Bogor.`}
                    </p>
                  )}
                </>
              ) : (
                <p className="hist-muted">{isId ? "Belum ada catatan untuk tanggal ini." : "There is no record for this date yet."}</p>
              )}
            </section>
          </div>

          <div className="hist-more">
            <Details title={isId ? "Grafik seluruh periode" : "Chart of the whole period"}>
              {longPoints.length > 1 ? (
                <TimeLine points={longPoints} yMax={1} levelStrip shade={ruledShade} height={170} thresholds={thresholds}
                          xLabels={[0, 0.25, 0.5, 0.75, 1].map((f) => formatWibAt(longPoints[0].t + f * (longPoints[longPoints.length - 1].t - longPoints[0].t), isId, { time: false }))}
                          ariaLabel={isId ? "Peluang banjir Jakarta" : "Jakarta flood chance"} />
              ) : <p className="hist-muted">{isId ? "Belum cukup data." : "Not enough data yet."}</p>}
              <p className="hist-muted">{CHART_NOTE[isId ? "id" : "en"]}</p>
            </Details>

            <Details title={isId ? "Pos pantau air" : "Water-level posts"}>
              <p className="hist-muted">
                {isId
                  ? "Ini status tertinggi tiap pos sungai per hari, dari Dinas SDA DKI. Siaga 3 artinya air mulai tinggi, Siaga 2 tinggi, dan Siaga 1 batas paling atas."
                  : "This is each river post's highest status per day, from the Jakarta water agency (Dinas SDA). Siaga 3 means the water is getting high, Siaga 2 high, and Siaga 1 is the top level."}
              </p>
              {postRows.moved.length ? (
                <div className="post-grid-wrap">
                  <table className="post-grid">
                    <thead>
                      <tr>
                        <th scope="col">{isId ? "Pos" : "Post"}</th>
                        {postDays.map((d) => <th key={d} scope="col">{fmt(d, isId, { day: "numeric" })}</th>)}
                      </tr>
                    </thead>
                    <tbody>
                      {postRows.moved.map((p) => (
                        <tr key={p.name}>
                          <th scope="row">{postLabel(p.name)}</th>
                          {postDays.map((d) => {
                            const band = p.d[d];
                            return <td key={d} title={`${shortPost(p.name)} · ${fmt(d, isId, { day: "numeric", month: "short" })} · ${band == null ? "-" : BAND_NAME[band]}`}
                                       style={{ background: band == null ? "transparent" : BAND_COLOR[band] }} />;
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : <p className="hist-muted">{isId ? "Semua pos tetap Normal." : "Every post stayed Normal."}</p>}
              <ul className="history-share">
                {BAND_NAME.map((b, i) => <li key={b}><i style={{ background: BAND_COLOR[i] }} /><span>{b}</span></li>)}
              </ul>
              {postRows.calm > 0 && (
                <p className="hist-muted">{isId ? `${postRows.calm} pos lain tetap Normal, tidak ditampilkan.` : `${postRows.calm} other posts stayed Normal, not shown.`}</p>
              )}
            </Details>

            {rainDays.length > 0 && (
              <Details title={isId ? "Hujan per hari" : "Rain by day"}>
                <div className="hist-rain">
                  {rainDays.slice(-days).map((d) => (
                    <div key={d.date} className="hist-rain-row">
                      <span>{fmt(d.date, isId, { day: "numeric", month: "short" })}</span>
                      <i style={{ width: `${Math.min(100, ((d.jakarta_mean ?? 0) / 60) * 100)}%` }} />
                      <b>{mm(d.jakarta_mean)}</b>
                    </div>
                  ))}
                </div>
                <p className="hist-muted">{isId ? "Hujan rata-rata di Jakarta setiap hari, diukur satelit NASA. Batang penuh berarti 60 mm, sudah termasuk hujan sangat lebat." : "Average rain in Jakarta each day, measured by NASA's satellite. A full bar means 60 mm, which counts as very heavy rain."}</p>
              </Details>
            )}

            {data.replayed_until && (
              <Details title={isId ? "Cara data dicatat" : "How this is recorded"}>
                <p className="hist-muted">
                  {isId
                    ? `Sebelum ${formatWibAt(data.replayed_until, true)} WIB situs belum menyimpan statusnya, jadi hari-hari itu kami hitung ulang dari data yang tersimpan. Sejak itu, setiap status yang tampil (diperbarui tiap 15 menit) langsung kami catat.`
                    : `Before ${formatWibAt(data.replayed_until, false)} WIB the site did not save its status yet, so we worked those days out again from stored data. Since then we save every status as it is shown (it updates every 15 minutes).`}
                </p>
              </Details>
            )}
          </div>

          {TELEGRAM_URL && (
            <aside className="hist-telegram">
              <div>
                <h2>{isId ? "Peringatan di Telegram" : "Alerts on Telegram"}</h2>
                <p>{isId ? "Pesan saat peluang banjir naik ke Tinggi atau Sangat tinggi, dan saat turun lagi." : "A message when the chance rises to High or Very high, and when it falls."}</p>
              </div>
              <a className="btn btn-ghost" href={TELEGRAM_URL} target="_blank" rel="noopener noreferrer">
                {isId ? "Buka Telegram" : "Open Telegram"}
              </a>
            </aside>
          )}
        </div>
      )}
    </>
  );
}
