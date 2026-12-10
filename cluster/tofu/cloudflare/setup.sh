#!/usr/bin/env bash
# Adopts graysoncodes.org's live Cloudflare setup into OpenTofu, without changing it.
#   bash ~/Portfolio/cluster/tofu/cloudflare/setup.sh
#
# 1. Asks for a Cloudflare API token (hidden). It needs: Zone > Zone: Read, Zone > DNS: Edit,
#    Zone > Zone Settings: Edit, Account > Cloudflare Tunnel: Edit (for graysoncodes.org only).
#    The token stays in this shell's memory; it is never written to disk.
# 2. Reads the zone, the tunnel, its routes and DNS records, and writes cloudflare.auto.tfvars.json.
#    (Only IDs and hostnames: nothing secret. Commit it.)
# 3. Runs `tofu init` and `tofu plan`. It never applies. Read the plan: the first time it should
#    say "N to import, 0 to add, 0 to change, 0 to destroy" (the two TLS settings may show a change
#    if they aren't already on). Then apply yourself:  tofu apply
set -euo pipefail
cd "$(dirname "$0")"
ZONE_NAME=graysoncodes.org
API=https://api.cloudflare.com/client/v4

command -v tofu >/dev/null || { echo "tofu isn't installed (bash ~/Portfolio/cluster/devops/setup-devops-tools.sh installs it)."; exit 1; }
read -rsp "Paste the Cloudflare API token, then press Enter (it won't show): " CLOUDFLARE_API_TOKEN; echo
CLOUDFLARE_API_TOKEN="$(printf '%s' "$CLOUDFLARE_API_TOKEN" | tr -d '[:space:]')"
[ -n "$CLOUDFLARE_API_TOKEN" ] || { echo "No token entered. Nothing changed."; exit 1; }
export CLOUDFLARE_API_TOKEN

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
printf 'Authorization: Bearer %s\n' "$CLOUDFLARE_API_TOKEN" > "$TMP/auth"
cf() { curl -fsS -H @"$TMP/auth" "$API$1"; }

echo "Reading the live setup from Cloudflare..."
cf "/zones?name=$ZONE_NAME" > "$TMP/zone.json"
ZONE_ID=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["result"][0]["id"])' "$TMP/zone.json")
ACCOUNT_ID=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["result"][0]["account"]["id"])' "$TMP/zone.json")
cf "/accounts/$ACCOUNT_ID/cfd_tunnel?is_deleted=false" > "$TMP/tunnels.json"
cf "/zones/$ZONE_ID/dns_records?per_page=500" > "$TMP/dns.json"

python3 - "$TMP" "$ZONE_ID" "$ACCOUNT_ID" <<'PY'
import json, subprocess, sys
tmp, zone, account = sys.argv[1:]
tunnels = json.load(open(f"{tmp}/tunnels.json"))["result"]
if len(tunnels) != 1:
    print("Found", len(tunnels), "tunnels:", ", ".join(t["name"] for t in tunnels))
    name = input("Name of the tunnel that serves graysoncodes.org: ").strip()
    tunnels = [t for t in tunnels if t["name"] == name]
tunnel = tunnels[0]["id"]
cfg = json.loads(subprocess.run(["curl", "-fsS", "-H", f"@{tmp}/auth",
      f"https://api.cloudflare.com/client/v4/accounts/{account}/cfd_tunnel/{tunnel}/configurations"],
      capture_output=True, check=True, text=True).stdout)["result"]["config"]
records = {r["name"]: r["id"] for r in json.load(open(f"{tmp}/dns.json"))["result"]
           if r["type"] == "CNAME" and r["content"].endswith(".cfargotunnel.com")}
hosts = {}
for rule in cfg.get("ingress", []):
    h = rule.get("hostname")
    if not h:
        continue
    if rule.get("originRequest"):
        print(f"  note: {h} has extra origin settings {rule['originRequest']}; add them to main.tf by hand.")
    hosts[h] = {"service": rule["service"], **({"path": rule["path"]} if rule.get("path") else {}),
                **({"record_id": records[h]} if h in records else {})}
    print(f"  {h:28} -> {rule['service']}{'' if h in records else '   (no DNS record yet: will be created)'}")
json.dump({"account_id": account, "zone_id": zone, "tunnel_id": tunnel, "hosts": hosts},
          open("cloudflare.auto.tfvars.json", "w"), indent=2)
print("Wrote cloudflare.auto.tfvars.json")
PY

tofu init -input=false >/dev/null
tofu plan -input=false
echo
echo "Nothing was changed. If the plan looks right (imports, no surprises):  tofu apply"
