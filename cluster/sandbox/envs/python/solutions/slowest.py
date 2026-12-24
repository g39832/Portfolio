slowest = 0
with open("data/access.log") as f:
    for line in f:
        ip, method, path, status, ms = line.split()
        if int(ms) > slowest:
            slowest, where = int(ms), path
print(where, slowest)
