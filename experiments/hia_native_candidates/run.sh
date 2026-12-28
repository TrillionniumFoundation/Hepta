#!/usr/bin/env bash
# Run in a clean checkout with a private executable TMPDIR.
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
: "${SEED:?Set the reviewed compiler path}"
: "${CHECK_PYTHON:?Set the offline solver and packaging interpreter}"
exp=experiments/hia_native_candidates
work=$(mktemp -d)
printf 'Output directory %s\n' "$work"
mkdir "$work"/{home,tmp}
export HOME="$work/home" TMPDIR="$work/tmp" PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
export SOURCE_DATE_EPOCH=1767225600
cp -- "$SEED" "$work/compiler"
chmod 500 "$work/compiler"
test "$(sha256sum "$work/compiler" | cut -c1-64)" = 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
make source
cold="$work/cold1.json"
python3 -B tools/replay_hia_selfhost_cold.py --output "$cold"
compiler=$(python3 -B -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"])==11 and all(cold["checks"].values())
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$cold")
common=(--compiler "$compiler" --cold-report "$cold")
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
for mode in builder v2 v1; do
    opt=()
    case "$mode" in
      builder) opt=(--native-source-envelope --native-runtime-manifest) ;;
      v2) opt=(--native-source-envelope) ;;
    esac
    python3 -I -B tools/build_hia_source_build.py "${common[@]}" --native-compiler "$work/compiler" \
        --native-compiler-sha256 "$pin" "${opt[@]}" --output "$work/$mode"
done
record="$work/builder/build.json"
sha=$(sha256sum "$record" | cut -c1-64)
selected=(--source-builder-manifest "$record" --source-builder-manifest-sha256 "$sha")
for role in preflight assembly-core scalar-helper-module-object borrowed-cfg-module-linker; do
    python3 -I -B tools/build_hia_json_preflight.py "${common[@]}" "${selected[@]}" \
        --candidate "$role" --output "$work/cli-$role"
done
python3 -I -B tools/build_hia_json_preflight.py "${common[@]}" --output "$work/cli-default"
cmp "$work/cli-default/manifest.json" "$work/cli-preflight/manifest.json"

(
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_candidate_build tests.test_hia_native_builder_source_binding tests.test_hia_keyword_compiler_producer tests.test_hia_json_preflight_native tests.test_hia_json_decode_native tests.test_hia_json_canonical_native tests.test_hia_core_json_frontend_native tests.test_hia_standalone_builder_source_binding tests.test_hia_sha256_builder_source_binding > "$work/unit2.out" 2> "$work/unit2.err"
) &
tests=$!
(
record="$work/builder/build.json"
sha=$(sha256sum "$record" | cut -c1-64)
HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON" "$CHECK_PYTHON" -B \
    tools/qualify_hia_machine_encoding_native_callers.py --cold-report "$work/cold1.json" \
    --checked-release-head "$(git rev-parse HEAD)" \
    --evidence "$work/qualified-z3" --source-builder-manifest "$record" --source-builder-manifest-sha256 "$sha"
) > "$work/encoder.log" 2>&1 &
encoder=$!
python3 -I -B "$exp/controls.py" "$work" > "$work/controls.json" 2> "$work/controls.err" &
controls=$!
python3 -I -B "$exp/matrix.py" "$work" > "$work/matrix.json" 2> "$work/matrix.err"
python3 -I -B "$exp/consumers.py" "$work" > "$work/consumers.json" 2> "$work/consumers.err"
wait "$tests"
wait "$encoder"
wait "$controls"
python3 -I -B "$exp/test_report.py" "$work" > "$work/tests.json"
python3 -I -B "$exp/bounds.py" "$work" > "$work/bounds.json"
manifest="$work/selected/machine-encoding/manifest.json"
HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON" "$CHECK_PYTHON" -B \
    tools/qualify_hia_machine_encoding_native_callers.py --development-manifest "$manifest" \
    --evidence "$work/shared-encoder" > "$work/shared-encoder.log" 2>&1
python3 -I -B "$exp/encoder.py" "$work" > "$work/encoder.json"
cat "$work/tests.json" "$work/encoder.json"
