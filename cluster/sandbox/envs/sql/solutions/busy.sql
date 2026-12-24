SELECT node_id, COUNT(*) FROM services WHERE node_id IS NOT NULL GROUP BY node_id HAVING COUNT(*) > 1;
