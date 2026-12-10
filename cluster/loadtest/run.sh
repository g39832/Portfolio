#!/usr/bin/env bash
# Runs the k6 load test inside the cluster and prints the summary.   bash cluster/loadtest/run.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
kubectl -n graysoncodes create configmap k6-web --from-file="$here/web.js" --dry-run=client -o yaml | kubectl apply -f -
kubectl -n graysoncodes delete job k6-web --ignore-not-found
kubectl apply -f "$here/job.yaml"
kubectl -n graysoncodes wait --for=condition=ready pod -l job-name=k6-web --timeout=120s || true
kubectl -n graysoncodes logs -f job/k6-web
kubectl -n graysoncodes wait --for=condition=complete job/k6-web --timeout=30s && echo "PASSED: all thresholds met" || { echo "FAILED: a threshold was missed (see above)"; exit 1; }
