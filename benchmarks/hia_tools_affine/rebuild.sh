#!/usr/bin/env bash
set -euo pipefail
umask 077
ulimit -c 0
test "$#" = 3 || { echo 'usage: bash rebuild.sh CHECKOUT PYTHON FRESH_DIRECTORY' >&2; exit 2; }
root=$(realpath "$1")
py=$2
d=$(realpath -m "$3")
scripts=$(cd "$(dirname "$0")" && pwd -P)
cd "$root"
test "$(git rev-parse HEAD)" = 66739f22f1170270d65b23eae313ce28fc827606
test -z "$(git status --porcelain)"
case "$py" in /*) ;; *) exit 2;; esac
case "$d/" in "$root/"*) exit 2;; esac
mkdir -m700 "$d"
mkdir -m700 "$d/home" "$d/tmp" "$d/results"
run() {
    env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME="$d/home" TMPDIR="$d/tmp" "$py" -IB "$@"
}
run tools/replay_hia_selfhost_cold.py --output "$d/seed.json"
run tools/build_hia_agent_tools.py --compiler "$d/seed.cold/qualification.evidence/B3.image.bin" \
    --cold-report "$d/seed.json" --output "$d/tools"
cp "$d/tools/manifest.json" "$d/results/manifest.json"
run - "$scripts/evidence/manifest.json" "$d/results/manifest.json" "$d/seed.json" <<'PY'
from hashlib import sha256
import json, pathlib, sys
prior, manifest, seed = [pathlib.Path(p).read_bytes() for p in sys.argv[1:]]
if sha256(prior).hexdigest() != "bdb36721f3c8dc1417863dc892b40af9ad328c374b0ac81a5db51a5085ba5a16":
    raise SystemExit("reference identity")
expected = json.loads(prior)
expected["cold"] = sha256(seed).hexdigest()
if json.loads(manifest) != expected:
    raise SystemExit("unexpected rebuilt manifest")
PY
pin=$(sha256sum "$d/results/manifest.json" | cut -d' ' -f1)
run tools/check_hia_agent_rebuild.py --manifest "$d/tools/manifest.json" \
    --manifest-sha256 "$pin" --output "$d/results/rebuild.json"
run "$scripts/inventory.py" "$root" "$d/tools/hia-tools" "$d/results" "$d/objects" "$pin"
run "$scripts/../hia_replay_v2/compare_five.py" "$root" "$d/objects" "$d/results/widecheck.json"
run "$scripts/assembly.py" "$root" "$d/tools/hia-tools" \
    "$scripts/../hia_tools_plan/evidence/inventory.json" "$d/results/manifest.json" "$d/results/assembly.json"
run "$scripts/witness.py" "$d/tools/hia-tools" 1d647455427fadff4fa0a55347833c7e6d977fc49253da5c27d8cfd494359e79 "$d/results/witness.json"
run "$scripts/sweep.py" "$d/tools/hia-tools" 1d647455427fadff4fa0a55347833c7e6d977fc49253da5c27d8cfd494359e79 "$d/results/sweep.json"
rustbin=$(rustc --print sysroot)/bin
test -x "$rustbin/rustc"
env -i PATH="/usr/bin:/bin:$rustbin" LANG=C.UTF-8 HOME="$d/home" TMPDIR="$d/tmp" \
    "$py" -IB "$scripts/affine.py" "$d/tools/hia-tools" "$d/results/affine.json"
run "$scripts/check.py" "$d/results" "$d/seed.json"
test -z "$(git status --porcelain)"
