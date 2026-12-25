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
test "$(git rev-parse HEAD)" = 3c734c34ab7e6c222dda95ea4b7b405d59f0fdff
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
cp "$d/borrow/manifest.json" "$d/results/borr3manifest.json"
cp "$d/five/manifest.json" "$d/results/five3manifest.json"
run "$scripts/nominal_build.py" "$root" "$q" "$cold" "$d/selectors"
bundle="$d/selectors/bundle.json"
cp "$bundle" "$d/results/selector_bundle.json"
run "$scripts/nominal_run.py" "$root" "$bundle" "$(sha256sum "$bundle"|cut -d' ' -f1)" \
    "$d/five/hia-five-import-elf" "$d/lowered"
cp "$d/lowered/report.json" "$d/results/lowering.json"
original=tests/fixtures/hia_payload_bound/legacy_core.core.hepta
run tools/hia_agent_block_projection.py propose "$original" > "$d/lowered/projected.core"
run tools/hia_agent_block_projection.py check "$original" "$d/lowered/projected.core"
"$d/five/hia-five-import-elf" < "$d/lowered/projected.core" > "$d/lowered/projected.o"
run "$scripts/compare_five.py" "$root" "$d/lowered" "$d/results/widecheck.json"
bash "$scripts/large_modules.sh" "$root" "$cold" "$py" "$d/modules"
run "$scripts/module_summary.py" "$root" "$d/modules" "$cold" "$d/results/modules.json"
run "$scripts/replay.py" "$root" "$d/flat/hia-native" "$d/elf/hia-native" \
    "$d/primitive/hia-assembly-to-json" "$d/primitive/hia-import-primitive-elf" \
    "$d/borrow/hia-import-borrowed-elf" "$d/five/hia-five-import-elf" \
    "$d/results/replay394.json"
run "$scripts/check.py" "$d/results"
test -z "$(git status --porcelain)"
