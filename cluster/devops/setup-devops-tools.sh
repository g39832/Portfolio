#!/usr/bin/env bash
# Installs and checks every tool for the 10-topic DevOps path, so all the examples and hands-on
# work can be done on a real machine. Safe to run again any time (it only tops things up).
#   Pi 5:  ssh grayson@192.168.1.35  then  bash ~/Portfolio/cluster/devops/setup-devops-tools.sh
#   Pi 4:  ssh grayson@192.168.1.36  then
#          curl -fsSLo setup-devops-tools.sh https://raw.githubusercontent.com/g39832/Portfolio/main/cluster/devops/setup-devops-tools.sh
#          bash setup-devops-tools.sh --light
#   Only check, change nothing:   bash setup-devops-tools.sh --check   (add --light on the Pi 4)
#
# --light = small-SD-card mode (the Pi 4): network, bash, git and Ansible-target tools only. The
# big things (Terraform, AWS CLI, act, kind, the local AWS) go on the Pi 5, which drives the rest.
#
# Works on arm64 (Pis) and amd64 (a mini PC), Debian or Ubuntu, so the same command sets up the
# next machine too.
#
#  1 Networking   ip ss dig nmap traceroute mtr iperf3 tcpdump ethtool arp-scan whois nc socat + Containerlab labs
#  2 Bash         bash shellcheck shfmt jq yq tmux vim cron
#  3 Git          git gh
#  4 Docker       docker compose buildx (cluster/docker/setup-docker.sh does the full Docker setup)
#  5 CI/CD        gh, act (runs GitHub Actions workflows locally in Docker)
#  6 AWS          aws CLI v2 + a free local AWS (moto) on port 4566, profile "local"
#  7 Terraform    terraform + tofu (OpenTofu, the open-source fork)
#  8 Ansible      ansible + ansible-lint, inventory of both Pis in ~/devops-lab/ansible
#  9 Kubernetes   kubectl (k3s) helm k9s kubectx kubens kind
# 10 Monitoring   the cluster's Prometheus (:30090) and Grafana (:30030)
set -euo pipefail
{

CHECK_ONLY=0; LIGHT=0
for a in "$@"; do
  case "$a" in --check) CHECK_ONLY=1 ;; --light) LIGHT=1 ;; *) echo "unknown option $a"; exit 2 ;; esac
done
# Admin tools (ethtool, arp-scan, tcpdump) live in sbin, which normal users' PATH leaves out.
export PATH="$PATH:/usr/local/sbin:/usr/sbin:/sbin"
me="${SUDO_USER:-$USER}"; home="$(getent passwd "$me" | cut -d: -f6)"
ok()   { printf '  \033[32mOK\033[0m    %s\n' "$*"; }
warn() { printf '  \033[33mTODO\033[0m  %s\n' "$*"; TODO=$((TODO+1)); }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$*"; FAILED=$((FAILED+1)); }
note() { printf '  [36mNOTE[0m  %s
' "$*"; }
step() { printf '\n\033[1m%s\033[0m\n' "$*"; }
FAILED=0; TODO=0
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
apt_() {
  $SUDO env DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a apt-get -q -y \
    -o DPkg::Lock::Timeout=1200 -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold "$@" </dev/null
}
arch="$(dpkg --print-architecture)"
case "$arch" in
  arm64) ga=arm64; ua=aarch64; xa=arm64 ;;
  amd64) ga=amd64; ua=x86_64;  xa=x86_64 ;;
  *) echo "Unsupported CPU type $arch"; exit 1 ;;
esac
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
# The download link of the newest GitHub release file whose name matches a pattern.
gh_asset() {
  curl -fsSL "https://api.github.com/repos/$1/releases/latest" \
    | grep -o '"browser_download_url": *"[^"]*"' | sed 's/.*"\(http[^"]*\)"/\1/' | grep -E "/$2\$" | head -1
}
have() { command -v "$1" >/dev/null 2>&1; }
# install_bin NAME URL [file-inside-archive]: put one program into /usr/local/bin.
install_bin() {
  local name="$1" url="$2" inner="${3:-$1}" f
  [ -n "$url" ] || { bad "$name: couldn't find a download for $arch"; return 0; }
  f="$TMP/$(basename "$url")"
  curl -fsSL -o "$f" "$url"
  case "$f" in
    *.tar.gz|*.tgz) mkdir -p "$TMP/x-$name"; tar -xzf "$f" -C "$TMP/x-$name"; f="$(find "$TMP/x-$name" -type f -name "$inner" | head -1)" ;;
    *.zip) mkdir -p "$TMP/x-$name"; unzip -qo "$f" -d "$TMP/x-$name"; f="$(find "$TMP/x-$name" -type f -name "$inner" | head -1)" ;;
  esac
  $SUDO install -m 0755 "$f" "/usr/local/bin/$name"
  echo "  installed $name"
}

