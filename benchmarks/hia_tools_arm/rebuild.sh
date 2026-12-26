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
test "$(git rev-parse HEAD)" = dce7ca4e3309c7f05ba58c1129c1f67e88605928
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
if sha256(prior).hexdigest() != "36434dfa0accdb27d415de85d16536cead9c070fded3204277c8f066faced0df":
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
    "$scripts/../hia_tools_affine/evidence/inventory.json" "$d/results/manifest.json" "$d/results/assembly.json"
run "$scripts/witness.py" "$d/tools/hia-tools" d994f7fb65424a24f23b793a4acc8315396d7b7145ffb80530356129c1a08591 "$d/results/witness.json"
run "$scripts/sweep.py" "$d/tools/hia-tools" d994f7fb65424a24f23b793a4acc8315396d7b7145ffb80530356129c1a08591 "$d/results/sweep.json"
run "$scripts/arm.py" "$d/tools/hia-tools" "$d/results/arm.json"
run "$scripts/check.py" "$d/results" "$d/seed.json"
test -z "$(git status --porcelain)"
