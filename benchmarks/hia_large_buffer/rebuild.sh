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
test "$(git rev-parse HEAD)" = 8fe14b8a3b27d7c304fea0ba8533b61c44a50f12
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
run "$scripts/nominal_build.py" "$root" "$q" "$cold" "$d/selectors"
bundle="$d/selectors/bundle.json"
cp "$bundle" "$d/results/selector_bundle.json"
run "$scripts/nominal_run.py" "$root" "$bundle" "$(sha256sum "$bundle"|cut -d' ' -f1)" \
    "$d/five/hia-five-import-elf" "$d/lowered"
cp "$d/lowered/report.json" "$d/results/lowering.json"
original=tests/fixtures/hia_payload_bound/legacy_core.core.hepta
"$d/five/hia-five-import-elf" < "$original" > "$d/lowered/raw.o"
cp "$d/primitive/manifest.json" "$d/results/primitive.json"
run "$scripts/../hia_replay_v2/entries.py" "$d/flat/build.json" "$d/elf/build.json" > "$d/results/entries.json"
run "$scripts/../hia_replay_v2/compare_five.py" "$root" "$d/lowered" "$d/results/widecheck.json"
run tools/build_hia_large.py --compiler "$q" --cold-report "$cold" --output "$d/large"
cp "$d/large/manifest.json" "$d/results/large.json"
run "$scripts/assemble.py" "$root" "$cold" "$q" "$d/large" "$d/direct"
cp "$d/direct/direct.json" "$d/results/direct.json"
run "$scripts/inventory.py" "$root" "$d/flat/hia-native" "$d/elf/hia-native" \
    "$d/primitive/hia-assembly-to-json" "$d/primitive/hia-import-primitive-elf" \
    "$d/borrow/hia-import-borrowed-elf" "$d/five/hia-five-import-elf" \
    "$d/large/hia-large-assemble" "$d/results/inventory.json"

# Build the controller from the same source revision, first via the
# independent modular route and then using the direct assembly products.
pin() { sha256sum "$1" | cut -d' ' -f1; }
l="$d/modules"
bash "$scripts/large_modules.sh" "$root" "$cold" "$py" "$l"
run "$scripts/module_summary.py" "$root" "$l" "$cold" "$d/results/modules.json"
bash "$scripts/worker3.sh" "$root" "$cold" "$py" "$l"
bash "$scripts/fixture3.sh" "$root" "$cold" "$py" "$l"
cp "$l/fixture/fixture.json" "$d/results/modular-controller.json"
t="$l/fixture-raw"
run "$scripts/controller.py" --base "$l" --output "$t" \
    --stdio "$(pin "$l/controllers-stdio/REPORT.json")" \
    --stateful "$(pin "$l/controllers-stateful/REPORT.json")" \
    --worker "$(pin "$l/worker-m31/report.json")" --inspection "$l/inspection" \
    --extra "$(pin "$l/inspection/inspection.json")" --stage "$d/large" \
    --manifest "$(pin "$d/results/large.json")" --cold "$cold" --compiler "$q"
cmp "$t/schema-calls.json" "$l/fixture/schema-calls.json"
cp "$t/fixture.json" "$d/results/controller.json"
run "$scripts/discover.py" "$d/direct" "$d/direct/direct.json" "$(pin "$d/direct/direct.json")" \
    "$t" "$(pin "$t/fixture.json")" "$d/discovery"
cp "$d/discovery/discovery-result.json" "$d/results/discovery.json"
run "$scripts/check.py" "$d/results"
test -z "$(git status --porcelain)"
