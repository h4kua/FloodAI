/* Rekam jejak (track record): the site's live status per day set against flood reports from outside the site
   (news quoting BPBD DKI, src/data/floodReports.json from scripts/build_flood_reports.py). Pure, so it is tested. */
const RANK = { SAFE: 0, PRE_ALERT: 1, WARNING: 2, DANGER: 3 };
const atLeast = (level, min) => (RANK[level] ?? 0) >= RANK[min];

/** Time (ISO) a day's decision rows first reached `min`, or null. */
export function firstAt(rows, min) {
  return rows.find((r) => atLeast(r.level, min))?.t ?? null;
}

/** Minutes the site's first `min` status came before the day's first report ("HH:MM" WIB); negative = after. */
export function leadMinutes(key, rows, reportTime, min) {
  const t = firstAt(rows, min);
  if (!t || !reportTime) return null;
  return Math.round((Date.parse(`${key}T${reportTime}:00+07:00`) - Date.parse(t)) / 60000);
}

/**
 * keys: WIB day keys of the range; byDay: key -> {top, rows} or null (no log); reports: floodReports.json;
 * known: key -> note for days whose status was a system error, fixed since. Such a day is not judged either way:
 * its status says nothing about the model (24 and 27 Nov 2026 had a flood report AND an error status).
 * Only logged days up to reports.through count: later days were not checked against the news yet.
 */
export function trackRecord(keys, byDay, reports, known = {}) {
  const logged = keys.filter((k) => byDay[k]);
  const checked = logged.filter((k) => k <= reports.through);
  const flood = checked.filter((k) => reports.days[k]);
  const judged = flood.filter((k) => !known[k]);
  const high = checked.filter((k) => atLeast(byDay[k].top, "WARNING"));
  return {
    checked: checked.length,
    unchecked: logged.length - checked.length,
    floodDays: flood,
    floodError: flood.length - judged.length,
    floodJudged: judged.length,
    floodWarned: judged.filter((k) => atLeast(byDay[k].top, "PRE_ALERT")).length,
    floodHigh: judged.filter((k) => atLeast(byDay[k].top, "WARNING")).length,
    highDays: high.length,
    highError: high.filter((k) => known[k]).length,
    highReported: high.filter((k) => !known[k] && reports.days[k]).length,
    highNone: high.filter((k) => !known[k] && !reports.days[k]).length,
  };
}
