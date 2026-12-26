#!/usr/bin/env bash
# Contabo staging deploy for fbx — always from branch `test`.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/fbx-deploy.sh
source "$ROOT/deploy/lib/fbx-deploy.sh"

# Documented staging URLs (hostnames only — no secrets).
export FBX_HEALTH_URL="${FBX_HEALTH_URL:-https://staging.functionalbox.com}"
export FBX_PUBLIC_WEB_URL="${FBX_PUBLIC_WEB_URL:-https://staging.functionalbox.com}"
export FBX_CORS_ORIGINS="${FBX_CORS_ORIGINS:-https://staging.functionalbox.com,https://app-staging.functionalbox.com}"
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-fbx-staging}"
# Loopback ports nginx proxies to; prod holds 3100/8100/8101 on the same host.
export FBX_WEB_PORT="${FBX_WEB_PORT:-3000}"
export FBX_CORE_PORT="${FBX_CORE_PORT:-8000}"
export FBX_PAYMENTS_PORT="${FBX_PAYMENTS_PORT:-8001}"

fbx_main "test" "staging" "deploy-staging.sh" "$@"
