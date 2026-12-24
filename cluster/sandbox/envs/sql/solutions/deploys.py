import sqlite3
import sys

con = sqlite3.connect("data/homelab.db")
query = "SELECT COUNT(*) FROM deploys d JOIN services s ON s.id = d.service_id WHERE s.name = ?"
print(con.execute(query, (sys.argv[1],)).fetchone()[0])
