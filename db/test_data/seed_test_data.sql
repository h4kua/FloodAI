-- deFlood.ai database test data
-- ---------------------------------------------------------------
-- Test data for the five tables the live website uses:
--   realtime_snapshot_store, community_reports, report_votes,
--   report_comments, report_flags   (db/migrations 030, 109-111)
--
-- Every test row is easy to find and cannot show on the live site:
--   * snapshot ids end in "+00:00" on 1-2 January 2025 (the History
--     page reads at most the last 30 days);
--   * reports have reporter_name '[TEST]', device_id 'test-device-%'
--     and created_at in January 2025 (the Reports page shows only the
--     last 6 hours).
--
-- How to use:
--   1. Run db/migrations in number order first.
--   2. Run this file in the Supabase SQL editor (or psql).
--      It ends with ROLLBACK, so it leaves nothing behind.
--      To keep the rows for a demonstration, change the last line to
--      COMMIT; remove them later with remove_test_data.sql.
--   3. The last SELECT prints one row per test: PASS or FAIL.
-- ---------------------------------------------------------------

BEGIN;

CREATE TEMP TABLE test_results (
    no        INT,
    test      TEXT,
    expected  TEXT,
    result    TEXT
) ON COMMIT DROP;

-- ---------- 1. Snapshot store: one history row and four decisions ----------

INSERT INTO realtime_snapshot_store (id, snapshot, fetched_at) VALUES
('history:2025-01-01T07:00:00+00:00',
 '{"fetched_at_utc": "2025-01-01T07:00:00+00:00",
   "summary": {"rain_1h_mm": 12.4, "total_poskobanjir_records": 3, "total_bmkg_alerts": 1},
   "poskobanjir": [
     {"nama_pintu_air": "Bendung Katulampa", "tinggi_air": "160", "tinggi_air_sebelumnya": "120",
      "siaga1": "200", "siaga2": "150", "siaga3": "80", "status_siaga": "Status : Siaga 2",
      "tanggal": "2025-01-01T13:50:00"},
     {"nama_pintu_air": "Pos Depok", "tinggi_air": "210", "tinggi_air_sebelumnya": "200",
      "siaga1": "350", "siaga2": "270", "siaga3": "200", "status_siaga": "Status : Siaga 3",
      "tanggal": "2025-01-01T13:50:00"},
     {"nama_pintu_air": "Pintu Air Manggarai", "tinggi_air": "640", "tinggi_air_sebelumnya": "630",
      "siaga1": "950", "siaga2": "850", "siaga3": "750", "status_siaga": "Status : Normal",
      "tanggal": "2025-01-01T13:50:00"}],
   "bmkg_alerts": [{"event": "Hujan lebat", "area": "Jakarta Selatan"}]}'::jsonb,
 '2025-01-01T07:00:00+00:00'),
('decision:2025-01-01T01:00:00+00:00',
 '{"t": "2025-01-01T01:00:00+00:00", "level": "SAFE",    "chance": 0.08, "layer": "L3_LEARNED", "source": "test"}',
 '2025-01-01T01:00:00+00:00'),
('decision:2025-01-01T04:00:00+00:00',
 '{"t": "2025-01-01T04:00:00+00:00", "level": "WATCH",   "chance": 0.31, "layer": "L3_LEARNED", "source": "test"}',
 '2025-01-01T04:00:00+00:00'),
('decision:2025-01-01T07:00:00+00:00',
 '{"t": "2025-01-01T07:00:00+00:00", "level": "ALERT",   "chance": 0.70, "layer": "L3_LEARNED", "source": "test"}',
 '2025-01-01T07:00:00+00:00'),
('decision:2025-01-01T08:00:00+00:00',
 '{"t": "2025-01-01T08:00:00+00:00", "level": "DANGER",  "chance": 0.83, "layer": "L1_SIAGA",   "source": "test"}',
 '2025-01-01T08:00:00+00:00');

INSERT INTO test_results
SELECT 1, 'Five snapshot rows saved and read back', '5 rows',
       CASE WHEN count(*) = 5 THEN 'PASS' ELSE 'FAIL (' || count(*) || ')' END
FROM realtime_snapshot_store
WHERE fetched_at BETWEEN '2025-01-01' AND '2025-01-02';

INSERT INTO test_results
SELECT 2, 'Highest level of 1 Jan 2025 from the decision rows', 'DANGER',
       CASE WHEN max(CASE snapshot->>'level' WHEN 'SAFE' THEN 0 WHEN 'WATCH' THEN 1
                      WHEN 'ALERT' THEN 2 WHEN 'DANGER' THEN 3 END) = 3
            THEN 'PASS' ELSE 'FAIL' END
