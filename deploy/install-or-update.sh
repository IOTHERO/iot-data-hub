#!/usr/bin/env bash
# Install TiTiSwitch on a Linux server the first time, or update it from GitHub.
#
# First time (Docker, clone, secrets, certificates, build):
#   chmod +x install-or-update.sh
#   ./install-or-update.sh 192.168.1.20
#   ./install-or-update.sh hub.example.com extra.example.com
#
# Already installed (fetch GitHub, replace tracked files, rebuild):
#   ~/titiswitch/deploy/install-or-update.sh
#
# Kept across updates: deploy/.env, deploy/ca/, deploy/certs/, Docker volumes.
# Tracked files on the server are replaced by the GitHub branch. This script
# never runs "docker compose down -v".
#
#   INSTALL_DIR   checkout path (default: $HOME/titiswitch, or this repo if run from it)
#   REPO_URL      default https://github.com/IOTHERO/iot-data-hub.git
#   BRANCH        default platform
#   SKIP_BACKUP=1 skip hub-admin backup before an update rebuild
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/IOTHERO/iot-data-hub.git}"
BRANCH="${BRANCH:-platform}"

log() { printf '\n== %s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

if [[ "$(uname -s)" != Linux ]]; then
  die "run this on the Linux server (or Ubuntu in WSL), not on Windows"
fi

# docker: the installing user often is not in the docker group yet
if docker info >/dev/null 2>&1; then
  DOCKER=(docker)
elif sudo docker info >/dev/null 2>&1; then
  DOCKER=(sudo docker)
else
  DOCKER=(docker)
fi
compose() { "${DOCKER[@]}" compose "$@"; }

ensure_packages() {
  command -v apt-get >/dev/null || die "apt-get is required (Ubuntu or Debian)"
  log "packages: git, curl, openssl"
  sudo apt-get update
  sudo apt-get install -y ca-certificates curl openssl git
}

ensure_docker() {
  if "${DOCKER[@]}" compose version >/dev/null 2>&1; then
    log "Docker Compose is already installed"
    return
  fi
  log "installing Docker Engine"
  sudo apt-get update
  sudo apt-get install -y ca-certificates curl
  sudo install -m 0755 -d /etc/apt/keyrings
  if sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc; then
    sudo chmod a+r /etc/apt/keyrings/docker.asc
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
      | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
    sudo apt-get update
    sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  else
    log "Docker's own repository did not answer; using the Ubuntu packages"
    sudo apt-get install -y docker.io docker-compose-v2 || sudo apt-get install -y docker.io docker-compose
  fi
  sudo systemctl enable --now docker || true
  if sudo docker info >/dev/null 2>&1; then
    DOCKER=(sudo docker)
  fi
  compose version >/dev/null
  if [[ "$(id -u)" -ne 0 ]]; then
    sudo usermod -aG docker "$USER" || true
    echo "note: $USER was added to the docker group. New shells can run docker without sudo."
  fi
}

resolve_root() {
  local here=""
  if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
    here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  fi
  if [[ -n "$here" && -f "$here/docker-compose.yml" && -d "$here/../.git" ]]; then
    cd "$here/.." && pwd
    return
  fi
  if [[ -n "${INSTALL_DIR:-}" ]]; then
    printf '%s\n' "$INSTALL_DIR"
    return
  fi
  printf '%s\n' "$HOME/titiswitch"
}

sync_git() {
  local root="$1"
  local mode="$2"
  if [[ "$mode" == clone ]]; then
    log "cloning $REPO_URL ($BRANCH) into $root"
    git clone --branch "$BRANCH" --single-branch "$REPO_URL" "$root"
    return
  fi
  log "replacing tracked files with origin/$BRANCH"
  git -C "$root" remote set-url origin "$REPO_URL"
  git -C "$root" fetch origin "$BRANCH"
  # tracked files match GitHub; ignored secrets (.env, ca/, certs/) stay
  git -C "$root" checkout -f -B "$BRANCH" "origin/$BRANCH"
}

backup_if_running() {
  local deploy="$1"
  if [[ "${SKIP_BACKUP:-}" == 1 ]]; then
    return
  fi
  if compose -f "$deploy/docker-compose.yml" --project-directory "$deploy" ps --status running --services 2>/dev/null | grep -qx hub; then
    log "backup before rebuild"
    compose -f "$deploy/docker-compose.yml" --project-directory "$deploy" exec -T hub hub-admin backup \
      || echo "warning: backup failed; continuing with the rebuild"
  fi
}

build_up() {
  local deploy="$1"
  log "build and start (docker compose up -d --build)"
  compose -f "$deploy/docker-compose.yml" --project-directory "$deploy" up -d --build
  compose -f "$deploy/docker-compose.yml" --project-directory "$deploy" ps
}

main() {
  ensure_packages
  ensure_docker

  local root
  root="$(resolve_root)"
  local deploy="$root/deploy"
  local mode=update

  if [[ ! -d "$root/.git" || ! -f "$deploy/.env" ]]; then
    mode=install
  fi

  if [[ "$mode" == install ]]; then
    [[ "$#" -ge 1 ]] || die "first install needs the public name or IP: $0 <host-or-ip> [more...]"
    if [[ ! -d "$root/.git" ]]; then
      sync_git "$root" clone
    fi
    log "first-time secrets and certificates"
    chmod +x "$deploy/setup.sh" "$deploy/install-or-update.sh"
    ( cd "$deploy" && ./setup.sh "$@" )
  else
    if [[ "$#" -ge 1 ]]; then
      log "renewing the device certificate for: $*"
      ( cd "$deploy" && ./setup.sh "$@" )
    fi
    backup_if_running "$deploy"
    sync_git "$root" update
  fi

  build_up "$deploy"
  log "command: opc"
  sudo install -m 0755 "$deploy/opc" /usr/local/bin/opc
  printf '%s\n' "$root" | sudo tee /etc/titiswitch-home >/dev/null
  local host
  host="$(grep -E '^PUBLIC_HOST=' "$deploy/.env" | head -1 | cut -d= -f2- | cut -d, -f1 | tr -d ' ')"
  log "ready"
  echo "engineering  https://${host}/"
  echo "customer app https://${host}/app/"
  echo "maker panel  https://${host}/maker/"
  if [[ "$mode" == install ]]; then
    echo "the first admin password was printed by setup.sh (also HUB_BOOTSTRAP_ADMIN_PASSWORD in deploy/.env)"
  fi
}

main "$@"
