SELECT s.name, COALESCE(SUM(i.minutes), 0) AS minutes
FROM services s LEFT JOIN incidents i ON i.service_id = s.id
GROUP BY s.id
ORDER BY minutes DESC, s.name;
