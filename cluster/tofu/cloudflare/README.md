# Cloudflare as code (OpenTofu)

The public side of graysoncodes.org, in Git instead of only in a dashboard:

| What | Resource |
|---|---|
| Each public hostname → proxied CNAME to the tunnel (no home IP anywhere) | `cloudflare_dns_record.tunnel` |
| The tunnel's routes: hostname → Service inside the cluster | `cloudflare_zero_trust_tunnel_cloudflared_config.main` |
| HTTPS only, TLS 1.2 minimum | `cloudflare_zone_setting.*` |

## First time (adopt what's live, change nothing)

1. Cloudflare dashboard → My Profile → API Tokens → Create Token → *Custom*. Permissions:
   Zone · Zone · Read, Zone · DNS · Edit, Zone · Zone Settings · Edit, Account · Cloudflare Tunnel · Edit.
   Zone resources: *Specific zone · graysoncodes.org*. Give it an expiry date.
2. On the Pi 5: `bash ~/Portfolio/cluster/tofu/cloudflare/setup.sh` and paste the token.
   It writes `cloudflare.auto.tfvars.json` from what is live and shows a plan. Expected:
   `N to import, 0 to add, 0 to change, 0 to destroy` (the TLS settings may show one change).
3. `cd ~/Portfolio/cluster/tofu/cloudflare && tofu apply`, then commit `cloudflare.auto.tfvars.json`.

## Day to day

Add a hostname: add it to `hosts` in `cloudflare.auto.tfvars.json`
(e.g. `"status.graysoncodes.org": {"service": "http://web.graysoncodes.svc.cluster.local:80"}`),
`export CLOUDFLARE_API_TOKEN=...`, `tofu plan`, `tofu apply`, commit.

State (`terraform.tfstate`) stays on the Pi 5 and is git-ignored. It holds no secrets for these
resources, and if it's ever lost, `setup.sh` rebuilds it by importing again.
