#!/usr/bin/env bash
# Run in a clean checkout with a private executable TMPDIR.
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
: "${SEED:?Set the reviewed compiler path}"
: "${CHECK_PYTHON:?Set the offline solver and packaging interpreter}"
exp=experiments/hia_native_keyword_build
work=$(mktemp -d)
printf 'Output directory %s\n' "$work"
mkdir "$work"/{home,tmp}
export HOME="$work/home" TMPDIR="$work/tmp" PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
export SOURCE_DATE_EPOCH=1767225600
cp -- "$SEED" "$work/compiler"
chmod 500 "$work/compiler"
test "$(sha256sum "$work/compiler" | cut -c1-64)" = 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
py=$CHECK_PYTHON
make source
cold="$work/cold1.json"
cpus=$(python3 -I -B "$exp/select_cpu.py" "$work/cpus.json")
taskset --cpu-list "$cpus" python3 -B tools/replay_hia_selfhost_cold.py --output "$cold"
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


for mode in flat elf-object elf-executable;do
  python3 -I -B tools/build_hia_selfhost_keyword_bundle.py "${common[@]}" --output-format "$mode" --output "$work/ordinary-$mode"
  python3 -I -B tools/build_hia_selfhost_keyword_bundle.py "${common[@]}" --output-format "$mode" "${selected[@]}" --output "$work/selected-$mode"
  cmp "$work/ordinary-$mode/B1-bundle.image.bin" "$work/selected-$mode/B1-bundle.image.bin"
done
echo PRODUCTS
du -sh "$work"
cpus=$(python3 -I -B "$exp/select_cpu.py" "$work/keyword-cpus.json" 8)
taskset --cpu-list "$cpus" python3 -I -B tools/qualify_hia_selfhost_keyword_bundle.py "${common[@]}" --output "$work/keyword.json"
du -sh "$work"
echo READY
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_keyword_build tests.test_hia_continuation_build tests.test_hia_machine_build tests.test_hia_composite_build tests.test_hia_workspace_build tests.test_hia_filter_build tests.test_hia_core_json_build tests.test_hia_candidate_build tests.test_hia_native_builder_source_binding tests.test_hia_keyword_compiler_producer tests.test_hia_source_build_entrypoint tests.test_hia_standalone_builder_source_binding tests.test_hia_sha256_builder_source_binding tests.test_hia_core_json_frontend_native tests.test_hia_source_envelope tests.test_hia_runtime_manifest tests.test_hia_release_native_pack > "$work/reg.out" 2> "$work/reg.err" || { tail -c 900 "$work/reg.err"; exit 1; }; tail -c 170 "$work/reg.err"
echo REG
export HEPTA_HIA_KEYWORD_DELIVERY_BOOTSTRAP="$work/selected-flat/B1-bundle.image.bin"
export HEPTA_HIA_KEYWORD_DELIVERY_EVIDENCE="$work/delivery"
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_keyword_modules tests.test_hia_selfhost_keyword_delivery \
 > "$work/delivery.out" 2> "$work/delivery.err" || { tail -c 1900 "$work/delivery.err"; exit 1; }
echo DELIVERY
du -sh "$work"
unset HEPTA_HIA_KEYWORD_DELIVERY_BOOTSTRAP HEPTA_HIA_KEYWORD_DELIVERY_EVIDENCE
export HEPTA_HIA_KEYWORD_COMPILER_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_KEYWORD_COMPILER_QUALIFICATION="$work/keyword.json"
export HEPTA_HIA_KEYWORD_COMPILER_IMAGE="$work/selected-flat/B1-bundle.image.bin"
export HEPTA_HIA_KEYWORD_COMPILER_EVIDENCE="$work/producer"
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_keyword_compiler_producer_native \
 > "$work/producer.out" 2> "$work/producer.err" || { tail -c 1800 "$work/producer.err"; exit 1; }
echo PRODUCER
du -sh "$work"
unset HEPTA_HIA_KEYWORD_COMPILER_COLD_REPORT HEPTA_HIA_KEYWORD_COMPILER_QUALIFICATION
unset HEPTA_HIA_KEYWORD_COMPILER_IMAGE HEPTA_HIA_KEYWORD_COMPILER_EVIDENCE HEPTA_HIA_TEST_PACKAGING_PYTHON
for stage in audit successors bounds controls; do
    python3 -I -B "$exp/$stage.py" "$work" > "$work/$stage.json"
done
python3 -I -B "$exp/test_report.py" "$work" > "$work/tests.json"
cat "$work/tests.json"
