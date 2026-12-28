#!/usr/bin/env bash
# Run from the source root. Keep the archived subject isolated from live Worker state.
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
: "${SEED:?Set SEED to the reviewed executable compiler}"
exp=experiments/hia_native_ledger
work=$(mktemp -d)
printf 'Output directory %s\n' "$work"
mkdir "$work"/{home,tmp}
export HOME="$work/home" TMPDIR="$work/tmp" PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
export SOURCE_DATE_EPOCH=1767225600
cp -- "$SEED" "$work/compiler"
chmod 500 "$work/compiler"
seed="$work/compiler"
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
test "$(sha256sum "$seed" | cut -c1-64)" = "$pin"
make source
cold="$work/cold1.json"
python3 -B tools/replay_hia_selfhost_cold.py --output "$cold"
compiler=$(python3 -B -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS"
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$cold")
common=(--compiler "$compiler" --cold-report "$cold")
for mode in builder v2 v1; do
    opt=()
    case "$mode" in
      builder) opt=(--native-source-envelope --native-runtime-manifest) ;;
      v2) opt=(--native-source-envelope) ;;
    esac
    python3 -I -B tools/build_hia_source_build.py "${common[@]}" --native-compiler "$seed" \
        --native-compiler-sha256 "$pin" "${opt[@]}" --output "$work/$mode"
done
record="$work/builder/build.json"
sha=$(sha256sum "$record" | cut -c1-64)
selected=(--source-builder-manifest "$record" --source-builder-manifest-sha256 "$sha")
python3 -I -B tools/build_hia_installed_release_ledger.py "${common[@]}" --output "$work/ordinary"
python3 -I -B tools/build_hia_installed_release_ledger.py "${common[@]}" "${selected[@]}" --output "$work/selected"
for file in manifest.json installed-release-ledger.image.bin; do
    cmp "$work/ordinary/$file" "$work/selected/$file"
    sha256sum "$work/selected/$file"
done
source_file=examples/hia_bootstrap/installed_release_ledger.hepta
source_pin=$(sha256sum "$source_file" | cut -c1-64)
subject=tests/fixtures/hia_installed_release/prepared_worker_release_subject.json
test "$(sha256sum "$subject" | cut -c1-64)" = b317fd820bfe2deacc8f73797c737cf6d9630c16704157ad4bce294210d99be6
for route in selected ordinary; do
    image="$work/$route/installed-release-ledger.image.bin"
    pin=$(sha256sum "$image" | cut -c1-64)
    python3 -I -B tools/qualify_hia_installed_release_ledger.py --image "$image" \
        --image-sha256 "$pin" --source "$source_file" --source-sha256 "$source_pin" \
        --output "$work/$route-policy" > "$work/$route-policy.log"
    python3 -I -B tools/qualify_hia_installed_release_ledger_helper.py --image "$image" \
        --image-sha256 "$pin" --subject "$subject" --output "$work/$route-helper" \
        > "$work/$route-helper.log"
done
python3 -B -m unittest -v tests.test_hia_installed_release_build tests.test_hia_installed_release_source \
    tests.test_hia_installed_release_gate > "$work/ledger-tests.out" 2> "$work/ledger-tests.err"
python3 -B -m unittest -v tests.test_hia_runtime_manifest tests.test_hia_source_envelope \
    tests.test_hia_release_native_pack tests.test_hia_source_build_bootstrap > "$work/helpers.out" 2> "$work/helpers.err"
python3 -I -B "$exp/audit.py" "$work" > "$work/report.json"
cat "$work/report.json"
