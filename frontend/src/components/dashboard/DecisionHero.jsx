import { useApp, useT } from "../../lib/appContext";
import {
  buildStatusDesc, formatDataTime, dataAgeMinutes, trendDisplay, STALE_STATUS_MIN,
  postClass, byPostSeverity, cleanStationName,
} from "../../lib/dashboardHelpers";

const GAUGE_LEVELS = [["s1", "SIAGA_1"], ["s2", "SIAGA_2"], ["wsp", "SIAGA_3"], ["ok", "NORMAL"]];

/* ── Post gauge — every monitoring post as one coloured segment ───────────
   Worst first, so the eye lands on trouble; the legend gives exact counts.
   Each post's own DSDA band, as in the post list and the map (postClass).
*/
function PostGauge({ stations, isId }) {
  const t = useT();
  if (!stations.length) return null;
  const sorted = [...stations].sort(byPostSeverity);
  const counts = { s1: 0, s2: 0, wsp: 0, ok: 0 };
  sorted.forEach((s) => { counts[postClass(s)] += 1; });
  return (
    <aside className="hero-gauge" aria-label={isId ? "Ringkasan pos pantau air" : "Water-level post summary"}>
      <div className="hero-gauge-head">
        <span>{isId ? "Pos pantau air" : "Water-level posts"}</span>
        <strong>{stations.length}</strong>
      </div>
      <div className="hero-gauge-bar" aria-hidden="true">
        {sorted.map((s, i) => (
          <i key={i} className={`seg-${postClass(s)}`} title={cleanStationName(s.nama)} />
        ))}
      </div>
      <ul className="hero-gauge-legend">
        {GAUGE_LEVELS.map(([cls, key]) => (
          <li key={cls} className={counts[cls] ? "" : "is-zero"}>
            <i className={`seg-${cls}`} />
            <span>{t(`risk.${key}`)}</span>
            <b>{counts[cls]}</b>
          </li>
        ))}
      </ul>
    </aside>
  );
}

const LEVEL_IDX = { aman: 0, waspada: 1, siaga: 2, bahaya: 3 };

/* What a resident should do at each level, in plain words (BPBD DKI preparedness advice). */
const TODO = {
  aman: {
    id: ["Beraktivitas seperti biasa.", "Cek lagi saat hujan deras.", "Kenali tempat aman terdekat (halaman Rute Aman)."],
    en: ["Go about your day as usual.", "Check again in heavy rain.", "Know your nearest safe place (Safe Route page)."],
  },
  waspada: {
    id: ["Cek situs ini tiap beberapa jam.", "Simpan dokumen penting di tempat tinggi.", "Jangan parkir dekat sungai atau saluran."],
    en: ["Check this site every few hours.", "Keep important papers somewhere high.", "Do not park near rivers or drains."],
  },
  siaga: {
    id: ["Siapkan tas siaga: dokumen, obat, senter, air minum.", "Pindahkan barang berharga dan kendaraan ke tempat tinggi.", "Cek jalan yang aman di halaman Rute Aman."],
    en: ["Pack a go-bag: papers, medicine, torch, water.", "Move valuables and vehicles to higher ground.", "Check a safe route on the Safe Route page."],
  },
  bahaya: {
    id: ["Mengungsi bila air masuk atau petugas meminta.", "Matikan listrik dari meteran sebelum air masuk.", "Jangan seberangi arus banjir. Darurat: 112."],
    en: ["Leave if water comes in or officials ask.", "Switch off the power at the meter first.", "Never cross flowing floodwater. Emergency: 112."],
  },
};

