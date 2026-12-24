# SQL and databases
Ask with: db "SELECT * FROM services". For the tasks, write the query in a file with nano queries/name.sql and try it with: db < queries/name.sql. Broke the data? db-reset puts it back.

## List the public services
Write ~/queries/public.sql: the `name` and `port` of every service that's public, in alphabetical order.
hint: SELECT name, port FROM services ... then a WHERE and an ORDER BY
hint: public holds 1 for yes and 0 for no
check: python3 "$SANDBOX/envs/sql/check.py" public
solve: cp "$SANDBOX/envs/sql/solutions/public.sql" queries/

## Find the slowest deploys
Write ~/queries/slowest.sql: the `version` and `seconds` of the three slowest deploys, slowest first.
hint: ORDER BY sorts from low to high. DESC turns it around.
hint: LIMIT 3 at the very end
check: python3 "$SANDBOX/envs/sql/check.py" slowest
solve: cp "$SANDBOX/envs/sql/solutions/slowest.sql" queries/

## Count deploys by result
Write ~/queries/results.sql: each deploy `status` and how many deploys ended that way, most common first.
hint: One row per status is GROUP BY status
hint: You can sort by COUNT(*) too
check: python3 "$SANDBOX/envs/sql/check.py" results
solve: cp "$SANDBOX/envs/sql/solutions/results.sql" queries/

## Find the busy machines
Write ~/queries/busy.sql: the `node_id` and number of services of every node that runs **more than one** service. A service without a node doesn't count.
hint: WHERE looks at rows before they're grouped, HAVING looks at the groups
hint: WHERE node_id IS NOT NULL, then GROUP BY node_id, then HAVING COUNT(*) > 1
check: python3 "$SANDBOX/envs/sql/check.py" busy
solve: cp "$SANDBOX/envs/sql/solutions/busy.sql" queries/

## What runs where?
Write ~/queries/where.sql: each service's name and the **name** of its node, sorted by service name. Leave out services that run nowhere.
hint: Two tables: FROM services s JOIN nodes n ON ...
hint: The rows that belong together have n.id = s.node_id
check: python3 "$SANDBOX/envs/sql/check.py" where
solve: cp "$SANDBOX/envs/sql/solutions/where.sql" queries/

## Which services never had an incident?
Write ~/queries/quiet.sql: the names of services with no incidents at all, sorted by name.
hint: A LEFT JOIN keeps services that have no match, with NULL in the incident columns
hint: Then keep only the rows WHERE i.id IS NULL
check: python3 "$SANDBOX/envs/sql/check.py" quiet
solve: cp "$SANDBOX/envs/sql/solutions/quiet.sql" queries/

## Total the downtime
Write ~/queries/downtime.sql: every service's name and its total incident minutes, most first, then by name. A service without incidents must show `0`, not an empty spot.
hint: LEFT JOIN incidents, then GROUP BY the service
hint: SUM of nothing is NULL. COALESCE(SUM(i.minutes), 0) turns that into 0.
check: python3 "$SANDBOX/envs/sql/check.py" downtime
solve: cp "$SANDBOX/envs/sql/solutions/downtime.sql" queries/

## Move everything off pi2
Write ~/queries/move.sql: in **one transaction**, move every service on `pi2` to `minipc`, then delete the node `pi2`. Look the nodes up by name, not by number.
hint: BEGIN; first, COMMIT; last
hint: UPDATE services SET node_id = (SELECT id FROM nodes WHERE name = 'minipc') WHERE node_id = (...)
hint: Order matters: a node can't go while a service still points at it
check: python3 "$SANDBOX/envs/sql/check.py" move
solve: cp "$SANDBOX/envs/sql/solutions/move.sql" queries/

## Clean up old failures
Write ~/queries/cleanup.sql: delete the deploys that `failed` **before** July 1, 2026, and nothing else.
hint: Write it as a SELECT first and look at what it finds. It should be two rows.
hint: Dates written as 2026-07-01 can be compared with < like text
check: python3 "$SANDBOX/envs/sql/check.py" cleanup
solve: cp "$SANDBOX/envs/sql/solutions/cleanup.sql" queries/

