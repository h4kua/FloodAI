import { test } from "node:test";
import assert from "node:assert/strict";
import { firstAt, leadMinutes, trackRecord } from "./trackRecord.js";

const day = (top, rows = []) => ({ top, rows });
const reports = {
  through: "2026-12-02",
  days: { "2026-12-01": { first: "20:53" }, "2026-11-20": { first: "08:00" }, "2026-11-24": { first: "20:37" } },
};

test("counts only logged days up to the last day checked against the news", () => {
  const keys = ["2026-11-20", "2026-11-24", "2026-11-26", "2026-11-28", "2026-12-01", "2026-12-02", "2026-12-03"];
  const byDay = {
    "2026-11-20": day("SAFE"), // flood reported, site stayed low: a miss
    "2026-11-24": day("DANGER"), // high, known system error, flood reported too: not judged
    "2026-11-26": null, // no log
    "2026-11-28": day("WARNING"), // high, no report, no known error
    "2026-12-01": day("DANGER"), // flood reported, caught
    "2026-12-02": day("PRE_ALERT"),
    "2026-12-03": day("DANGER"), // after `through`: not judged yet
  };
  const r = trackRecord(keys, byDay, reports, { "2026-11-24": "gate error" });
  assert.equal(r.checked, 5);
  assert.equal(r.unchecked, 1);
  assert.deepEqual(r.floodDays, ["2026-11-20", "2026-11-24", "2026-12-01"]);
  assert.equal(r.floodError, 1);
  assert.equal(r.floodJudged, 2);
  assert.equal(r.floodWarned, 1);
  assert.equal(r.floodHigh, 1);
  assert.equal(r.highDays, 3);
  assert.equal(r.highReported, 1);
  assert.equal(r.highError, 1);
  assert.equal(r.highNone, 1);
});

test("lead time: the site's first level against the first report, in minutes", () => {
  const rows = [
    { t: "2026-12-01T08:00:00Z", level: "PRE_ALERT" }, // 15:00 WIB
    { t: "2026-12-01T09:13:00Z", level: "DANGER" }, // 16:13 WIB
  ];
  assert.equal(firstAt(rows, "WARNING"), "2026-12-01T09:13:00Z");
  assert.equal(leadMinutes("2026-12-01", rows, "20:53", "WARNING"), 280);
  assert.equal(leadMinutes("2026-12-01", rows, "14:00", "PRE_ALERT"), -60);
  assert.equal(leadMinutes("2026-12-01", [{ t: "2026-12-01T09:13:00Z", level: "SAFE" }], "20:53", "WARNING"), null);
});
