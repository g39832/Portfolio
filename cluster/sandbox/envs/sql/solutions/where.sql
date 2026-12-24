SELECT s.name, n.name FROM services s JOIN nodes n ON n.id = s.node_id ORDER BY s.name;
