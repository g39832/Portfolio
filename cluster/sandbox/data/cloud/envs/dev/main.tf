# The dev environment: the same module as prod, with smaller settings.
terraform {
  required_providers {
    local = { source = "hashicorp/local", version = "~> 2.5" }
  }
}

module "app" {
  source    = "../modules/app"
  env       = "dev"
  instances = 1
  size      = "small"
}

output "summary" {
  value = module.app.summary
}
