#!/usr/bin/env python3
"""unsafe.py NAME: looks up a service. It has a famous security hole: don't copy it."""
import sqlite3
import sys

con = sqlite3.connect("data/homelab.db")
query = f"SELECT name, port FROM services WHERE name = '{sys.argv[1]}'"
print("asking:", query)
for row in con.execute(query):
    print(row)
