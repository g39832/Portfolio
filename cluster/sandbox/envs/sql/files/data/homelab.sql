-- homelab.sql: the practice database. "db-reset" builds data/homelab.db from this file again.
PRAGMA foreign_keys = ON;

CREATE TABLE nodes (
  id     INTEGER PRIMARY KEY,
  name   TEXT NOT NULL UNIQUE,
  arch   TEXT NOT NULL,
  ram_gb INTEGER NOT NULL
);

CREATE TABLE services (
  id      INTEGER PRIMARY KEY,
  name    TEXT NOT NULL UNIQUE,
  node_id INTEGER REFERENCES nodes(id),      -- NULL: not running anywhere
  port    INTEGER,
  public  INTEGER NOT NULL DEFAULT 0         -- 1 = on the internet, 0 = only at home
);

CREATE TABLE deploys (
  id          INTEGER PRIMARY KEY,
  service_id  INTEGER NOT NULL REFERENCES services(id),
  version     TEXT NOT NULL,
  status      TEXT NOT NULL CHECK (status IN ('ok', 'failed', 'rolled back')),
  seconds     INTEGER NOT NULL,
  deployed_at TEXT NOT NULL                  -- YYYY-MM-DD
);

CREATE TABLE incidents (
  id         INTEGER PRIMARY KEY,
  service_id INTEGER NOT NULL REFERENCES services(id),
  started_at TEXT NOT NULL,
  minutes    INTEGER NOT NULL,
  cause      TEXT                            -- NULL: nobody found out
);

CREATE TABLE requests (
  id         INTEGER PRIMARY KEY,
  service_id INTEGER NOT NULL,
  path       TEXT NOT NULL,
  status     INTEGER NOT NULL,
  ms         INTEGER NOT NULL,
  at         TEXT NOT NULL                   -- YYYY-MM-DD HH:MM:SS
);

INSERT INTO nodes (id, name, arch, ram_gb) VALUES
  (1, 'pi5', 'arm64', 8), (2, 'pi2', 'arm64', 2), (3, 'minipc', 'amd64', 38), (4, 'spare', 'amd64', 16);

INSERT INTO services (id, name, node_id, port, public) VALUES
  (1, 'web', 1, 30080, 1), (2, 'blog', 3, 5080, 1), (3, 'ledger', 3, 30505, 1),
  (4, 'jellyfin', 3, 30096, 0), (5, 'pihole', 2, 30880, 0), (6, 'grafana', 3, 30030, 0),
  (7, 'old-wiki', NULL, NULL, 0);

INSERT INTO deploys (id, service_id, version, status, seconds, deployed_at) VALUES
  (1, 1, '1.0.0', 'ok', 41, '2026-05-02'),          (2, 2, '1.0.0', 'ok', 63, '2026-05-04'),
  (3, 3, '0.9.0', 'failed', 212, '2026-05-11'),     (4, 3, '0.9.1', 'ok', 88, '2026-05-11'),
  (5, 1, '1.1.0', 'ok', 39, '2026-05-20'),          (6, 6, '11.0', 'ok', 120, '2026-06-01'),
  (7, 4, '10.10', 'ok', 145, '2026-06-03'),         (8, 3, '1.0.0', 'failed', 301, '2026-06-09'),
  (9, 3, '1.0.0', 'ok', 92, '2026-06-10'),          (10, 2, '1.1.0', 'rolled back', 71, '2026-06-18'),
  (11, 2, '1.1.1', 'ok', 66, '2026-06-19'),         (12, 1, '1.2.0', 'ok', 44, '2026-07-02'),
  (13, 5, '2026.05', 'ok', 58, '2026-07-05'),       (14, 3, '1.1.0', 'ok', 95, '2026-07-14'),
  (15, 1, '1.3.0', 'failed', 187, '2026-07-21'),    (16, 1, '1.3.1', 'ok', 42, '2026-07-21'),
  (17, 6, '11.1', 'ok', 118, '2026-08-01'),         (18, 3, '1.2.0', 'rolled back', 104, '2026-08-08'),
  (19, 3, '1.2.1', 'ok', 97, '2026-08-09'),         (20, 4, '10.11', 'failed', 420, '2026-08-22'),
  (21, 4, '10.11', 'ok', 151, '2026-08-23'),        (22, 2, '1.2.0', 'ok', 64, '2026-09-03'),
  (23, 1, '1.4.0', 'ok', 40, '2026-09-15'),         (24, 3, '1.3.0', 'ok', 99, '2026-09-30');

INSERT INTO incidents (id, service_id, started_at, minutes, cause) VALUES
  (1, 3, '2026-05-11', 35, 'bad migration'), (2, 5, '2026-06-02', 120, 'SD card full'),
  (3, 3, '2026-06-09', 50, 'bad migration'), (4, 1, '2026-07-21', 12, 'wrong image tag'),
  (5, 4, '2026-08-22', 240, NULL),           (6, 5, '2026-09-01', 15, 'power cut'),
  (7, 3, '2026-09-12', 8, NULL);

-- 60,000 requests, the same ones every time.
INSERT INTO requests (service_id, path, status, ms, at)
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 60000)
SELECT 1 + (i * 7) % 6,
       CASE i % 5 WHEN 0 THEN '/' WHEN 1 THEN '/login' WHEN 2 THEN '/api/items' WHEN 3 THEN '/health' ELSE '/search' END,
       CASE WHEN i % 97 = 0 THEN 500 WHEN i % 23 = 0 THEN 404 ELSE 200 END,
       5 + (i * 37) % 400,
       datetime('2026-09-01', '+' || (i * 43) || ' seconds')
FROM n;
