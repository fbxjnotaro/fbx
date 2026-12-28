#!/usr/bin/env bash
# Shared Contabo deploy helpers for fbx (Functional Box monorepo).
set -euo pipefail

fbx_repo_root() {
  local here
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
  echo "$here"
}

fbx_usage() {
  local name="$1"
  cat <<EOF
Usage: $name [--help] [--remote] [--dry-run] [--skip-pull] [--skip-build]

Deploys the fbx monorepo full stack (postgres + core + payments + web)
via root docker compose + docker-compose.deploy.yml.

Modes:
  (default)   Run on the Contabo host inside the git clone (FBX_DEPLOY_PATH or cwd).
  --remote    SSH from your laptop and run the same script on the server.
  --dry-run   Print steps without executing mutate commands.
  --skip-pull Skip git fetch/checkout/pull.
  --skip-build Skip docker compose build (only up -d).

Required on the server (secrets stay off git):
  apps/core/.env with non-empty RESEND_API_KEY and EMAIL_FROM,
  and STRIPE_WEBHOOK_SECRET when STRIPE_SECRET_KEY is set

Remote mode also needs:
  FBX_SSH_HOST, FBX_SSH_USER
  Optional: FBX_SSH_PORT (22), FBX_SSH_KEY, FBX_DEPLOY_PATH

See deploy/README.md and deploy/env.*.example.
EOF
}

fbx_log() { printf '%s\n' "$*"; }
fbx_die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

fbx_require_cmd() {
  command -v "$1" >/dev/null 2>&1 || fbx_die "missing command: $1"
}

fbx_parse_args() {
  FBX_REMOTE=0
  FBX_DRY_RUN=0
  FBX_SKIP_PULL=0
  FBX_SKIP_BUILD=0
  while [[ $# -gt 0 ]]; do
    case "$1" in
      -h|--help) fbx_usage "$(basename "$0")"; exit 0 ;;
      --remote) FBX_REMOTE=1 ;;
      --dry-run) FBX_DRY_RUN=1 ;;
      --skip-pull) FBX_SKIP_PULL=1 ;;
      --skip-build) FBX_SKIP_BUILD=1 ;;
      *) fbx_die "unknown arg: $1 (try --help)" ;;
    esac
    shift
  done
}

fbx_run() {
  if [[ "$FBX_DRY_RUN" -eq 1 ]]; then
    fbx_log "DRY-RUN: $*"
    return 0
  fi
  "$@"
}

fbx_load_env_file() {
  local file="$1"
  if [[ -f "$file" ]]; then
    fbx_log "Loading env file: $file"
    set -a
    # shellcheck disable=SC1090
    source "$file"
    set +a
  fi
}

# Last value of a key in an env file, without spaces and quotes. Never print it.
fbx_env_value() {
  { grep -E "^[[:space:]]*$2=" "$1" || true; } | tail -n1 | cut -d= -f2- | tr -d "[:space:]\"'"
}

fbx_check_secrets() {
  local root="$1"
  local env_file="$root/apps/core/.env"
  local missing=0
  [[ -f "$env_file" ]] || fbx_die "MISSING (required on Contabo): $env_file (see deploy/README.md)"
  for key in RESEND_API_KEY EMAIL_FROM; do
    if [[ -z "$(fbx_env_value "$env_file" "$key")" ]]; then
      fbx_log "MISSING (required on Contabo): $key in $env_file"
      missing=1
    fi
  done

  # Without it every Stripe webhook is refused, so a paid fbx Plus never becomes active.
  local webhook_secret
  webhook_secret="$(fbx_env_value "$env_file" STRIPE_WEBHOOK_SECRET)"
  if [[ -z "$webhook_secret" ]]; then
    if [[ -n "$(fbx_env_value "$env_file" STRIPE_SECRET_KEY)" ]]; then
      fbx_log "MISSING (required with STRIPE_SECRET_KEY): STRIPE_WEBHOOK_SECRET in $env_file"
      missing=1
    fi
  elif [[ "$webhook_secret" != whsec_* || "$webhook_secret" == "whsec_your_webhook_secret" ]]; then
    # The example value is public: anyone could sign events with it.
    fbx_log "INVALID: STRIPE_WEBHOOK_SECRET in $env_file is not a signing secret from Stripe (whsec_...)"
    missing=1
  fi

  if [[ "$missing" -eq 1 ]]; then
    fbx_die "place secrets on the server before deploy (see deploy/README.md)"
  fi
}

fbx_git_sync() {
  local root="$1"
  local branch="$2"
  fbx_require_cmd git
  cd "$root"
  local current
  current="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
  fbx_log "Repo: $root"
  fbx_log "Target branch: $branch (current: ${current:-unknown})"
  if [[ "$FBX_SKIP_PULL" -eq 1 ]]; then
    fbx_log "Skipping git pull (--skip-pull)"
    return 0
  fi
  fbx_run git fetch origin "$branch"
  fbx_run git checkout "$branch"
  fbx_run git pull --ff-only origin "$branch"
  fbx_log "HEAD: $(git rev-parse --short HEAD)"
}

