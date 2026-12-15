/* ── Status / model section ───────────────────────────────────────────────
   The stale-data banner and the AI summary card. (The old StatusHero and
   RecommendationsPanel were retired by the citizen-first rebuild —
   DecisionHero + ActionCard replaced them; the action-derivation logic lives
   on in lib/recommendations.js.)
*/
import { useState } from "react";
import { useApp } from "../../lib/appContext";
import { formatDataTime, dataAgeMinutes, riverFeedStaleSince, setAsideTime, trendDisplay, STALE_STATUS_MIN, formatWibAt } from "../../lib/dashboardHelpers";

/* Split the model's interpretation into a one-sentence lead + the remainder.
   Only the FIRST boundary matters; the rest is shown verbatim on demand. */
function splitLead(text) {
  const m = /[.!?]\s+(?=[A-Z0-9])/.exec(text);
  if (!m) return [text, ""];
  const cut = m.index + 1;
  return [text.slice(0, cut), text.slice(cut).trim()];
}

/* ── AI summary card — plain-language summary, deep analysis tucked inside ──
   Shows ONE sentence + two pills (status, trend). The rest of the model's
   explanation and the multi-agent analysis (passed as children) are opt-in.
*/
export function ModelOutputCard({ riskData, children }) {
  const { lang } = useApp();
  const isId = lang === "id";
  const [expanded, setExpanded] = useState(false);

  const interpretation = (!isId && riskData?.interpretationEn) || riskData?.interpretation;
  const riskTrend = riskData?.trendState?.risk_trend;
  const level     = riskData?.level ?? "waspada";
  const snapTimeStr = formatDataTime(riskData?.snapshotFetchedAt, isId);
  const isStale = (dataAgeMinutes(riskData?.snapshotFetchedAt) ?? 0) >= STALE_STATUS_MIN;

  const levelColor = isStale
    ? "var(--muted)"
    : { aman: "var(--safe)", waspada: "var(--wsp)", siaga: "var(--s2)", bahaya: "var(--s1)", unknown: "var(--muted)" }[level] ?? "var(--wsp)";
  const levelLabel = { aman: isId ? "Rendah" : "Low", waspada: isId ? "Sedang" : "Medium",
    siaga: isId ? "Tinggi" : "High", bahaya: isId ? "Sangat tinggi" : "Very high",
    unknown: isId ? "Belum diketahui" : "Unknown" }[level] ?? "—";

  const trend = isStale ? null : trendDisplay(riskTrend, level, isId);

  const [lead, rest] = interpretation ? splitLead(interpretation) : ["", ""];

  return (
    <div className="panel panel-body ai-card fade-in">
      <div className="ai-card-head">
        <span className="ai-card-label">{isId ? "Ringkasan AI" : "AI Summary"}</span>
        {snapTimeStr && <span className="ai-card-time">{snapTimeStr}</span>}
      </div>

      {interpretation && (
        <>
          <p className="ai-card-lead">{lead}</p>

          <div className="ai-card-pills">
            <span className="ai-pill" style={{ color: levelColor, borderColor: levelColor }}>{levelLabel}</span>
            {trend && <span className="ai-pill" style={{ color: trend.color }}>{trend.text}</span>}
          </div>

          {rest && (
            <>
              {expanded && <p className="ai-card-rest">{rest}</p>}
              <button className="ai-card-more" onClick={() => setExpanded((v) => !v)}>
                {expanded ? (isId ? "Sembunyikan ▴" : "Hide ▴") : (isId ? "Selengkapnya ▾" : "Read more ▾")}
              </button>
            </>
          )}
        </>
      )}

      {children && <div className="ai-card-deep">{children}</div>}
    </div>
  );
}

/* ── Stale data warning — tampil kalau snapshot > 30 menit ─────────────── */
// The whole DSDA river feed stalled (every post set aside as feed_stale): the status then rests on rain, the
// daily model and BMKG, like a DSDA outage. Say so calmly; the posts stay on the map greyed.
export function RiverFeedBanner({ setAside }) {
  const { lang } = useApp();
  const isId = lang === "id";
  const since = riverFeedStaleSince(setAside);
  if (!since) return null;
  const when = setAsideTime({ tanggal: since }, isId);
  return (
    <div className="stale-banner">
      <span aria-hidden="true">i</span>
      <span>
        {isId
          ? `Data pos sungai belum diperbarui sejak ${when}. Sementara itu status memakai data hujan dan cuaca.`
          : `River post data has not updated since ${when}. Until it does, the status uses rain and weather data.`}
      </span>
    </div>
  );
}

/** Demo replay (?replay=<name>): says plainly that the page shows stored data, not live data, and links back to live. */
export function ReplayBanner({ replay }) {
  const { lang } = useApp();
  const isId = lang === "id";
  if (!replay) return null;
  const when = replay.snapshot_fetched_at ? formatWibAt(replay.snapshot_fetched_at, isId) : replay.name;
  return (
    <div className="stale-banner replay-banner" role="status">
      <span aria-hidden="true">▶</span>
      <span>
        {isId
          ? <><b>Data replay, bukan data live.</b> Ini snapshot tersimpan dari {when} WIB, diputar ulang dengan kode yang sama.{" "}</>
          : <><b>Replay data, not live data.</b> This is a stored snapshot from {when} WIB, played back through the same code.{" "}</>}
        <a href={window.location.pathname}>{isId ? "Kembali ke data live" : "Back to live data"}</a>
      </span>
    </div>
  );
}

export function StaleDataBanner({ snapshotFetchedAt }) {
  const { lang } = useApp();
  const isId = lang === "id";
  const ageMin = dataAgeMinutes(snapshotFetchedAt);
  if (ageMin == null || ageMin < 30) return null;

  const ageLabel = ageMin >= 1440
    ? (isId ? `${Math.floor(ageMin / 1440)} hari` : `${Math.floor(ageMin / 1440)} days`)
    : ageMin >= 60
    ? (isId ? `${Math.floor(ageMin / 60)} jam` : `${Math.floor(ageMin / 60)} hours`)
    : (isId ? `${ageMin} menit` : `${ageMin} minutes`);

  return (
    <div className="stale-banner">
      <span aria-hidden="true">!</span>
      <span>
        {isId
          ? `Data terakhir masuk ${ageLabel} lalu, jadi kondisi sebenarnya bisa berbeda.`
          : `The last data came in ${ageLabel} ago, so actual conditions may differ.`}
      </span>
    </div>
  );
}
