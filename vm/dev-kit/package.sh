#!/usr/bin/env bash
# Builds the archive for an installation without Docker on the operator's machine.
#   ./package.sh 2.9.3    creates vm/dist/qubership-kafka-vm-2.9.3.zip with the images of this release
set -euo pipefail
cd "$(dirname "$0")/.."
version=${1:?Usage: ./package.sh VERSION}
name="qubership-kafka-vm-$version"
rm -rf "dist/$name" "dist/$name.zip"
mkdir -p "dist/$name"
# The same files as in the image, so that both always install the same way.
sed -n 's/^COPY \(.*\) \.\/[a-z]*$/\1/p' Dockerfile | tr ' ' '\n' | while read -r file; do
  cp -R "$file" "dist/$name/"
done
find "dist/$name" -name __pycache__ -prune -exec rm -rf {} +
sed -i "s|\(ghcr.io/netcracker/[a-z0-9-]*\):main|\1:$version|" "dist/$name/config/defaults.yaml"
if grep -q ':main' "dist/$name/config/defaults.yaml"; then echo "An image is still on main" >&2; exit 1; fi
chmod +x "dist/$name/deploy.py"
python=python3; $python -c "" 2>/dev/null || python=python     # Git Bash on Windows has no python3
$python - "$name" <<'PY'
import shutil, sys
shutil.make_archive(f"dist/{sys.argv[1]}", "zip", "dist", sys.argv[1])
PY
rm -rf "dist/$name"
echo "dist/$name.zip"
