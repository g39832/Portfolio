#!/usr/bin/env python3
"""disk.py: how full is the disk, and should anyone worry?"""
import shutil


def percent_used(total, used):
    return round(100 * used / total)


def disk_status(percent, warn=80, crit=90):
    if percent >= crit:
        return "CRITICAL"
    if percent >= warn:
        return "WARNING"
    return "OK"


if __name__ == "__main__":
    disk = shutil.disk_usage("/")
    percent = percent_used(disk.total, disk.used)
    print(f"{disk_status(percent)}: / is {percent}% full")
