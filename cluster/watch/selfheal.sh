#!/bin/bash
# Runs on the mini PC as a root service. If the main drive drops out (root filesystem goes
# read-only, as it did on 2026-12-17), restart the machine by itself instead of sitting stuck.
# After the drive is gone no program can be loaded from it, so after start-up this loop uses
# only bash built-ins (read, echo, [[ ]]) and the kernel's /proc files, which need no drive.
echo 1 > /proc/sys/kernel/sysrq                     # allow the emergency restart below
F=/run/minipc-selfheal.fifo; rm -f "$F"; mkfifo "$F"   # (mkfifo runs once, while the drive is fine)
exec 3<> "$F"                                       # a pipe nothing writes to: `read -t` on it = sleep
up=0
while :; do
  read -r up _ < /proc/uptime
  if [[ ${up%.*} -gt 600 ]]; then                   # not in the first 10 minutes after a start
    bad=""
    while read -r dev mnt fs opts _; do
      [[ $mnt == / && ( $opts == ro,* || $opts == *emergency_ro* ) ]] && bad="$dev $opts"
    done < /proc/mounts
    if [[ -n $bad ]]; then
      echo "<0>selfheal: root filesystem read-only ($bad), restarting" > /dev/kmsg
      echo s > /proc/sysrq-trigger                  # save what can still be saved
      read -t 5 <&3
      echo b > /proc/sysrq-trigger                  # restart now
    fi
  fi
  read -t 30 <&3
done
