#!/usr/bin/env bash
# Contabo production deploy for fbx — always from branch `main`.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/fbx-deploy.sh
source "$ROOT/deploy/lib/fbx-deploy.sh"

export FBX_HEALTH_URL="${FBX_HEALTH_URL:-https://functionalbox.com}"
export FBX_PUBLIC_WEB_URL="${FBX_PUBLIC_WEB_URL:-https://functionalbox.com}"
export FBX_CORS_ORIGINS="${FBX_CORS_ORIGINS:-https://functionalbox.com,https://www.functionalbox.com,https://app.functionalbox.com}"
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-fbx-prod}"
# Loopback ports nginx proxies to; staging holds 3000/8000/8001 on the same host.
export FBX_WEB_PORT="${FBX_WEB_PORT:-3100}"
export FBX_CORE_PORT="${FBX_CORE_PORT:-8100}"
export FBX_PAYMENTS_PORT="${FBX_PAYMENTS_PORT:-8101}"

fbx_main "main" "prod" "deploy-prod.sh" "$@"
