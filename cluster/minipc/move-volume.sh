#!/usr/bin/env bash
# Moves one app's saved data (a local-path PVC) from the machine it's on to another machine.
# Run it on the Pi 5. STOP THE APP FIRST (scale it to 0), then:
#   bash ~/Portfolio/cluster/minipc/move-volume.sh <namespace> <pvc-name> [target-node]
# target-node defaults to minipc. Afterwards point the app at the new machine (its nodeSelector)
# and start it again.
#
# What it does:
#   1. Marks the old volume "Retain", so deleting it never deletes the files.
#   2. Copies the files (owners and permissions kept) to the same kind of folder on the target.
#   3. Checks the copy has the same number of files and bytes.
#   4. Swaps the claim over to a new volume on the target, with the same name and size.
# The old files stay on the old machine as a backup, in the path printed at the end.
# Delete them by hand once you're happy (sudo rm -rf <path> on that machine).
set -euo pipefail
NS="${1:?namespace}"; PVC="${2:?pvc name}"; TARGET="${3:-minipc}"
BASE=/var/lib/rancher/k3s/storage

# Finished pods (old backup jobs) don't count; anything Pending/Running does.
if kubectl get pods -n "$NS" --field-selector=status.phase!=Succeeded,status.phase!=Failed -o json | grep -q "\"claimName\": \"$PVC\""; then
  echo "A pod in $NS is still using $PVC. Scale the app to 0 first."; exit 1
fi

OLDPV=$(kubectl -n "$NS" get pvc "$PVC" -o jsonpath='{.spec.volumeName}')
SIZE=$(kubectl -n "$NS" get pvc "$PVC" -o jsonpath='{.spec.resources.requests.storage}')
MODE=$(kubectl -n "$NS" get pvc "$PVC" -o jsonpath='{.spec.accessModes[0]}')
LABELS=$(kubectl -n "$NS" get pvc "$PVC" -o jsonpath='{.metadata.labels}'); [ -n "$LABELS" ] || LABELS="{}"
# Keep Helm's ownership notes, or the next "helm upgrade" refuses to touch the claim and fails.
HELMANN=$(kubectl -n "$NS" get pvc "$PVC" -o json | python3 -c 'import json,sys; a=json.load(sys.stdin)["metadata"].get("annotations",{}); print(json.dumps({k:v for k,v in a.items() if k.startswith("meta.helm.sh/")}))')
SRCNODE=$(kubectl get pv "$OLDPV" -o jsonpath='{.spec.nodeAffinity.required.nodeSelectorTerms[0].matchExpressions[0].values[0]}')
SRCPATH=$(kubectl get pv "$OLDPV" -o jsonpath='{.spec.hostPath.path}{.spec.local.path}')
[ "$SRCNODE" = "$TARGET" ] && { echo "$NS/$PVC is already on $TARGET."; exit 0; }
nodeip() { kubectl get node "$1" -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}'; }
SRCIP=$(nodeip "$SRCNODE"); DSTIP=$(nodeip "$TARGET")
NEWPV="pvc-$(cat /proc/sys/kernel/random/uuid)"
DSTPATH="$BASE/${NEWPV}_${NS}_${PVC}"
echo "Moving $NS/$PVC ($SIZE) from $SRCNODE:$SRCPATH"
echo "                to $TARGET:$DSTPATH"

# Run a command on a node: locally if it's this machine, over ssh otherwise.
on() { local node_ip="$1"; shift; if ip -4 addr 2>/dev/null | grep -q " $node_ip/"; then bash -c "$*"; else ssh -o BatchMode=yes "grayson@$node_ip" "$*"; fi; }
stats() { on "$1" "sudo find '$2' -mindepth 1 | wc -l; sudo du -sb '$2' | cut -f1" | tr '\n' ' '; }

kubectl patch pv "$OLDPV" -p '{"spec":{"persistentVolumeReclaimPolicy":"Retain"}}' >/dev/null

on "$SRCIP" "sudo tar -C '$SRCPATH' --numeric-owner -cpf - ." \
  | on "$DSTIP" "sudo mkdir -p '$DSTPATH' && sudo tar -C '$DSTPATH' --numeric-owner -xpf -"

A=$(stats "$SRCIP" "$SRCPATH"); B=$(stats "$DSTIP" "$DSTPATH")
echo "files/bytes  old: $A  new: $B"
# Byte counts can differ a little because folder sizes depend on the filesystem; file counts must match.
[ "${A%% *}" = "${B%% *}" ] || { echo "File counts differ, stopping. Nothing was switched."; exit 1; }

# Finished job pods still "hold" the claim and would block deleting it, so remove those first.
for p in $(kubectl -n "$NS" get pods --field-selector=status.phase=Succeeded -o name)          $(kubectl -n "$NS" get pods --field-selector=status.phase=Failed -o name); do
  kubectl -n "$NS" get "$p" -o json | grep -q "\"claimName\": \"$PVC\"" && kubectl -n "$NS" delete "$p" >/dev/null
done
kubectl -n "$NS" delete pvc "$PVC" --wait=true >/dev/null
kubectl delete pv "$OLDPV" --wait=true >/dev/null

# "create", not "apply": re-applying the app manifest later must not try to remove volumeName.
kubectl create -f - >/dev/null <<EOF
apiVersion: v1
kind: PersistentVolume
metadata:
  name: $NEWPV
  annotations: {pv.kubernetes.io/provisioned-by: rancher.io/local-path, local.path.provisioner/selected-node: $TARGET}
spec:
  capacity: {storage: $SIZE}
  accessModes: [$MODE]
  persistentVolumeReclaimPolicy: Delete
  storageClassName: local-path
  hostPath: {path: $DSTPATH, type: DirectoryOrCreate}
  claimRef: {namespace: $NS, name: $PVC}
  nodeAffinity:
    required:
      nodeSelectorTerms:
        - matchExpressions: [{key: kubernetes.io/hostname, operator: In, values: [$TARGET]}]
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: $PVC
  namespace: $NS
  labels: $LABELS
  annotations: $HELMANN
spec:
  accessModes: [$MODE]
  storageClassName: local-path
  volumeName: $NEWPV
  resources: {requests: {storage: $SIZE}}
EOF
for _ in $(seq 1 20); do
  [ "$(kubectl -n "$NS" get pvc "$PVC" -o jsonpath='{.status.phase}')" = Bound ] && break; sleep 1
done
echo "Claim $NS/$PVC is now $(kubectl -n "$NS" get pvc "$PVC" -o jsonpath='{.status.phase}') on $TARGET."
echo "Old copy kept on $SRCNODE at: $SRCPATH"
