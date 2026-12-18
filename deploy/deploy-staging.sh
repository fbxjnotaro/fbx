#!/usr/bin/env bash
# Contabo staging deploy for fbx — always from branch `test`.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/fbx-deploy.sh
source "$ROOT/deploy/lib/fbx-deploy.sh"

# Documented staging URLs (hostnames only — no secrets).
export FBX_HEALTH_URL="${FBX_HEALTH_URL:-https://staging.functionalbox.net}"
export FBX_PUBLIC_WEB_URL="${FBX_PUBLIC_WEB_URL:-https://staging.functionalbox.net}"
export FBX_PUBLIC_API_URL="${FBX_PUBLIC_API_URL:-https://api-staging.functionalbox.net}"
export FBX_CORS_ORIGINS="${FBX_CORS_ORIGINS:-https://staging.functionalbox.net,https://app-staging.functionalbox.net}"
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-fbx-staging}"

fbx_main "test" "staging" "deploy-staging.sh" "$@"
