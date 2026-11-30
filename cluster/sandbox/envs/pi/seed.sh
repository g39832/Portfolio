#!/bin/bash
# Real Pi lab: nothing to seed. The SSH config, key and ssh wrapper are written by
# envs/pi/bashrc every time a shell starts, so fixes there reach labs that were seeded before.
set -e
mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"
