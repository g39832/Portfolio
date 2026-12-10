# A tiny stand-in for a real app module (in a cloud, this would make servers, a load balancer...).
# Here it writes the app's config file, so you can see each environment get its own settings.
variable "env" {
  type = string
}

variable "instances" {
  type    = number
  default = 1
}

variable "size" {
  type    = string
  default = "small"
}

resource "local_file" "config" {
  filename = "${path.root}/out/app.conf"
  content  = "env=${var.env}\ninstances=${var.instances}\nsize=${var.size}\n"
}

output "summary" {
  value = "${var.env}: ${var.instances} x ${var.size}"
}
