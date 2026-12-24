SELECT service, ROUND(100.0 * COUNT(*) FILTER (WHERE up) / COUNT(*), 1) AS uptime
FROM checks
WHERE at > now() - INTERVAL '24 hours'
GROUP BY service
ORDER BY uptime, service;
