#!/usr/bin/env bash
# Run in a clean checkout with a private executable TMPDIR.
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
: "${SEED:?Set the reviewed compiler path}"
: "${CHECK_PYTHON:?Set the offline solver and packaging interpreter}"
exp=experiments/hia_native_core_cli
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
for profile in flat elf exec; do
    python3 -I -B tools/build_hia_core_json_cli.py "${common[@]}" \
        --output-profile "$profile" --output "$work/ordinary-$profile"
    python3 -I -B tools/build_hia_core_json_cli.py "${common[@]}" "${selected[@]}" \
        --output-profile "$profile" --output "$work/selected-$profile"
    for file in hia-core-json frontend/core-json-frontend.image.bin frontend/manifest.json native-packer.image.bin; do
        cmp "$work/ordinary-$profile/$file" "$work/selected-$profile/$file"
    done
    cmp "$work/ordinary-$profile/native-pack.input.bin" "$work/selected-$profile/native-pack/frame/stdout.bin"
done
cmp "$work/ordinary-elf/compiler-manifest.json" "$work/selected-elf/compiler-manifest.json"
python3 -I -B tools/qualify_hia_selfhost_keyword_bundle.py "${common[@]}" --output "$work/keyword.json"

python3 -B tools/run_hia_unittest_gate.py tests.test_hia_core_json_build tests.test_hia_candidate_build tests.test_hia_native_builder_source_binding tests.test_hia_keyword_compiler_producer tests.test_hia_source_build_entrypoint tests.test_hia_standalone_builder_source_binding tests.test_hia_sha256_builder_source_binding tests.test_hia_core_json_frontend_native tests.test_hia_source_envelope tests.test_hia_runtime_manifest tests.test_hia_release_native_pack > "$work/reg.out" 2> "$work/reg.err" || { tail -c 900 "$work/reg.err"; exit 1; }; tail -c 170 "$work/reg.err"
python3 -I -B "$exp/audit.py" "$work" > "$work/audit.json"
python3 -I -B "$exp/bounds.py" "$work" > "$work/bounds.json"
HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON" python3 -I -B "$exp/consumers.py" "$work" \
    > "$work/consumers.json" 2> "$work/consumers.err"
(
export HEPTA_HIA_KEYWORD_COMPILER_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_KEYWORD_COMPILER_QUALIFICATION="$work/keyword.json"
export HEPTA_HIA_KEYWORD_COMPILER_EVIDENCE="$work/keyword-gate"
image=$(python3 -I -B - "$work/keyword.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
if r['status']!='KEYWORD_MODULE_QUALIFICATION_PASS' or not all(r['checks'].values()):
    raise ValueError('unqualified keyword modules')
n=json.load(open(r['nested_report_path']))
if n['status']!='KEYWORD_MODULE_SELFHOST_PASS' or not all(n['checks'].values()):
    raise ValueError('unqualified nested keyword checks')
print(n['original_generations'][-1]['bundle']['path'])
PY
)
export HEPTA_HIA_KEYWORD_COMPILER_IMAGE="$image"
HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON" python3 -B tools/run_hia_unittest_gate.py \
    tests.test_hia_keyword_compiler_producer_native > "$work/kw.out" 2> "$work/kw.err"

)
python3 -I -B "$exp/controls.py" "$work" > "$work/controls.json"
python3 -I -B "$exp/test_report.py" "$work" > "$work/tests.json"
cat "$work/tests.json"
