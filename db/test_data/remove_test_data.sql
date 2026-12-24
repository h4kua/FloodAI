-- Removes the rows of seed_test_data.sql if it was run with COMMIT.
-- Only test rows match these conditions; real data is not touched.
BEGIN;
DELETE FROM community_reports       WHERE reporter_name = '[TEST]' AND device_id LIKE 'test-device-%';
DELETE FROM realtime_snapshot_store WHERE fetched_at >= '2025-01-01' AND fetched_at < '2025-01-03'
                                      AND (snapshot->>'source' = 'test' OR id LIKE 'history:2025-01-01%');
COMMIT;
