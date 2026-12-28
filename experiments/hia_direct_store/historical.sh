#!/bin/bash
# Recheck the recorded 33 calls against the exact qualifier recorded by runtime.py.
set -euo pipefail
umask 077
d=$(dirname "$(realpath -e "${BASH_SOURCE[0]}")")
root=$(realpath -e "$d/../..")
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch/experiments" "$scratch/examples/hia_bootstrap" "$scratch/tests"
cp -R "$d" "$scratch/experiments/hia_direct_store"
cp -R "$root/examples/hia_bootstrap/agent_store" "$scratch/examples/hia_bootstrap/"
cp "$root/tests/test_hia_agent_store_runtime.py" "$scratch/tests/"
tree=908b6e9b51a80529810495158fdaf94b821f2b8b
git -C "$root" archive --format=tar "$tree" -- tools/qualify_hia_native_store.py | tar -xf - -C "$scratch"
python3 -IB "$scratch/experiments/hia_direct_store/audit.py"
