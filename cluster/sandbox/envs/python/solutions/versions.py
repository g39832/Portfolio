def newest(versions):
    return max(versions, key=lambda v: [int(n) for n in v.split(".")])
