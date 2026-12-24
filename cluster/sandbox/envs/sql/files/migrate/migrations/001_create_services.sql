CREATE TABLE services (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
INSERT INTO services (name) VALUES ('web'), ('blog');
