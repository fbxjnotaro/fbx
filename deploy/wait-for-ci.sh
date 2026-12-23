#!/usr/bin/env bash
# Wait until the CI workflow for a commit on a branch succeeds.
# Used by .github/workflows/cd.yml so a red CI never publishes.
set -euo pipefail

sha="${1:-${GITHUB_SHA:-}}"
branch="${2:-${GITHUB_REF_NAME:-}}"
repo="${GITHUB_REPOSITORY:-}"
timeout_s="${FBX_CI_WAIT_TIMEOUT:-1800}"
interval_s="${FBX_CI_WAIT_INTERVAL:-10}"

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

[[ -n "$sha" ]] || die "need a commit SHA (arg1 or GITHUB_SHA)"
[[ -n "$branch" ]] || die "need a branch (arg2 or GITHUB_REF_NAME)"
command -v gh >/dev/null 2>&1 || die "missing command: gh"
command -v jq >/dev/null 2>&1 || die "missing command: jq"

gh_args=(run list --workflow ci.yml --commit "$sha" --branch "$branch" --json status,conclusion,event,databaseId,url --limit 20)
if [[ -n "$repo" ]]; then
  gh_args+=(--repo "$repo")
fi

deadline=$((SECONDS + timeout_s))
while (( SECONDS < deadline )); do
  runs_json="$(gh "${gh_args[@]}")"
  # Prefer the push run for this SHA+branch. A pull_request run is a different event.
  selected="$(printf '%s' "$runs_json" | jq -c '
    (map(select(.event == "push")) | .[0])
    // (.[0] // empty)
  ')"
  if [[ -z "$selected" || "$selected" == "null" ]]; then
    printf 'Waiting for CI run of %s on %s…\n' "$sha" "$branch"
    sleep "$interval_s"
    continue
  fi
  status="$(printf '%s' "$selected" | jq -r '.status')"
  conclusion="$(printf '%s' "$selected" | jq -r '.conclusion // empty')"
  url="$(printf '%s' "$selected" | jq -r '.url')"
  if [[ "$status" != "completed" ]]; then
    printf 'CI still %s: %s\n' "$status" "$url"
    sleep "$interval_s"
    continue
  fi
  if [[ "$conclusion" == "success" ]]; then
    printf 'CI succeeded: %s\n' "$url"
    exit 0
  fi
  die "CI concluded ${conclusion:-unknown} for $sha on $branch ($url). Deploy skipped."
done

die "timed out after ${timeout_s}s waiting for CI of $sha on $branch"