FROM realtime_snapshot_store
WHERE id LIKE 'decision:2025-01-01%';

INSERT INTO test_results
SELECT 3, 'Water level of one post read from the JSON', 'Katulampa 160 cm, Siaga 2',
       CASE WHEN p->>'tinggi_air' = '160' AND p->>'status_siaga' = 'Status : Siaga 2'
            THEN 'PASS' ELSE 'FAIL' END
FROM realtime_snapshot_store, jsonb_array_elements(snapshot->'poskobanjir') p
WHERE id = 'history:2025-01-01T07:00:00+00:00' AND p->>'nama_pintu_air' = 'Bendung Katulampa';

-- Saving the same id again updates the row (the server does this every 15 minutes).
INSERT INTO realtime_snapshot_store (id, snapshot, fetched_at)
VALUES ('decision:2025-01-01T08:00:00+00:00',
        '{"level": "ALERT", "chance": 0.75, "source": "test"}', '2025-01-01T08:00:00+00:00')
ON CONFLICT (id) DO UPDATE SET snapshot = EXCLUDED.snapshot;

INSERT INTO test_results
SELECT 4, 'Saving an existing id updates it, no copy', '1 row, level ALERT',
       CASE WHEN count(*) = 1 AND max(snapshot->>'level') = 'ALERT' THEN 'PASS' ELSE 'FAIL' END
FROM realtime_snapshot_store WHERE id = 'decision:2025-01-01T08:00:00+00:00';

-- ---------- 2. Community reports ----------

INSERT INTO community_reports
    (id, reporter_name, device_id, severity, message, lat, lon, location_label, created_at)
VALUES
('00000000-0000-4000-8000-000000000001', '[TEST]', 'test-device-1', 'alert',
 'Air naik sampai lutut di depan gang, sekitar 50 cm.', -6.2245, 106.8655,
 'Kampung Melayu, Jatinegara', '2025-01-01T08:10:00+00:00'),
('00000000-0000-4000-8000-000000000002', '[TEST]', 'test-device-2', 'safe',
 'Jalan sudah kering, bisa dilewati motor.', -6.2610, 106.7990,
 'Petogogan, Kebayoran Baru', '2025-01-02T02:00:00+00:00');

INSERT INTO test_results
SELECT 5, 'Two reports saved, newest first', 'safe, then alert',
       CASE WHEN string_agg(severity, ',' ORDER BY created_at DESC) = 'safe,alert'
            THEN 'PASS' ELSE 'FAIL' END
FROM community_reports WHERE reporter_name = '[TEST]';

INSERT INTO test_results
SELECT 6, 'A new report starts as not verified', 'verified = false',
       CASE WHEN bool_and(NOT verified) THEN 'PASS' ELSE 'FAIL' END
FROM community_reports WHERE reporter_name = '[TEST]';

-- Wrong severity must be refused by the CHECK rule.
DO $$
BEGIN
    INSERT INTO community_reports (reporter_name, device_id, severity, message, lat, lon)
    VALUES ('[TEST]', 'test-device-3', 'danger', 'wrong level', -6.2, 106.8);
    INSERT INTO test_results VALUES (7, 'Severity other than alert/safe is refused', 'error', 'FAIL (saved)');
EXCEPTION WHEN check_violation THEN
    INSERT INTO test_results VALUES (7, 'Severity other than alert/safe is refused', 'error', 'PASS');
END $$;

-- A report without a message must be refused.
DO $$
BEGIN
    INSERT INTO community_reports (reporter_name, device_id, severity, message, lat, lon)
    VALUES ('[TEST]', 'test-device-3', 'alert', NULL, -6.2, 106.8);
    INSERT INTO test_results VALUES (8, 'Report without a message is refused', 'error', 'FAIL (saved)');
EXCEPTION WHEN not_null_violation THEN
    INSERT INTO test_results VALUES (8, 'Report without a message is refused', 'error', 'PASS');
END $$;

-- ---------- 3. Likes, comments and flags ----------

INSERT INTO report_votes (report_id, device_id, value) VALUES
('00000000-0000-4000-8000-000000000001', 'test-device-2', 1),
('00000000-0000-4000-8000-000000000001', 'test-device-4', 1),
('00000000-0000-4000-8000-000000000001', 'test-device-5', -1);

