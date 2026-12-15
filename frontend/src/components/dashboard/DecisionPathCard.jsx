/* ── How today's status was decided ─────────────────────────────────────────
   Follows the backend order (services/decision_engine.py): the safety rules
   L0 (no data), L1 (a post at Siaga 1 or a rapid rise) and L1.7 (BMKG severe
   warning) first; if none fires, the learned decision layer
   (realtime_native/decision_layer.py) turns its flood chance into a level;
   without its inputs the hand-written rule layers decide instead.
*/
import { useApp } from "../../lib/appContext";
import { formatChance, layerTopReasons } from "../../lib/dashboardHelpers";
import { RiskBadge } from "./primitives";

const SAFETY = [
  { key: "L0_PHYSICAL", id: "Data sungai tidak masuk", en: "No river data came in" },
  { key: "L1_SIAGA", id: "Ada pos sungai di Siaga 1, atau air naik cepat", en: "A river post at Siaga 1, or water rising fast" },
  { key: "L1_7_BMKG_SAFETY_FLOOR", id: "BMKG mengeluarkan peringatan cuaca ekstrem", en: "BMKG issued a severe weather warning" },
];
const NAMES = {
  id: { PRE_ALERT: "Sedang", WARNING: "Tinggi", DANGER: "Sangat tinggi" },
  en: { PRE_ALERT: "Medium", WARNING: "High", DANGER: "Very high" },
};