## Design a certificates table
Write ~/queries/certs.sql that creates a table `certs` with `id` (primary key), `service_id`, `domain` and `expires_on`. The database itself must refuse: a certificate without a domain, the same domain twice, a certificate without an expiry date, and a service_id that doesn't exist.
hint: The rules go behind the column: NOT NULL, UNIQUE
hint: service_id INTEGER NOT NULL REFERENCES services(id)
check: python3 "$SANDBOX/envs/sql/check.py" certs
solve: cp "$SANDBOX/envs/sql/solutions/certs.sql" queries/

## Make a slow query fast
This query reads all 60,000 requests: `SELECT * FROM requests WHERE service_id = 2 AND at >= '2026-09-29'`. Write ~/queries/index.sql that creates **one** index, so the database can jump straight to the rows for both conditions.
hint: See what it does now: db "EXPLAIN QUERY PLAN SELECT ...". SCAN means it reads everything.
hint: One index on two columns. The column compared with = goes first.
check: python3 "$SANDBOX/envs/sql/check.py" index
solve: cp "$SANDBOX/envs/sql/solutions/index.sql" queries/

## Run a Postgres server
Start a container named `sql-pg` from `postgres:17-alpine` in the background, with a database called `homelab` and a password of your choice. In it, create a table `services` (`id`, `name`, `port`) with at least 3 rows.
hint: Settings go in as environment variables: -e POSTGRES_PASSWORD=... -e POSTGRES_DB=homelab
hint: docker exec -it sql-pg psql -U postgres -d homelab opens a prompt. \q leaves it.
hint: id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY gives each row its own number
check: python3 "$SANDBOX/envs/sql/check.py" postgres
solve: bash "$SANDBOX/envs/sql/solutions/postgres.sh"

## Give an app less power
In the `homelab` database on sql-pg, create a user `reader` that can log in and read `services`, but can't change it.
hint: CREATE ROLE reader LOGIN PASSWORD '...';
hint: GRANT SELECT ON services TO reader;
check: python3 "$SANDBOX/envs/sql/check.py" reader
solve: docker exec sql-pg psql -U postgres -d homelab -c "CREATE ROLE reader LOGIN PASSWORD 'read-only'" -c "GRANT SELECT ON services TO reader"

## Back up and really restore
Dump the `homelab` database from sql-pg into ~/answers/homelab-pg.sql, then restore it into a **new** database on the same server called `restore_test`.
hint: docker exec sql-pg pg_dump -U postgres homelab > answers/homelab-pg.sql
hint: docker exec sql-pg createdb -U postgres restore_test
hint: docker exec -i sql-pg psql -U postgres -d restore_test < answers/homelab-pg.sql (the -i lets the file in)
check: python3 "$SANDBOX/envs/sql/check.py" restore
solve: docker exec sql-pg pg_dump -U postgres homelab > answers/homelab-pg.sql && docker exec sql-pg createdb -U postgres restore_test && docker exec -i sql-pg psql -q -U postgres -d restore_test < answers/homelab-pg.sql

## Look something up, safely
Write ~/scripts/deploys.py. `python3 scripts/deploys.py ledger` prints how many deploys that service has had, as just a number, from data/homelab.db. A strange name like `x' OR '1'='1` must simply give 0.
hint: scripts/unsafe.py shows how **not** to do it
hint: con.execute("... WHERE s.name = ?", (name,)) lets the database fill in the value
hint: fetchone()[0] is the first column of the first row
check: python3 "$SANDBOX/envs/sql/check.py" safe
solve: cp "$SANDBOX/envs/sql/solutions/deploys.py" scripts/

## Write a migration runner
Write ~/migrate/migrate.py. `python3 migrate/migrate.py some.db` runs every file in ~/migrate/migrations it hasn't run on that database yet, in order, and remembers them in a table `schema_migrations`. Run again, it does nothing. If a file fails, exit with an error, and don't mark that file as done.
hint: sorted(...) puts 001 before 002. os.path.dirname(os.path.abspath(__file__)) is the folder your script is in.
hint: CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)
hint: con.executescript("BEGIN;" + sql + "COMMIT;") runs a whole file as one transaction
check: python3 "$SANDBOX/envs/sql/check.py" migrate
solve: cp "$SANDBOX/envs/sql/solutions/migrate.py" migrate/