/* ── DecisionHero — the first thing a citizen sees ─────────────────────────
   Answers "is my area at risk right now?" in one glance: a giant level word,
   a plain-language one-liner, the trend, and — ONLY when stations are in
   Siaga 1/2 — an inline red alert line (pre-attentive encoding). When the
   status is Aman the card stays calm and minimal: no red, no pulsing
   (deliberate emotional design per the FloodGuard paper).
   The card itself is a solid signage block coloured by .status-hero.level-*;
   text inherits the block's ink colour.
*/
export default function DecisionHero({ riskData, siaga1Count = 0, siaga2Count = 0, usualSiaga2Count = 0 }) {
  const { lang } = useApp();
  const isId = lang === "id";

  const level = riskData?.level ?? "waspada";
  const riskTrend = riskData?.trendState?.risk_trend;
  const snapshotFetchedAt = riskData?.snapshotFetchedAt;

  const cfgMap = {
    aman:    { label: isId ? "Rendah"        : "Low" },
    waspada: { label: isId ? "Sedang"        : "Medium" },
    siaga:   { label: isId ? "Tinggi"        : "High" },
    bahaya:  { label: isId ? "Sangat tinggi" : "Very high" },
    unknown: { label: isId ? "Belum diketahui" : "Unknown" },
  };
  const dynamicDesc = buildStatusDesc(riskData, isId);

  // Old data must not look like "right now": grey the status, show the date.
  // A demo replay is old on purpose and says so in its own banner.
  const isStale = !riskData?.replay && (dataAgeMinutes(snapshotFetchedAt) ?? 0) >= STALE_STATUS_MIN;
  const cfg = cfgMap[level] ?? cfgMap.waspada;
  const snapTimeStr = formatDataTime(snapshotFetchedAt, isId);

  const trendCfg = trendDisplay(riskTrend, level, isId);

  // Rainfall (OpenWeather, mm/h) — the one number from the old glance chips
  // that the hero didn't already show.
  const rain = riskData?.rainfall;
  const rainText = rain == null ? null
    : rain >= 20 ? (isId ? `Hujan deras · ${Math.round(rain)} mm/jam` : `Heavy rain · ${Math.round(rain)} mm/h`)
    : rain >= 5  ? (isId ? `Hujan sedang · ${Math.round(rain)} mm/jam` : `Moderate rain · ${Math.round(rain)} mm/h`)
    : rain > 0   ? (isId ? `Hujan ringan · ${rain.toFixed(1).replace(".", ",")} mm/jam` : `Light rain · ${rain.toFixed(1)} mm/h`)
    : (isId ? "Tidak hujan" : "No rain");

  // AlertRibbon folded in: one red line with real station counts, Siaga only.
  const alertLine = siaga1Count > 0
    ? (isId
        ? `${siaga1Count} pos air di Siaga 1 (tertinggi). Ikuti info BPBD. Bantuan: 117.`
        : `${siaga1Count === 1 ? "1 water-level post is" : `${siaga1Count} water-level posts are`} at Siaga 1, the highest level. Follow BPBD. Help: 117.`)
    : siaga2Count > 0
    // Chronic Siaga 2 posts are named too, so the line adds up to the gauge's Siaga 2 count.
    ? (isId
        ? `${siaga2Count} pos air di Siaga 2: agak tinggi, belum tertinggi.`
          + (usualSiaga2Count > 0 ? ` ${usualSiaga2Count} pos lain di Siaga 2 memang sering tinggi (pasang laut, pintu air).` : "")
        : `${siaga2Count === 1 ? "1 water-level post is" : `${siaga2Count} water-level posts are`} at Siaga 2: fairly high, not the highest.`
          + (usualSiaga2Count > 0 ? ` ${usualSiaga2Count === 1 ? "1 other post is" : `${usualSiaga2Count} other posts are`} at Siaga 2 but often high (tide, gates).` : ""))
    : usualSiaga2Count > 0
    ? (isId
        ? `${usualSiaga2Count} pos air di Siaga 2, memang sering tinggi (pasang laut, pintu air), tidak menaikkan status.`
        : `${usualSiaga2Count === 1 ? "1 water-level post is" : `${usualSiaga2Count} water-level posts are`} at Siaga 2, but ${usualSiaga2Count === 1 ? "it is" : "they are"} often high (tide, gates); it does not raise the status.`)
    : null;

  return (
    <div className={`status-hero fade-in level-${level}${isStale ? " is-stale" : ""}`}>
      <div className="status-hero-main">
        <div className="decision-hero-eyebrow">
          {isStale
            ? (isId ? "Status terakhir yang diketahui" : "Last known status")
            : (isId ? "Peluang banjir Jakarta saat ini" : "Chance of flooding in Jakarta now")}
          {snapTimeStr && (
            <span className="decision-hero-time">
              {isId ? `data pukul ${snapTimeStr}` : `data from ${snapTimeStr}`}
            </span>
          )}
        </div>
        <div className="status-hero-level decision-hero-level">
          {cfg.label}
        </div>
        {!isStale && LEVEL_IDX[level] != null && (
          <ol className="level-scale" aria-label={isId ? `Tingkat ${LEVEL_IDX[level] + 1} dari 4` : `Level ${LEVEL_IDX[level] + 1} of 4`}>
            {(isId ? ["Rendah", "Sedang", "Tinggi", "Sangat tinggi"] : ["Low", "Medium", "High", "Very high"]).map((n, i) => (
              <li key={n} className={`${i <= LEVEL_IDX[level] ? "on" : ""}${i === LEVEL_IDX[level] ? " cur" : ""}`}
                  aria-current={i === LEVEL_IDX[level] ? "true" : undefined}>{n}</li>
            ))}
          </ol>
        )}
        <p className="status-hero-desc decision-hero-desc">{dynamicDesc}</p>

        {/* Trend + rain from old data say nothing about now — hide them when stale */}
        {!isStale && (trendCfg || rainText) && (
          <p className="decision-hero-meta">
            {[trendCfg && (isId ? `Tren ${trendCfg.text.replace(/^[^A-Za-z]+/, "").toLowerCase()}.` : `Trend: ${trendCfg.text.replace(/^[^A-Za-z]+/, "").toLowerCase()}.`),
              rainText && (isId ? `${rainText.replace(/ · (.*)$/, " ($1)")} di pusat kota.` : `${rainText.replace(/ · (.*)$/, " ($1)")} in central Jakarta.`)]
              .filter(Boolean).join(" ")}
          </p>
        )}

        {!isStale && (level === "siaga" || level === "bahaya") && TODO[level] && (
          <div className="decision-hero-todo">
            <p className="decision-hero-todo-title">{isId ? "Yang bisa Anda lakukan" : "What you can do"}</p>
            <ul>{TODO[level][isId ? "id" : "en"].map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
        )}

        {alertLine && (
          <div className="decision-hero-alert">
            <span className="decision-hero-alert-dot" />
            {alertLine}
          </div>
        )}
      </div>
      <PostGauge stations={riskData?.stations ?? []} isId={isId} />
    </div>
  );
}
