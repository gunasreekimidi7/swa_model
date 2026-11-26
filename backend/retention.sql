-- Schedule this script daily (for example via Supabase scheduled jobs or a protected operator job).
-- Change the intervals only after adopting and publishing a revised retention policy.
BEGIN;
DELETE FROM analytics_events WHERE created_at < now() - interval '180 days';
DELETE FROM feedback WHERE created_at < now() - interval '730 days';
DELETE FROM quiz_submissions WHERE submitted_at < now() - interval '730 days';
COMMIT;
