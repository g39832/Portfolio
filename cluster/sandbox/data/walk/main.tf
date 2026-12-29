terraform {
  required_providers {
    local = { source = "hashicorp/local", version = "~> 2.5" }
  }
}

variable "apps" {
  type    = set(string)
  default = ["web", "blog"]
}

resource "local_file" "app" {
  for_each = var.apps
  filename = "${path.module}/out/${each.key}.txt"
  content  = "app ${each.key}\n"
}

output "files" {
  value = sort([for f in local_file.app : f.filename])
}
