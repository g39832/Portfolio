#!/usr/bin/env python3
"""hostinfo.py: a real little command-line tool, with --help, options and exit codes."""
import argparse
import subprocess
import sys


def run(cmd):
    """Run a command (a list, never one long string) and return what it printed."""
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
    if r.returncode != 0:
        sys.exit(f"{cmd[0]} failed ({r.returncode}): {r.stderr.strip()}")
    return r.stdout.strip()


parser = argparse.ArgumentParser(description="Show facts about this machine.")
parser.add_argument("path", nargs="?", default="/", help="which disk to look at (default: /)")
parser.add_argument("--kernel", action="store_true", help="show the kernel version too")
args = parser.parse_args()

print("host:  ", run(["hostname"]))
if args.kernel:
    print("kernel:", run(["uname", "-r"]))
print("disk:  ", run(["df", "-h", "--output=pcent", args.path]).split()[-1], "used on", args.path)
