import { test } from "node:test";
import assert from "node:assert/strict";

import { STALE_STATUS_MIN, buildStatusDesc, byPostSeverity, dataAgeMinutes, formatDataTime, dailyTopKecamatan, distanceKm, formatChance, formatWibAt, groupStationsByWilayah, layerReasonText, layerTopReasons, modelLevelKey, postClass, postRiskLevel, riverFeedStaleSince, setAsideNote, setAsideTime } from "./dashboardHelpers.js";

test("a post's level follows the band DSDA reports, not its ratio", () => {
  // 76% of Siaga 1 used to read "Siaga 2"; DSDA puts this post in Siaga 3.
  assert.equal(postRiskLevel({ ratio: 0.76, status_siaga: "Status : Siaga 3" }), "WASPADA");
  assert.equal(postRiskLevel({ ratio: 0.7, status_siaga: "Status : Siaga 2" }), "SIAGA_2");
  assert.equal(postRiskLevel({ ratio: 1.02, status_siaga: "Status : Siaga 1" }), "SIAGA_1");
  assert.equal(postRiskLevel({ ratio: 0.55, status_siaga: "Status : Normal" }), "NORMAL");
  assert.equal(postClass({ ratio: 0.55, status_siaga: "Status : Siaga 4" }), "ok");
});

test("without a band the ratio decides", () => {
  assert.equal(postRiskLevel({ ratio: 0.8 }), "SIAGA_2");
  assert.equal(postRiskLevel({ ratio: 0.3, status_siaga: "" }), "NORMAL");
});

test("worst post first: band before ratio", () => {
  const posts = [
    { nama: "high ratio, Siaga 3", ratio: 0.9, status_siaga: "Siaga 3" },
    { nama: "lower ratio, Siaga 2", ratio: 0.7, status_siaga: "Siaga 2" },
  ];
  assert.equal([...posts].sort(byPostSeverity)[0].nama, "lower ratio, Siaga 2");
  const [group] = groupStationsByWilayah(posts.map((p) => ({ ...p, wilayah_jakarta: "Jakarta Barat" })))
    .filter((g) => g.key === "Jakarta Barat");
  assert.equal(group.worst.nama, "lower ratio, Siaga 2");
  assert.equal(group.maxRatio, 0.9);
});

test("an Aman status explains a chronic post at Siaga 3 instead of calling it a warning", () => {
  const stations = [
    { nama: "P.A. Cengkareng Drain", ratio: 0.62, status_siaga: "Status : Siaga 3", chronic: true },
    { nama: "P.A. Manggarai 2", ratio: 0.6, status_siaga: "Status : Normal" },
  ];
  const id = buildStatusDesc({ level: "aman", stations }, true);
  assert.match(id, /Cengkareng Drain memang sering di Siaga 3, jadi tidak menaikkan status Jakarta/);
  assert.doesNotMatch(id, /Semua 2 pos pantau dalam batas normal|mulai tinggi/);
  const other = buildStatusDesc({ level: "aman", stations: [{ ...stations[0], chronic: false }, stations[1]] }, true);
  assert.match(other, /Air di 1 dari 2 pos pantau mulai tinggi/);
});

test("the Siaga 3 count in the sentence matches the post card when chronic posts are high too", () => {
  // 14 Dec 2026: the card said Siaga 3: 3, the sentence "1 dari 20 pos" (it left out the two chronic posts).
  const stations = [
    { nama: "P.A. Cengkareng Drain", ratio: 0.62, status_siaga: "Status : Siaga 3", chronic: true },
    { nama: "P.A. Marina Ancol 1 (Laut)", ratio: 0.6, status_siaga: "Status : Siaga 3", chronic: true },
    { nama: "P.A. Karet 1", ratio: 0.6, status_siaga: "Status : Siaga 3" },
    { nama: "P.A. Manggarai 2", ratio: 0.3, status_siaga: "Status : Normal" },
  ];
  const id = buildStatusDesc({ level: "aman", stations }, true);
  assert.match(id, /Air di 3 dari 4 pos pantau mulai tinggi \(Siaga 3\)/);
  assert.match(id, /Cengkareng Drain, Marina Ancol 1 \(Laut\) memang sering di Siaga 3/);
  assert.match(buildStatusDesc({ level: "aman", stations }, false), /Water is getting high at 3 of 4 posts/);
});

test("a chronic post at Siaga 2 does not read as a warning on a Rendah status", () => {
  const stations = [
    { nama: "P.A. Cengkareng Drain", ratio: 0.8, status_siaga: "Status : Siaga 2", chronic: true },
    { nama: "P.A. Manggarai 2", ratio: 0.3, status_siaga: "Status : Normal" },
  ];
  const id = buildStatusDesc({ level: "aman", stations }, true);
  assert.match(id, /Cengkareng Drain memang sering di Siaga 2, jadi tidak menaikkan status Jakarta/);
  assert.doesNotMatch(id, /mendekati batas siaga/);
  const real = buildStatusDesc({ level: "aman", stations: [{ ...stations[0], chronic: false }, stations[1]] }, true);
  assert.match(real, /1 pos pantau sudah mendekati batas siaga/);
});

