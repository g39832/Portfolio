#!/usr/bin/env bash
# Joins the mini PC (Lenovo, Ubuntu Server, amd64) to the k3s cluster as a worker node.
# Run it ON the mini PC. The token comes from the Pi 5:
#   ssh grayson@100.65.25.77 sudo cat /var/lib/rancher/k3s/server/node-token   (the mini PC is the server since 2026-12-02)
# then on the mini PC:
#   K3S_TOKEN='<that token>' bash join.sh
#
# Same k3s version as the Pis, so all three nodes match. Every image the cluster runs is built for
# arm64 and amd64, so apps can be scheduled here; the ones pinned to raspberrypi or pi2 stay put
# until they're moved on purpose (their data lives on that Pi).
set -euo pipefail
: "${K3S_TOKEN:?set K3S_TOKEN first (see the top of this file)}"
SERVER="${SERVER:-https://100.65.25.77:6443}"   # the mini PC, by its Tailscale IP (never changes)
VERSION="${VERSION:-v1.37.2+k3s1}"

curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION="$VERSION" K3S_URL="$SERVER" K3S_TOKEN="$K3S_TOKEN" \
  sh -s - agent --node-name minipc

echo
echo "Joined. Check from the Pi 5:  kubectl get nodes -o wide"
