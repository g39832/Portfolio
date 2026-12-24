#!/usr/bin/env python3
"""top_ips.py: who asked for the most pages that don't exist?"""
from collections import Counter

counts = Counter()
with open("data/access.log") as log:
    for line in log:
        ip, method, path, status, ms = line.split()
        if status == "404":
            counts[ip] += 1

for ip, n in counts.most_common(3):
    print(f"{n:>3}  {ip}")
