#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

case "${1:-}" in
  install|upgrade|verify|services|smoke|test|shell) ;;
  *) echo "Usage: ./deploy.sh {install|upgrade|verify|services|smoke|test|shell}" >&2; exit 2 ;;
esac
[[ $# == 1 ]] || { echo "Run one operation at a time" >&2; exit 2; }

# Git Bash must leave Linux container paths untouched.
export MSYS_NO_PATHCONV=1
kit=$(pwd -W 2>/dev/null || pwd)
src=$(cd .. && (pwd -W 2>/dev/null || pwd))
image=kafka-vm-runner:local
args=(run --rm)
if [[ $1 != test ]]; then
  for file in values.yaml key; do
    [[ -f $file && -s $file ]] || { echo "Expected a non-empty file at vm/dev-kit/$file" >&2; exit 1; }
    args+=(-v "$kit/$file:/input/$file:ro")
  done
  touch known_hosts
  args+=(--tmpfs /root/.ssh:mode=0700 -v "$kit/known_hosts:/input/known_hosts"
         -e ANSIBLE_HOST_KEY_CHECKING=True
         -e "ANSIBLE_SSH_COMMON_ARGS=-o UserKnownHostsFile=/input/known_hosts -o StrictHostKeyChecking=accept-new")
fi

docker build -q -t "$image" ..
if [[ $1 == test || $1 == smoke ]]; then
  image=kafka-vm-dev:local
  docker build -q -t "$image" -f Dockerfile ..
  args+=(-v "$src/tests:/opt/kafka-vm/tests:ro")
fi
case "$1" in
  test) exec docker "${args[@]}" -v "$src/values.example.yaml:/opt/kafka-vm/values.example.yaml:ro" "$image" python -m unittest ;;
  smoke)
    mkdir -p results
    args+=(-v "$kit/results:/results")
    command=(robot --outputdir /results -v VALUES:/input/values.yaml tests/smoke.robot)
    ;;
  shell) args+=(-it); command=(bash) ;;
  *) command=(python deploy.py "$1" /input/values.yaml) ;;
esac
exec docker "${args[@]}" "$image" bash -ec '
  umask 077
  tr -d "\r" < /input/key > /root/.ssh/id_ed25519
  exec "$@"
' -- "${command[@]}"
