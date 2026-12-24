#!/bin/bash
set -e
docker rm -f sql-pg >/dev/null 2>&1 || true
docker run -d --name sql-pg -e POSTGRES_PASSWORD=practice -e POSTGRES_DB=homelab postgres:17-alpine
until docker exec sql-pg pg_isready -q -h 127.0.0.1; do sleep 0.5; done
docker exec sql-pg psql -U postgres -d homelab \
  -c "CREATE TABLE services (id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY, name TEXT NOT NULL, port INTEGER)" \
  -c "INSERT INTO services (name, port) VALUES ('web', 30080), ('blog', 5080), ('ledger', 30505)"
