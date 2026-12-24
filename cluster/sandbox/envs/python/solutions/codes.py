from collections import Counter

with open("data/access.log") as f:
    counts = Counter(line.split()[3] for line in f)
for code, n in sorted(counts.items()):
    print(code, n)