INSERT INTO test_results
SELECT 9, 'Likes and dislikes counted', '2 likes, 1 dislike',
       CASE WHEN count(*) FILTER (WHERE value = 1) = 2 AND count(*) FILTER (WHERE value = -1) = 1
            THEN 'PASS' ELSE 'FAIL' END
FROM report_votes WHERE report_id = '00000000-0000-4000-8000-000000000001';

-- One device may vote once per report.
DO $$
BEGIN
    INSERT INTO report_votes (report_id, device_id, value)
    VALUES ('00000000-0000-4000-8000-000000000001', 'test-device-2', 1);
    INSERT INTO test_results VALUES (10, 'Second vote from the same device is refused', 'error', 'FAIL (saved)');
EXCEPTION WHEN unique_violation THEN
    INSERT INTO test_results VALUES (10, 'Second vote from the same device is refused', 'error', 'PASS');
END $$;

INSERT INTO report_comments (report_id, device_id, author, message) VALUES
('00000000-0000-4000-8000-000000000001', 'test-device-4', '[TEST]', 'Benar, di gang sebelah juga sudah masuk rumah.');

DO $$
BEGIN
    INSERT INTO report_comments (report_id, device_id, author, message)
    VALUES ('00000000-0000-4000-8000-000000000001', 'test-device-4', '[TEST]', '   ');
    INSERT INTO test_results VALUES (11, 'Empty comment is refused', 'error', 'FAIL (saved)');
EXCEPTION WHEN check_violation THEN
    INSERT INTO test_results VALUES (11, 'Empty comment is refused', 'error', 'PASS');
END $$;

DO $$
BEGIN
    INSERT INTO report_comments (report_id, device_id, author, message)
    VALUES ('00000000-0000-4000-8000-000000000001', 'test-device-4', '[TEST]', repeat('a', 301));
    INSERT INTO test_results VALUES (12, 'Comment over 300 characters is refused', 'error', 'FAIL (saved)');
EXCEPTION WHEN string_data_right_truncation THEN
    INSERT INTO test_results VALUES (12, 'Comment over 300 characters is refused', 'error', 'PASS');
END $$;

INSERT INTO report_flags (report_id, device_id, reason) VALUES
('00000000-0000-4000-8000-000000000002', 'test-device-1', 'wrong'),
('00000000-0000-4000-8000-000000000002', 'test-device-4', 'spam'),
('00000000-0000-4000-8000-000000000002', 'test-device-5', 'wrong');

INSERT INTO test_results
SELECT 13, 'Three flags on one report (the site then hides it)', '3 flags',
       CASE WHEN count(*) = 3 THEN 'PASS' ELSE 'FAIL' END
FROM report_flags WHERE report_id = '00000000-0000-4000-8000-000000000002';

DO $$
BEGIN
    INSERT INTO report_flags (report_id, device_id, reason)
    VALUES ('00000000-0000-4000-8000-000000000001', 'test-device-5', 'boring');
    INSERT INTO test_results VALUES (14, 'Flag with an unknown reason is refused', 'error', 'FAIL (saved)');
EXCEPTION WHEN check_violation THEN
    INSERT INTO test_results VALUES (14, 'Flag with an unknown reason is refused', 'error', 'PASS');
END $$;

DO $$
BEGIN
    INSERT INTO report_votes (report_id, device_id, value)
    VALUES ('00000000-0000-4000-8000-0000000000ff', 'test-device-1', 1);
    INSERT INTO test_results VALUES (15, 'Vote on a report that does not exist is refused', 'error', 'FAIL (saved)');
EXCEPTION WHEN foreign_key_violation THEN
    INSERT INTO test_results VALUES (15, 'Vote on a report that does not exist is refused', 'error', 'PASS');
END $$;

-- Deleting a report also deletes its votes, comments and flags.
DELETE FROM community_reports WHERE id = '00000000-0000-4000-8000-000000000001';

INSERT INTO test_results
SELECT 16, 'Deleting a report removes its votes and comments', '0 left',
       CASE WHEN (SELECT count(*) FROM report_votes    WHERE report_id = '00000000-0000-4000-8000-000000000001')
               + (SELECT count(*) FROM report_comments WHERE report_id = '00000000-0000-4000-8000-000000000001') = 0
            THEN 'PASS' ELSE 'FAIL' END;

SELECT no, test, expected, result FROM test_results ORDER BY no;

ROLLBACK;   -- change to COMMIT; to keep the test rows
