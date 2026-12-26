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
test "$(git rev-parse HEAD)" = 4e3e86cafdb6741f9943f24d24dc17f65312c454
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
if sha256(prior).hexdigest() != "22a5b384cfa71ec49ab3f5d6dc79a7aefd68688505f4b010bdd071646ae7e166":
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
    "$scripts/../hia_tools_selfbuild/evidence/inventory.json" "$d/results/manifest.json" "$d/results/assembly.json"
run "$scripts/pair.py" --output "$d/results/reference.json"
run "$scripts/pair.py" --cold "$d/seed.json" --tools "$d/tools/hia-tools" \
    --tools-sha256 c5193a25fed0367e8686402c757f29e4545091025897039d4b86c44b400c4423 --output "$d/results/native.json"
run "$scripts/check.py" "$d/results" "$d/seed.json"
test -z "$(git status --porcelain)"
