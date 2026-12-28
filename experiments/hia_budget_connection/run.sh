#!/usr/bin/env bash
# Run in a clean checkout with a private executable TMPDIR.
set -eu
set -o pipefail
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
: "${SEED:?Set the reviewed compiler path}"
: "${CHECK_PYTHON:?Set the offline solver and packaging interpreter}"
exp=experiments/hia_native_worker_build
here=experiments/hia_budget_connection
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
# Qualification also exercises an independent LLVM implementation and its ELF policy.
: "${HEPTA_CLANG:?Set a compatible GNU/Linux Clang 20+ driver}"
export HEPTA_CLANG CLANG="$HEPTA_CLANG"
export PATH="$(dirname "$(realpath "$HEPTA_CLANG")"):$PATH"
if [ -n "${EFFECTS_PYTHON:-}" ]; then
    dbpy="$EFFECTS_PYTHON"
else
    python3 -B -m venv --system-site-packages --without-pip "$work/dbsuite"
    dbpy="$work/dbsuite/bin/python"
    z3dir=$("$py" -I -B -c 'import pathlib,z3;print(pathlib.Path(z3.__file__).parent)')
    site=$("$dbpy" -I -B -c 'import sysconfig;print(sysconfig.get_path("purelib"))')
    ln -s -- "$z3dir" "$site/z3"
    "$dbpy" -I -B -c 'import jsonschema,sqlite3,sys,z3;print(sys.version, sqlite3.sqlite_version,z3.get_version());s=z3.Solver();s.add(z3.Int("n")>1);assert s.check()==z3.sat'
fi
cold="$work/cold1.json"
cpus=$(python3 -I -B "$exp/select_cpu.py" "$work/cpus.json" 4)
taskset --cpu-list "$cpus" python3 -B tools/replay_hia_selfhost_cold.py --output "$cold"
compiler=$(python3 -B -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"])==11 and all(cold["checks"].values())
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$cold")
common=(--compiler "$compiler" --cold-report "$cold")
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
for mode in builder; do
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


for kind in execution_budget retirement_state; do
    python3 -I -B "tools/build_hia_${kind}.py" "${common[@]}" --output "$work/ordinary-$kind"
    python3 -I -B "tools/build_hia_${kind}.py" "${common[@]}" "${selected[@]}" --output "$work/selected-$kind"
done
echo PRODUCTS
du -sh "$work"
echo READY
for tag in 312 314;do
    bin="$py"
    if [ "$tag" = 314 ];then bin="$dbpy";fi
    for variant in cursor legacy;do
        "$bin" -I -B "$here/probe.py" "$variant" |tee -a "$work/probe.jsonl"
    done
    "$bin" -I -B "$here/repeated.py" "$work" > "$work/verified$tag.json" 2> "$work/verified$tag.err"
done
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_EXECUTION_BUDGET_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_RETIREMENT_STATE_COLD_REPORT="$work/cold1.json"
"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_execution_budget_native tests.test_hia_retirement_state_native > "$work/effects312.out" 2> "$work/effects312.err" || { tail -c 2300 "$work/effects312.err"; exit 1; }
tail -c 180 "$work/effects312.err"
du -sh "$work"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_EXECUTION_BUDGET_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_RETIREMENT_STATE_COLD_REPORT="$work/cold1.json"
"$py" -I -B "$exp/selected.py" "$work" effects > "$work/replay-effects312.json" 2> "$work/replay-effects312.err" \
    || { tail -c 2450 "$work/replay-effects312.err";exit 1; }
cat "$work/replay-effects312.json"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_EXECUTION_BUDGET_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_RETIREMENT_STATE_COLD_REPORT="$work/cold1.json"
"$dbpy" -B tools/run_hia_unittest_gate.py tests.test_hia_execution_budget_native tests.test_hia_retirement_state_native > "$work/effects314.out" 2> "$work/effects314.err" || { tail -c 2300 "$work/effects314.err"; exit 1; }
tail -c 180 "$work/effects314.err"
du -sh "$work"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_EXECUTION_BUDGET_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_RETIREMENT_STATE_COLD_REPORT="$work/cold1.json"
"$dbpy" -I -B "$exp/selected.py" "$work" effects > "$work/replay-effects314.json" 2> "$work/replay-effects314.err" \
    || { tail -c 2450 "$work/replay-effects314.err";exit 1; }
cat "$work/replay-effects314.json"
echo READY
)
python3 -I -B "$here/test_report.py" "$work" > "$work/tests.json"
cat "$work/tests.json"
