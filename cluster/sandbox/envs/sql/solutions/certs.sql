CREATE TABLE certs (
  id         INTEGER PRIMARY KEY,
  service_id INTEGER NOT NULL REFERENCES services(id),
  domain     TEXT NOT NULL UNIQUE,
  expires_on TEXT NOT NULL
);
