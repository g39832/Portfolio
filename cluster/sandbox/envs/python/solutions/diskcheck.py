import argparse
import shutil
import sys

p = argparse.ArgumentParser(description="Is this disk too full?")
p.add_argument("path", nargs="?", default="/")
p.add_argument("--warn", type=int, default=80, help="percent that counts as too full")
a = p.parse_args()
d = shutil.disk_usage(a.path)
percent = round(100 * d.used / d.total)
print(f"{a.path} is {percent}% full")
sys.exit(1 if percent >= a.warn else 0)
