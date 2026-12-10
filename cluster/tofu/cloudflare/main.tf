# graysoncodes.org's Cloudflare setup as code: the tunnel's public hostnames, their DNS records,
# and two zone security settings. Values come from cloudflare.auto.tfvars.json, written by
# setup.sh from what is live today, so the first plan only *adopts* things (imports), it doesn't
# change the site. See README.md.
terraform {
  required_version = ">= 1.8"
  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 5.0"
    }
  }
}

# Reads the token from the CLOUDFLARE_API_TOKEN environment variable (setup.sh sets it).
provider "cloudflare" {}

variable "account_id" { type = string }
variable "zone_id" { type = string }
variable "tunnel_id" { type = string }

# hostname => where the tunnel sends it, plus the id of its existing DNS record (for the import).
variable "hosts" {
  type = map(object({
    service   = string
    path      = optional(string)
    record_id = optional(string)
  }))
}

locals {
  tunnel_target = "${var.tunnel_id}.cfargotunnel.com"
  # Hostnames that already have a DNS record get adopted; new ones are created.
  existing = { for h, v in var.hosts : h => v.record_id if v.record_id != null }
}

# ---- DNS: every public hostname is a proxied CNAME to the tunnel (no home IP anywhere) ----
resource "cloudflare_dns_record" "tunnel" {
  for_each = var.hosts
  zone_id  = var.zone_id
  name     = each.key
  type     = "CNAME"
  content  = local.tunnel_target
  proxied  = true
  ttl      = 1 # "automatic", required for proxied records
  comment  = "Managed by OpenTofu (Portfolio/cluster/tofu/cloudflare)"
}

import {
  for_each = local.existing
  to       = cloudflare_dns_record.tunnel[each.key]
  id       = "${var.zone_id}/${each.value}"
}

# ---- The tunnel's routes: hostname -> Service inside the cluster ----
resource "cloudflare_zero_trust_tunnel_cloudflared_config" "main" {
  account_id = var.account_id
  tunnel_id  = var.tunnel_id
  config = {
    ingress = concat(
      [for h, v in var.hosts : { hostname = h, path = v.path, service = v.service }],
      [{ service = "http_status:404" }], # anything else: not found
    )
  }
}

import {
  to = cloudflare_zero_trust_tunnel_cloudflared_config.main
  id = "${var.account_id}/${var.tunnel_id}"
}

# ---- Zone security settings ----
resource "cloudflare_zone_setting" "always_https" {
  zone_id    = var.zone_id
  setting_id = "always_use_https"
  value      = "on"
}

resource "cloudflare_zone_setting" "min_tls" {
  zone_id    = var.zone_id
  setting_id = "min_tls_version"
  value      = "1.2"
}

import {
  to = cloudflare_zone_setting.always_https
  id = "${var.zone_id}/always_use_https"
}

import {
  to = cloudflare_zone_setting.min_tls
  id = "${var.zone_id}/min_tls_version"
}

output "hostnames" {
  value = sort(keys(var.hosts))
}
