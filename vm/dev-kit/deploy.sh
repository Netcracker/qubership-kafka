#!/usr/bin/env bash
# Installs the working copy on your VMs. Docker is the only requirement.
#   ./deploy.sh {plan|apply|verify} [options of deploy.py]
#   ./deploy.sh smoke
# SITE         directory with values.yaml, key and optionally .env, default ./site
# BUILD_ARGS   for example "--build-arg BASE_IMAGE=... --build-arg PIP_INDEX_URL=..."
set -euo pipefail
export MSYS_NO_PATHCONV=1    # Git Bash must not change container paths
kit=$(cd "$(dirname "$0")" && pwd)
native() { (cd "$1" && (pwd -W 2>/dev/null || pwd)); }
site=${SITE:-$kit/site}
action=${1:-}
case "$action" in
  plan|apply|verify|smoke) shift ;;
  *) sed -n '2,6p' "$0" >&2; exit 2 ;;
esac
[[ -s $site/values.yaml ]] || { echo "$site/values.yaml is missing. Start from values.example.yaml" >&2; exit 1; }
read -ra build_args <<<"${BUILD_ARGS:-}"
run=(docker run --rm)
[[ ! -f $site/.env ]] || run+=(--env-file "$(native "$site")/.env")
[[ -z ${DOCKER_NETWORK:-} ]] || run+=(--network "$DOCKER_NETWORK")
if [[ $action == smoke ]]; then
  docker build -q -t kafka-vm-smoke:local "${build_args[@]+"${build_args[@]}"}" "$(native "$kit/../tests")" >/dev/null
  mkdir -p "$site/results"
  exec "${run[@]}" -v "$(native "$site")/values.yaml:/values.yaml:ro" -v "$(native "$site/results"):/results" kafka-vm-smoke:local
fi
docker build -q -t kafka-vm:local "${build_args[@]+"${build_args[@]}"}" "$(native "$kit/..")" >/dev/null
exec "${run[@]}" -v "$(native "$site"):/site" kafka-vm:local "$action" --values /site/values.yaml "$@"
