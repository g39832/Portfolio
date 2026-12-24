SELECT status, COUNT(*) FROM deploys GROUP BY status ORDER BY COUNT(*) DESC;
