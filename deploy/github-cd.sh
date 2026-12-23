#!/usr/bin/env bash
# GitHub Actions entry: SSH to Contabo and run the existing stack deploy script.
# Does not invent a second deploy path. Secrets stay in the environment.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/fbx-deploy.sh
source "$ROOT/deploy/lib/fbx-deploy.sh"

usage() {
  cat <<EOF
Usage: $0 [--dry-run] staging|prod

SSH to the Contabo clone and run ./deploy/deploy-staging.sh or ./deploy/deploy-prod.sh.

Required environment (never print values):
  staging: STAGING_SSH_PRIVATE_KEY, STAGING_SERVER_HOST, STAGING_SERVER_USER, STAGING_DEPLOY_PATH
           optional STAGING_SERVER_PORT (default 22)
  prod:    PRODUCTION_SSH_PRIVATE_KEY, PRODUCTION_SERVER_HOST, PRODUCTION_SERVER_USER, PRODUCTION_DEPLOY_PATH
           optional PRODUCTION_SERVER_PORT (default 22)
EOF
}

DRY_RUN=0
ENV_NAME=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --dry-run) DRY_RUN=1 ;;
    staging|prod) ENV_NAME="$1" ;;
    *) fbx_die "unknown arg: $1 (try --help)" ;;
  esac
  shift
done

[[ -n "$ENV_NAME" ]] || { usage; fbx_die "need staging or prod"; }

if [[ "$ENV_NAME" == "staging" ]]; then
  prefix="STAGING"
  remote_script="deploy-staging.sh"
else
  prefix="PRODUCTION"
  remote_script="deploy-prod.sh"
fi

key_var="${prefix}_SSH_PRIVATE_KEY"
host_var="${prefix}_SERVER_HOST"
user_var="${prefix}_SERVER_USER"
port_var="${prefix}_SERVER_PORT"
path_var="${prefix}_DEPLOY_PATH"

host="${!host_var:-}"
user="${!user_var:-}"
port="${!port_var:-}"
[[ -n "$port" ]] || port=22
path="${!path_var:-}"
key="${!key_var:-}"

if [[ "$DRY_RUN" -eq 1 ]]; then
  fbx_log "DRY-RUN: ssh ${user:-<${user_var}>}@${host:-<${host_var}>}:${port} → ${path:-<${path_var}>} && ./deploy/${remote_script}"
  exit 0
fi

missing=0
for var in "$key_var" "$host_var" "$user_var" "$path_var"; do
  if [[ -z "${!var:-}" ]]; then
    fbx_log "MISSING GitHub Actions secret: $var"
    missing=1
  fi
done
[[ "$missing" -eq 0 ]] || fbx_die "set the ${prefix}_* Actions secrets before the first automatic deploy (see deploy/README.md)"

fbx_require_cmd ssh
fbx_require_cmd ssh-keyscan

key_file="$(mktemp)"
cleanup() { rm -f "$key_file"; }
trap cleanup EXIT

printf '%s\n' "$key" > "$key_file"
chmod 600 "$key_file"

mkdir -p "${HOME}/.ssh"
chmod 700 "${HOME}/.ssh"
# Record the host key. Contabo already trusts this host for the documented deploy.
ssh-keyscan -p "$port" -H "$host" >> "${HOME}/.ssh/known_hosts"

fbx_log "Remote ${ENV_NAME} deploy via ${user}@${host}:${port} → ${path}"
ssh -i "$key_file" -p "$port" -o IdentitiesOnly=yes \
  "${user}@${host}" \
  "cd $(printf '%q' "$path") && ./deploy/$(printf '%q' "$remote_script")"

fbx_log "GitHub CD complete (${ENV_NAME} via ${remote_script})."
