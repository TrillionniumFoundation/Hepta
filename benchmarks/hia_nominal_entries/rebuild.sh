#!/usr/bin/env bash
# Use an absolute Python path and a separate fresh private output directory.
set -euo pipefail
umask 077
ulimit -c 0
test "$#" = 3 || { echo 'usage: bash rebuild.sh CHECKOUT PYTHON FRESH_DIRECTORY' >&2; exit 2; }
root=$(realpath "$1")
py=$2
d=$(realpath -m "$3")
scripts=$(cd "$(dirname "$0")" && pwd -P)
cd "$root"
test "$(git rev-parse HEAD)" = d8a85d26b0231fa1acf13e3e53798c2fcdf53d1f
test -z "$(git status --porcelain)"
test -x "$py"
case "$py" in /*) ;; *) exit 2;; esac
case "$d/" in "$root/"*) exit 2;; esac
mkdir -m700 "$d"
mkdir -m700 "$d/home" "$d/tmp" "$d/results"
run() {
    env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME="$d/home" TMPDIR="$d/tmp" "$py" -I -B "$@"
}
cold="$d/source.json"
run tools/replay_hia_selfhost_cold.py --output "$cold"
q="$d/source.cold/qualification.evidence/B3.image.bin"
for opt in flat elf; do
    run tools/build_hia_agent_stdio.py --compiler "$q" --cold-report "$cold" \
        --output "$d/$opt" --output-profile "$opt"
done
run tools/build_hia_primitive_import.py --compiler "$q" --cold-report "$cold" --output "$d/primitive"
run tools/build_hia_borrowed_import.py --compiler "$q" --cold-report "$cold" --output "$d/borrow"
run tools/build_hia_five_result.py --compiler "$q" --cold-report "$cold" --output "$d/five"
cp "$d/borrow/manifest.json" "$d/results/borrowed.json"
cp "$d/five/manifest.json" "$d/results/wide.json"
cp "$d/primitive/manifest.json" "$d/results/primitive.json"
run "$scripts/../hia_replay_v2/entries.py" "$d/flat/build.json" "$d/elf/build.json" > "$d/results/entries.json"
run tools/build_hia_large.py --compiler "$q" --cold-report "$cold" --output "$d/large"
cp "$d/large/manifest.json" "$d/results/large.json"
for p in record enum; do
    run tools/build_hia_nominal_import.py --profile "$p" --compiler "$q" --cold-report "$cold" --output "$d/$p"
    cp "$d/$p/manifest.json" "$d/results/$p.json"
done
mkdir -m700 "$d/objects"
for name in stored_loan_record partial_record generic_owned_enum; do
    case "$name" in generic*) profile=enum;; *) profile=record;; esac
    env -i PATH= LANG=C "$d/$profile/hia-import-$profile-elf" \
        < "examples/hia_program/$name.hepta" > "$d/objects/$name.o"
done
# Only these two programs retain an explicit host semantic bridge.
for path in examples/hia_program/cooperative_task.hepta examples/hia_recursive_chain/composite_v2.hepta; do
    name=$(basename "$path" .hepta)
    run - "$path" "$d/objects/$name.core" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from hepta.hia_program import verify_program
Path(sys.argv[2]).write_bytes(verify_program(Path(sys.argv[1]).read_bytes()).canonical_bytes)
PY
    "$d/five/hia-five-import-elf" < "$d/objects/$name.core" > "$d/objects/$name.o"
done
"$d/five/hia-five-import-elf" < tests/fixtures/hia_payload_bound/legacy_core.core.hepta > "$d/objects/raw.o"
run "$scripts/../hia_replay_v2/compare_five.py" "$root" "$d/objects" "$d/results/widecheck.json"
run "$scripts/inventory.py" "$root" "$d/flat/hia-native" "$d/elf/hia-native" \
    "$d/primitive/hia-assembly-to-json" "$d/primitive/hia-import-primitive-elf" \
    "$d/borrow/hia-import-borrowed-elf" "$d/five/hia-five-import-elf" "$d/large/hia-large-assemble" \
    "$d/record/hia-import-record-elf" "$d/enum/hia-import-enum-elf" "$d/results/inventory.json"
run "$scripts/check.py" "$d/results"
test -z "$(git status --porcelain)"