test("the daily model card lists the highest chances first", () => {
  const daily = { kecamatan: {
    a: { name: "Cakung", probability: 0.02, risk_level: "SAFE" },
    b: { name: "Kebon Jeruk", probability: 0.14, risk_level: "WARNING" },
    c: { name: "Tebet", probability: 0.004, risk_level: "SAFE" },
  } };
  const top = dailyTopKecamatan(daily, 2);
  assert.deepEqual(top.map((k) => k.name), ["Kebon Jeruk", "Cakung"]);
  assert.equal(top[0].level, "siaga");
  assert.deepEqual(dailyTopKecamatan(null), []);
  assert.equal(formatChance(0.004), "<1%");
  assert.equal(formatChance(0.137), "14%");
  assert.equal(formatChance(0), "0%");
});

test("a Waspada raised by the daily model stays short and calm", () => {
  const dailyModel = { city_level: "PRE_ALERT", kecamatan: {
    jatinegara: { name: "Jatinegara", probability: 0.17, risk_level: "PRE_ALERT" },
    tebet: { name: "Tebet", probability: 0.05, risk_level: "SAFE" },
  } };
  const text = buildStatusDesc({ level: "waspada", dailyModel }, true);
  assert.match(text, /^Belum perlu bersiap/);
  assert.doesNotMatch(text, /Hujan beberapa hari/);
});

test("a level set by the learned decision layer leads with today's flood chance", () => {
  const decisionLayer = { decided: true, score: 0.64, push: { p: -0.2, w_max_now: 0.9 } };
  const siaga = buildStatusDesc({ level: "siaga", waterLevelRatio: 0.3, decisionLayer }, true);
  assert.match(siaga, /^Peluang ada genangan di salah satu kecamatan hari ini sekitar 64% \(angka perkiraan\)\./);
  assert.doesNotMatch(siaga, /Air sudah 30%/);
  const dailyModel = { city_level: "PRE_ALERT", kecamatan: { a: { name: "Tebet", probability: 0.2, risk_level: "PRE_ALERT" } } };
  const waspada = buildStatusDesc({ level: "waspada", dailyModel, decisionLayer: { ...decisionLayer, score: 0.3 } }, true);
  assert.match(waspada, /Peluang ada genangan di salah satu kecamatan hari ini sekitar 30%/);
  assert.doesNotMatch(waspada, /Hujan beberapa hari/);  // the daily chance did not raise it
  const ruled = buildStatusDesc({ level: "siaga", waterLevelRatio: 0.8, decisionLayer: { ...decisionLayer, decided: false } }, true);
  assert.match(ruled, /^Air sudah 80% dari batas siaga/);
});

test("learned-layer reasons read like the backend's and skip the hour", () => {
  assert.equal(layerReasonText("w_max_d1", 1, true), "pos sungai tertinggi kemarin Siaga 3");
  assert.equal(layerReasonText("p", 0.21, false), "chance from the last days' rain 21%");
  assert.equal(layerReasonText("today_max", 12.4, true), "hujan hari ini hingga 12 mm");
  const layer = { push: { hour: 0.9, p: 0.4, w_max_now: 0.02, today_max: 0.2 }, features: { p: 0.3, today_max: 8 } };
  assert.deepEqual(layerTopReasons(layer, true), ["peluang dari hujan beberapa hari terakhir 30%", "hujan hari ini hingga 8 mm"]);
  assert.deepEqual(layerTopReasons(null, true), []);
});

test("backend levels map to badge keys; distances and WIB times", () => {
  assert.equal(modelLevelKey("WARNING"), "SIAGA");
  assert.equal(modelLevelKey("nope"), "UNKNOWN");
  // Manggarai to Monas is about 4 km.
  const d = distanceKm(-6.2083, 106.8497, -6.1754, 106.8272);
  assert.ok(d > 4 && d < 4.6, String(d));
  assert.equal(formatWibAt("2026-11-24T07:30:00Z", false, { date: false }), "14:30");
  assert.equal(formatWibAt(null, true), "");
});

test("a set-aside post says why and since when, calmly", () => {
  const stale = { nama: "Rumah Jaga Kali Asin", tanggal: "2026-11-15T17:35:00+07:00", tinggi_air: 294.6, reason: "stale" };
  assert.equal(setAsideTime(stale, true), "15 Nov, 17:35 WIB");
  assert.match(setAsideNote(stale, true), /^Data terakhir 15 Nov, 17:35 WIB\. Belum ada data baru/);
  assert.match(setAsideNote({ ...stale, tanggal: null }, false), /sent no reading/);
  assert.match(setAsideNote({ reason: "implausible", tinggi_air: 540 }, true), /540 cm\) tidak wajar/);
});

test("the river feed counts as stalled only when every post is feed_stale", () => {
  const a = { reason: "feed_stale", tanggal: "2026-12-03T08:00:00+07:00" };
  const b = { reason: "feed_stale", tanggal: "2026-12-03T09:15:00+07:00" };
  assert.equal(riverFeedStaleSince([a, b]), b.tanggal);
  assert.equal(riverFeedStaleSince([a, { ...b, reason: "stale" }]), null);
  assert.equal(riverFeedStaleSince([]), null);
});

test("data older than an hour is shown as old, as the backend stops reading it as Rendah", () => {
  const minutesAgo = (m) => new Date(Date.now() - m * 60000).toISOString();
  assert.equal(STALE_STATUS_MIN, 60); // domain/decision.py STALE_FOR_SAFE_MIN
  assert.equal(dataAgeMinutes(minutesAgo(90)), 90);
  assert.match(formatDataTime(minutesAgo(30), true), /^\d{2}[.:]\d{2} WIB$/); // fresh: the time only
  assert.match(formatDataTime(minutesAgo(90), true), /\d{4}, \d{2}[.:]\d{2} WIB$/); // old: with the date
});
