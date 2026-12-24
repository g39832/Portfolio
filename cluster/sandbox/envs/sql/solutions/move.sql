BEGIN;
UPDATE services SET node_id = (SELECT id FROM nodes WHERE name = 'minipc')
WHERE node_id = (SELECT id FROM nodes WHERE name = 'pi2');
DELETE FROM nodes WHERE name = 'pi2';
COMMIT;