export default function DecisionPathCard({ riskData }) {
  const { lang } = useApp();
  const isId = lang === "id";
  const decision = riskData?.decision;
  const layer = riskData?.decisionLayer;
  const badge = (riskData?.level ?? "unknown").toUpperCase();
  if (!decision?.layer) return null;

  const decidedBy = decision.layer;
  const safetyHit = SAFETY.find((s) => s.key === decidedBy);
  const learned = decidedBy === "L3_LEARNED" && layer?.decided;
  const posts = riskData?.stations?.length ?? 0;
  const daily = riskData?.dailyModel;
  const reasons = learned ? layerTopReasons(layer, isId) : [];
  const thr = layer?.thresholds ?? {};
  const names = NAMES[isId ? "id" : "en"];

  return (
    <div className="panel panel-body ai-card fade-in">
      <div className="ai-card-head">
        <span className="ai-card-label">{isId ? "Dari mana status ini?" : "Where this status comes from"}</span>
      </div>
      <ol className="decision-steps">
        <li className="decision-step">
          <h4>{isId ? "Yang kami baca" : "What we read"}</h4>
          <p>
            {isId
              ? `Tinggi air di ${posts} pos sungai (dibaca tiap 15 menit)${daily?.city_probability != null ? `, hujan beberapa hari terakhir (dari situ, peluang tertinggi di satu kecamatan ${formatChance(daily.city_probability)})` : ""}, hujan hari ini dari satelit, dan peringatan BMKG.`
              : `The water level at ${posts} river posts (read every 15 minutes)${daily?.city_probability != null ? `, the rain of the last few days (which puts the highest chance in one kecamatan at ${formatChance(daily.city_probability)})` : ""}, today's rain from satellite, and BMKG warnings.`}
          </p>
        </li>
        <li className="decision-step">
          <h4>{isId ? "Pertama, kami cek tanda bahaya yang jelas" : "First, we check for clear warning signs"}</h4>
          <ul className="rule-list">
            {SAFETY.map((s) => {
              const hit = s.key === decidedBy;
              return (
                <li key={s.key} className={hit ? "rule-hit" : undefined}>
                  <span className="rule-mark" aria-hidden="true">{hit ? "!" : "✓"}</span>
                  <span>{isId ? s.id : s.en}: {hit ? (isId ? "ya, jadi status langsung naik" : "yes, so the status goes up at once") : (isId ? "tidak" : "no")}</span>
                </li>
              );
            })}
          </ul>
        </li>
        {!safetyHit && (
          <li className="decision-step">
            {learned ? (
              <>
                <h4>{isId ? `Lalu kami hitung peluangnya: ${formatChance(layer.score)}` : `Then we work out the chance: ${formatChance(layer.score)}`}</h4>
                <p>
                  {isId
                    ? "Tidak ada tanda bahaya yang jelas, jadi semua data di atas digabung menjadi satu angka peluang. Cara menggabungkannya dipelajari dari catatan banjir BPBD sejak 2016. Status naik setiap kali peluang melewati batas di bawah ini."
                    : "There is no clear warning sign, so all the data above is combined into one chance. How to combine it was learned from BPBD flood records since 2016. The status goes up each time the chance passes a mark below."}
                </p>
                <div className="chance-bar" role="img"
                     aria-label={isId ? `Peluang ${formatChance(layer.score)}` : `Chance ${formatChance(layer.score)}`}>
                  <span className="chance-bar-fill" style={{ left: `${Math.min(100, layer.score * 100)}%` }} />
                  {["PRE_ALERT", "WARNING", "DANGER"].filter((k) => thr[k] != null).map((k) => (
                    <span key={k} className="chance-bar-tick" style={{ left: `${thr[k] * 100}%` }} />
                  ))}
                </div>
                <ul className="chance-legend">
                  {["PRE_ALERT", "WARNING", "DANGER"].filter((k) => thr[k] != null).map((k) => (
                    <li key={k}>{names[k]} <b>{isId ? "mulai" : "from"} {Math.round(thr[k] * 100)}%</b></li>
                  ))}
                </ul>
                {/* The served chance is not calibrated (ECE 0.08 on 2019-2021 and 2025, artifacts/reports/status_evaluation.md;
                    it runs low between 10 and 40 %, scripts/decision_layer_experiments.py): say so, do not hide it. */}
                <p className="hist-muted">
                  {isId
                    ? "Angka peluang ini perkiraan, bukan kepastian, dan belum dikalibrasi. Pada tahun uji (2019 sampai 2021 dan 2025) selisihnya dengan kejadian nyata rata-rata sekitar 8 poin persen, dan di kisaran 10 sampai 40% angkanya cenderung terlalu rendah."
                    : "This chance is an estimate, not a certainty, and it is not calibrated. On the test years (2019 to 2021 and 2025) it differed from what happened by about 8 percentage points on average, and between 10 and 40% it tends to be too low."}
                </p>
                {reasons.length > 0 && (
                  <>
                    <p>{isId ? "Yang paling banyak menaikkan peluang:" : "What pushed the chance up most:"}</p>
                    <ul>{reasons.map((r) => <li key={r}>{r}</li>)}</ul>
                  </>
                )}
              </>
            ) : (
              <>
                <h4>{isId ? "Lalu kami pakai cara hitung sederhana" : "Then we use a simple count"}</h4>
                <p>
                  {isId
                    ? "Sebagian data belum masuk, jadi untuk sementara status dihitung dari tinggi air sungai dan hujan beberapa hari terakhir saja."
                    : "Some data has not come in, so for now the status comes from the river water levels and the last few days' rain alone."}
                </p>
              </>
            )}
          </li>
        )}
        <li className="decision-step is-final">
          <h4>{isId ? "Hasil" : "Result"}</h4>
          <p style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
            <RiskBadge level={badge} />
            <span>
              {safetyHit
                ? (isId ? "karena ada tanda bahaya yang jelas." : "because of a clear warning sign.")
                : learned
                  ? (isId ? "karena peluang banjir melewati batas status ini." : "because the flood chance passed this status's mark.")
                  : (isId ? "dari cara hitung sederhana tadi." : "from that simple count.")}
            </span>
          </p>
          {decision.held_from && (
            <p>
              {isId
                ? `Bacaan terakhir sebenarnya sudah lebih rendah (${names[decision.held_from] ?? "Rendah"}). Supaya status tidak naik-turun terus, status baru turun kalau bacaan 15 menit berikutnya juga lebih rendah.`
                : `The latest reading is already lower (${names[decision.held_from] ?? "Low"}). So the status does not keep jumping up and down, it only drops if the next reading, 15 minutes later, is lower too.`}
            </p>
          )}
        </li>
      </ol>
    </div>
  );
}
