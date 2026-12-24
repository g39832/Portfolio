import os
import sqlite3
import sys

folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "migrations")
con = sqlite3.connect(sys.argv[1])
con.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)")
con.commit()
done = {row[0] for row in con.execute("SELECT name FROM schema_migrations")}
for name in sorted(n for n in os.listdir(folder) if n.endswith(".sql")):
    if name in done:
        continue
    with open(os.path.join(folder, name)) as f:
        sql = f.read()
    try:
        con.executescript(f"BEGIN;\n{sql}\nINSERT INTO schema_migrations VALUES ('{name}');\nCOMMIT;")
    except sqlite3.Error as e:
        con.rollback()
        sys.exit(f"{name} failed: {e}")
    print("applied", name)
