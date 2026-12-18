#!/usr/bin/env bash
# Contabo production deploy for fbx — always from branch `main`.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/fbx-deploy.sh
source "$ROOT/deploy/lib/fbx-deploy.sh"

export FBX_HEALTH_URL="${FBX_HEALTH_URL:-https://functionalbox.com}"
export FBX_PUBLIC_WEB_URL="${FBX_PUBLIC_WEB_URL:-https://functionalbox.com}"
export FBX_PUBLIC_API_URL="${FBX_PUBLIC_API_URL:-https://api.functionalbox.com}"
export FBX_CORS_ORIGINS="${FBX_CORS_ORIGINS:-https://functionalbox.com,https://www.functionalbox.com,https://app.functionalbox.com}"
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-fbx-prod}"

fbx_main "main" "prod" "deploy-prod.sh" "$@"