if [ -n "$SUDO" ] && ! sudo -n true 2>/dev/null; then
  echo "Type your password for sudo (nothing shows while you type):"
  sudo -v </dev/tty
fi

if [ "$CHECK_ONLY" = 0 ]; then
  step "Installing ($arch$([ $LIGHT = 1 ] && echo ', light mode'))"
  free_gb=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
  echo "  Free space on / : ${free_gb} GB"
  pkgs="iproute2 iputils-ping iputils-tracepath bind9-dnsutils nmap traceroute mtr-tiny iperf3 tcpdump ethtool arp-scan
        whois netcat-openbsd socat net-tools conntrack curl wget ca-certificates
        bash-completion shellcheck shfmt jq tmux vim cron tree unzip make git
        python3 python3-venv pipx openssh-client sshpass"
  [ $LIGHT = 0 ] && pkgs="$pkgs ansible ansible-lint yamllint"
  # gh comes from Debian/Ubuntu too; keep a copy installed any other way.
  have gh || pkgs="$pkgs gh"
  apt_ update
  # iperf3 asks whether to run as a server at boot: answer no without stopping.
  echo "iperf3 iperf3/start_daemon boolean false" | $SUDO debconf-set-selections
  # shellcheck disable=SC2086
  apt_ install --no-install-recommends $pkgs

  have yq || install_bin yq "https://github.com/mikefarah/yq/releases/latest/download/yq_linux_$ga"

  if [ $LIGHT = 0 ]; then
    have helm || {
      v="$(curl -fsSL https://api.github.com/repos/helm/helm/releases/latest | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -1)"
      install_bin helm "https://get.helm.sh/helm-$v-linux-$ga.tar.gz" helm; }
    have k9s     || install_bin k9s "$(gh_asset derailed/k9s "k9s_Linux_$ga.tar.gz")"
    have kubectx || install_bin kubectx "$(gh_asset ahmetb/kubectx "kubectx_v[^/]*_linux_$xa.tar.gz")"
    have kubens  || install_bin kubens  "$(gh_asset ahmetb/kubectx "kubens_v[^/]*_linux_$xa.tar.gz")"
    have kind    || install_bin kind "$(gh_asset kubernetes-sigs/kind "kind-linux-$ga")"
    have act     || install_bin act "$(gh_asset nektos/act "act_Linux_$xa.tar.gz")"
    have terraform || {
      v="$(curl -fsSL https://checkpoint-api.hashicorp.com/v1/check/terraform | sed -n 's/.*"current_version":"\([^"]*\)".*/\1/p')"
      install_bin terraform "https://releases.hashicorp.com/terraform/$v/terraform_${v}_linux_$ga.zip"; }
    have tofu || install_bin tofu "$(gh_asset opentofu/opentofu "tofu_[^/]*_linux_$ga.zip")"
    have aws || {
      curl -fsSL -o "$TMP/awscli.zip" "https://awscli.amazonaws.com/awscli-exe-linux-$ua.zip"
      unzip -qo "$TMP/awscli.zip" -d "$TMP"
      $SUDO "$TMP/aws/install" --update >/dev/null
      echo "  installed aws"; }

    # A free, local stand-in for AWS (moto). Nothing here ever talks to the real AWS or costs money.
    if have docker; then
      if ! docker inspect aws-local >/dev/null 2>&1; then
        docker run -d --name aws-local --restart unless-stopped -p 4566:5000 \
          --memory 512m -e MOTO_PORT=5000 motoserver/moto:latest >/dev/null
        echo "  started local AWS (moto) on port 4566"
      fi
    fi
    mkdir -p "$home/.aws"
    if ! grep -q '^\[profile local\]' "$home/.aws/config" 2>/dev/null; then
      printf '\n[profile local]\nregion = us-east-1\noutput = json\nendpoint_url = http://localhost:4566\n' >> "$home/.aws/config"
    fi
    if ! grep -q '^\[local\]' "$home/.aws/credentials" 2>/dev/null; then
      printf '\n[local]\naws_access_key_id = test\naws_secret_access_key = test\n' >> "$home/.aws/credentials"
      chmod 600 "$home/.aws/credentials"
    fi

    # Ansible: an inventory of the machines, ready for `ansible all -m ping`.
    ad="$home/devops-lab/ansible"; mkdir -p "$ad"
    [ -f "$ad/inventory.ini" ] || cat > "$ad/inventory.ini" <<'EOF'
# Add the mini PC here when it arrives.
[server]
pi5 ansible_host=192.168.1.35

[agents]
pi2 ansible_host=192.168.1.36

[pis:children]
server
agents

[all:vars]
ansible_user=grayson
ansible_python_interpreter=/usr/bin/python3
EOF
    [ -f "$ad/ansible.cfg" ] || printf '[defaults]\ninventory = inventory.ini\nhost_key_checking = False\ninterpreter_python = auto_silent\n' > "$ad/ansible.cfg"
    [ -f "$ad/ping.yml" ] || cat > "$ad/ping.yml" <<'EOF'
# First playbook: cd ~/devops-lab/ansible && ansible-playbook ping.yml
- name: Say hello to every Pi
  hosts: pis
  gather_facts: true
  tasks:
    - name: Show what each machine is
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} runs {{ ansible_distribution }} {{ ansible_distribution_version }} on {{ ansible_architecture }}, {{ ansible_memtotal_mb }} MB RAM"
EOF
  fi

  # Let this machine ssh to itself with its own key (Ansible manages it like any other host).
  if [ -f "$home/.ssh/id_ed25519.pub" ] && ! grep -qF "$(cut -d' ' -f2 "$home/.ssh/id_ed25519.pub")" "$home/.ssh/authorized_keys" 2>/dev/null; then
    cat "$home/.ssh/id_ed25519.pub" >> "$home/.ssh/authorized_keys"; chmod 600 "$home/.ssh/authorized_keys"
  fi

  # Tab completion + short names, in one block that's replaced (not duplicated) on every run.
  rc="$home/.bashrc"
  sed -i '/^# >>> devops-tools >>>/,/^# <<< devops-tools <<</d' "$rc"
  cat >> "$rc" <<'EOF'
# >>> devops-tools >>> (written by cluster/devops/setup-devops-tools.sh)
command -v kubectl >/dev/null && { source <(kubectl completion bash); alias k=kubectl; complete -o default -F __start_kubectl k; }
command -v helm >/dev/null && source <(helm completion bash)
command -v gh >/dev/null && source <(gh completion -s bash)
command -v terraform >/dev/null && complete -C "$(command -v terraform)" terraform
command -v aws_completer >/dev/null && complete -C aws_completer aws
alias awslocal='aws --profile local'
# <<< devops-tools <<<
EOF
  $SUDO chown -R "$me": "$home/.aws" "$home/devops-lab" 2>/dev/null || true
fi

# ---------------------------------------------------------------- checks
v() { "$@" 2>&1 | head -1 | cut -c1-70; }
need() { local name="$1"; shift; if have "$name"; then ok "$name  $(v "$@")"; else bad "$name is missing"; fi; }

step "1. Networking"
for t in ip ss dig nmap traceroute mtr iperf3 tcpdump ethtool arp-scan whois nc socat; do
  have "$t" && ok "$t" || bad "$t is missing"; done
gw="$(ip route | awk '/^default/{print $3; exit}')"
ping -c1 -W2 "$gw" >/dev/null 2>&1 && ok "router $gw answers ping" || bad "can't ping the router ($gw)"
dig +short +time=3 github.com | grep -q . && ok "DNS works (github.com)" || bad "DNS lookup failed"
if [ $LIGHT = 0 ]; then
  have containerlab && ok "containerlab $(containerlab version 2>/dev/null | awk '/version/{print $2; exit}') (router labs: type lab)" \
    || warn "containerlab not installed (router labs live on the Pi 5)"
fi

step "2. Bash scripting"
need bash bash --version
have shellcheck && ok "shellcheck $(shellcheck --version | awk '/^version/{print $2}')"
need shfmt shfmt --version
need jq jq --version
need yq yq --version
need tmux tmux -V
need vim vim --version
have crontab && ok "cron (crontab -e)" || bad "cron is missing"

step "3. Git and GitHub"
need git git --version
need gh gh --version
[ -n "$(git config --global user.name 2>/dev/null)" ] && ok "git name set: $(git config --global user.name)" \
  || warn "set your git name/email: git config --global user.name \"Your Name\"; git config --global user.email you@example.com"
if gh auth status >/dev/null 2>&1; then ok "gh is logged in"
elif [ $LIGHT = 1 ]; then note "gh not logged in (optional here; do GitHub work from the Pi 5)"
else warn "log gh in once: gh auth login  (GitHub.com, HTTPS, login with a web browser)"; fi
if ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new -T git@github.com 2>&1 | grep -q 'successfully authenticated'; then
  ok "ssh to GitHub works"
elif [ $LIGHT = 1 ]; then note "no GitHub SSH key here (optional; do GitHub work from the Pi 5)"
else warn "add this machine's SSH key to GitHub: gh ssh-key add ~/.ssh/id_ed25519.pub --title $(hostname)  (make a key first with ssh-keygen -t ed25519 if there is none)"; fi

step "4. Docker and Docker Compose"
if have docker; then
  ok "docker $(docker version --format '{{.Server.Version}}' 2>/dev/null)"
  docker compose version >/dev/null 2>&1 && ok "$(docker compose version)" || bad "docker compose missing (run cluster/docker/setup-docker.sh)"
  docker buildx version >/dev/null 2>&1 && ok "docker buildx" || bad "docker buildx missing (run cluster/docker/setup-docker.sh)"
  id -nG "$me" | grep -qw docker && ok "$me can use docker without sudo" || warn "log out and back in so the docker group applies"
  docker run --rm hello-world >/dev/null 2>&1 && ok "docker run hello-world works" || bad "docker run hello-world failed"
else bad "docker is missing: bash cluster/docker/setup-docker.sh"; fi

if [ $LIGHT = 0 ]; then
step "5. CI/CD and GitHub Actions"
need act act --version
ok "workflows run locally with: act -P ubuntu-latest=catthehacker/ubuntu:act-latest  (inside a repo)"

step "6. AWS (free, local)"
need aws aws --version
if curl -fsS -m 5 http://localhost:4566/moto-api/ >/dev/null 2>&1 || curl -fsS -m 5 -o /dev/null http://localhost:4566/; then
  if aws --profile local s3 ls >/dev/null 2>&1; then ok "local AWS answers: aws --profile local s3 ls  (or awslocal s3 ls)"
  else bad "local AWS is up but the aws CLI can't talk to it (check ~/.aws/config [profile local])"; fi
else bad "local AWS (moto) isn't answering on :4566 (docker ps -a | grep aws-local)"; fi
ok "a real AWS account is optional: the Free plan never bills unless you upgrade it; set a \$0 budget alert first"

step "7. Terraform"
need terraform terraform version
need tofu tofu version

step "8. Ansible"
need ansible ansible --version
have ansible-lint && ok "ansible-lint $(cd /tmp && ansible-lint --nocolor --version 2>/dev/null | awk '{print $2; exit}')" || bad "ansible-lint is missing"
if have ansible && [ -d "$home/devops-lab/ansible" ]; then
  out="$(cd "$home/devops-lab/ansible" && ANSIBLE_STDOUT_CALLBACK=oneline ansible all -m ping -o 2>&1 || true)"
  for h in pi5 pi2; do
    if echo "$out" | grep -q "^$h .*SUCCESS"; then ok "ansible reaches $h"
    else warn "ansible can't reach $h yet: ssh-copy-id grayson@$( [ $h = pi5 ] && echo 192.168.1.35 || echo 192.168.1.36 )  (type the password once)"; fi
  done
fi

step "9. Kubernetes"
if kubectl get nodes >/dev/null 2>&1; then ok "kubectl sees $(kubectl get nodes --no-headers | grep -c ' Ready') ready node(s)"
else bad "kubectl can't reach the cluster"; fi
need helm helm version --short
need k9s k9s version --short
need kubectx true
need kubens true
need kind kind version

step "10. Prometheus and Grafana"
curl -fsS -m 5 http://127.0.0.1:30090/-/ready >/dev/null 2>&1 && ok "Prometheus ready  http://192.168.1.35:30090" || bad "Prometheus not answering on :30090"
curl -fsS -m 5 http://127.0.0.1:30030/api/health >/dev/null 2>&1 && ok "Grafana healthy  http://192.168.1.35:30030" || bad "Grafana not answering on :30030"
else
  step "5-10 run from the Pi 5 (light mode skips them here)"
  have python3 && ok "python3 present, so Ansible can manage this machine" || bad "python3 missing (Ansible needs it)"
fi

printf '\n'
df -h / | awk 'NR==2{print "Disk: "$4" free of "$2}'
if [ "$FAILED" = 0 ] && [ "$TODO" = 0 ]; then printf '\033[32mAll ready.\033[0m\n'
elif [ "$FAILED" = 0 ]; then printf '\033[33mTools all installed; %s one-time step(s) for you above (TODO).\033[0m\n' "$TODO"
else printf '\033[31m%s problem(s) above.\033[0m\n' "$FAILED"; exit 1; fi
}