fbx_compose() {
  local root="$1"
  shift
  (
    cd "$root"
    docker compose \
      -f docker-compose.yml \
      -f docker-compose.deploy.yml \
      "$@"
  )
}

fbx_stack_up() {
  local root="$1"
  fbx_require_cmd docker
  docker compose version >/dev/null 2>&1 || fbx_die "docker compose plugin required"

  export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-fbx}"

  if [[ "$FBX_SKIP_BUILD" -eq 1 ]]; then
    fbx_log "Skipping build (--skip-build)"
  else
    fbx_log "Building images (uv frozen core + Next web)…"
    fbx_run fbx_compose "$root" build --pull
  fi

  fbx_log "Starting stack…"
  fbx_run fbx_compose "$root" up -d --remove-orphans
  fbx_run fbx_compose "$root" ps
}

fbx_healthcheck() {
  local url="${FBX_HEALTH_URL:-}"
  local core_health="http://127.0.0.1:${FBX_CORE_PORT:-8000}/health"
  if [[ -z "$url" ]]; then
    fbx_log "No FBX_HEALTH_URL set — skipping remote HTTPS check (core /health on localhost follows)."
    if [[ "$FBX_DRY_RUN" -eq 1 ]]; then
      fbx_log "DRY-RUN: curl -sf $core_health"
      return 0
    fi
    local _
    for _ in $(seq 1 30); do
      if curl -sf "$core_health" >/dev/null; then
        fbx_log "Local core health: ok"
        return 0
      fi
      sleep 2
    done
    fbx_die "core /health did not become ready on $core_health"
  fi

  fbx_log "Checking $url …"
  if [[ "$FBX_DRY_RUN" -eq 1 ]]; then
    fbx_log "DRY-RUN: curl -sfI $url"
    return 0
  fi
  local _
  for _ in $(seq 1 30); do
    if curl -sfI "$url" >/dev/null; then
      fbx_log "Health URL ok: $url"
      return 0
    fi
    sleep 2
  done
  fbx_die "health check failed: $url"
}

fbx_deploy_local() {
  local branch="$1"
  local env_name="$2"
  local root
  root="${FBX_DEPLOY_PATH:-$(fbx_repo_root)}"
  [[ -d "$root/.git" ]] || fbx_die "not a git clone: $root (set FBX_DEPLOY_PATH)"

  fbx_load_env_file "$root/deploy/env.${env_name}.local"
  fbx_check_secrets "$root"
  fbx_git_sync "$root" "$branch"
  fbx_stack_up "$root"
  fbx_healthcheck
  fbx_log "Deploy complete ($env_name ← $branch)."
}

fbx_deploy_remote() {
  local branch="$1"
  local env_name="$2"
  local entry="$3"

  [[ -n "${FBX_SSH_HOST:-}" ]] || fbx_die "FBX_SSH_HOST required for --remote"
  [[ -n "${FBX_SSH_USER:-}" ]] || fbx_die "FBX_SSH_USER required for --remote"
  local port="${FBX_SSH_PORT:-22}"
  local path="${FBX_DEPLOY_PATH:-}"
  [[ -n "$path" ]] || fbx_die "FBX_DEPLOY_PATH required for --remote (absolute path to clone on Contabo)"

  local ssh=(ssh -p "$port")
  if [[ -n "${FBX_SSH_KEY:-}" ]]; then
    ssh+=(-i "$FBX_SSH_KEY")
  fi
  if [[ -n "${FBX_SSH_KNOWN_HOSTS:-}" ]]; then
    ssh+=(-o "UserKnownHostsFile=$FBX_SSH_KNOWN_HOSTS" -o StrictHostKeyChecking=yes)
  fi
  ssh+=("${FBX_SSH_USER}@${FBX_SSH_HOST}")

  local remote_args=()
  [[ "$FBX_DRY_RUN" -eq 1 ]] && remote_args+=(--dry-run)
  [[ "$FBX_SKIP_PULL" -eq 1 ]] && remote_args+=(--skip-pull)
  [[ "$FBX_SKIP_BUILD" -eq 1 ]] && remote_args+=(--skip-build)

  fbx_log "Remote deploy via ${FBX_SSH_USER}@${FBX_SSH_HOST}:$port → $path"
  fbx_run "${ssh[@]}" \
    "cd $(printf %q "$path") && FBX_DEPLOY_PATH=$(printf %q "$path") ./deploy/$(printf %q "$entry") ${remote_args[*]}"
}

fbx_main() {
  local branch="$1"
  local env_name="$2"
  local entry="$3"
  shift 3
  fbx_parse_args "$@"
  if [[ "$FBX_REMOTE" -eq 1 ]]; then
    fbx_load_env_file "$(fbx_repo_root)/deploy/env.${env_name}.local"
    fbx_deploy_remote "$branch" "$env_name" "$entry"
  else
    fbx_deploy_local "$branch" "$env_name"
  fi
}
