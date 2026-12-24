DELETE FROM deploys WHERE status = 'failed' AND deployed_at < '2026-07-01';
