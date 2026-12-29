#!/usr/bin/env bash
# Run in a clean checkout with a private executable TMPDIR.
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
: "${SEED:?Set the reviewed compiler path}"
: "${CHECK_PYTHON:?Set the offline solver and packaging interpreter}"
exp=experiments/hia_native_worker_build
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


for kind in worker_report json_wire execution_budget slot_ledger slot_result retirement_state agent_data_json agent_identity agent_binary64 agent_binary64_format owned_lease_transition; do
    python3 -I -B "tools/build_hia_${kind}.py" "${common[@]}" --output "$work/ordinary-$kind"
    python3 -I -B "tools/build_hia_${kind}.py" "${common[@]}" "${selected[@]}" --output "$work/selected-$kind"
done
echo PRODUCTS
du -sh "$work"
echo READY
for stage in audit bounds controls;do
    python3 -I -B "$exp/$stage.py" "$work" > "$work/$stage.json"
done
HEPTA_HIA_TEST_PACKAGING_PYTHON="$py" "$py" -I -B "$exp/operator_check.py" "$work" > "$work/operator.json"
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_worker_build tests.test_hia_leaf_build tests.test_hia_core_pair_build tests.test_hia_keyword_build tests.test_hia_continuation_build tests.test_hia_machine_build tests.test_hia_composite_build tests.test_hia_workspace_build tests.test_hia_filter_build tests.test_hia_core_json_build tests.test_hia_candidate_build tests.test_hia_native_builder_source_binding tests.test_hia_keyword_compiler_producer tests.test_hia_source_build_entrypoint tests.test_hia_standalone_builder_source_binding tests.test_hia_sha256_builder_source_binding tests.test_hia_core_json_frontend_native tests.test_hia_source_envelope tests.test_hia_runtime_manifest tests.test_hia_release_native_pack > "$work/reg.out" 2> "$work/reg.err" || { tail -c 900 "$work/reg.err"; exit 1; }; tail -c 170 "$work/reg.err"
echo REG
# Isolate the transition policy, then check the joint ledger/owner path.
# The fixture reads both pins during module import.
for how in ordinary selected;do (
unset HEPTA_OWNED_LEASE_TEST_NATIVE_MANIFEST
export HEPTA_OWNED_LEASE_TEST_TRANSITION_MANIFEST="$work/$how-owned_lease_transition/manifest.json"
"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_owned_lease_transition_native tests.test_hia_owned_leases > "$work/transition-$how.out" 2> "$work/transition-$how.err" || { tail -c 1320 "$work/transition-$how.err";exit 1; };tail -c 150 "$work/transition-$how.err"
);done
for how in ordinary selected;do (
export HEPTA_OWNED_LEASE_TEST_NATIVE_MANIFEST="$work/$how-slot_ledger/manifest.json"
export HEPTA_OWNED_LEASE_TEST_TRANSITION_MANIFEST="$work/$how-owned_lease_transition/manifest.json"
"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_owned_lease_transition_native tests.test_hia_owned_leases > "$work/owners-$how.out" 2> "$work/owners-$how.err" || { tail -c 1320 "$work/owners-$how.err";exit 1; };tail -c 150 "$work/owners-$how.err"
);done

(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_WORKER_REPORT_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_JSON_WIRE_COLD_REPORT="$work/cold1.json"
"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_worker_report_native tests.test_hia_worker_report_custody tests.test_hia_json_wire_native tests.test_hia_json_wire_entry tests.test_hia_json_wire_cache > "$work/worker.out" 2> "$work/worker.err" || { tail -c 2300 "$work/worker.err"; exit 1; }
tail -c 180 "$work/worker.err"
du -sh "$work"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_SLOT_LEDGER_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_SLOT_STATUS_COLD_REPORT="$work/cold1.json"
"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_slot_ledger_native tests.test_hia_slot_result_native tests.test_hia_slot_result_catalog > "$work/ledger.out" 2> "$work/ledger.err" || { tail -c 2300 "$work/ledger.err"; exit 1; }
tail -c 180 "$work/ledger.err"
du -sh "$work"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"

"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_agent_identity_native tests.test_hia_agent_identity_source_binding tests.test_hia_agent_data_json_native tests.test_hia_agent_binary64_native tests.test_hia_agent_binary64_format_native > "$work/agent.out" 2> "$work/agent.err" || { tail -c 2300 "$work/agent.err"; exit 1; }
tail -c 180 "$work/agent.err"
du -sh "$work"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_SLOT_LEDGER_COLD_REPORT="$work/cold1.json"
"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_slot_ledger_native_integration > "$work/integration2.out" 2> "$work/integration2.err" || { tail -c 2300 "$work/integration2.err"; exit 1; }
tail -c 180 "$work/integration2.err"
du -sh "$work"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_EXECUTION_BUDGET_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_RETIREMENT_STATE_COLD_REPORT="$work/cold1.json"
"$dbpy" -B tools/run_hia_unittest_gate.py tests.test_hia_execution_budget_native tests.test_hia_retirement_state_native > "$work/effects4.out" 2> "$work/effects4.err" || { tail -c 2300 "$work/effects4.err"; exit 1; }
tail -c 180 "$work/effects4.err"
du -sh "$work"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_WORKER_REPORT_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_JSON_WIRE_COLD_REPORT="$work/cold1.json"
"$py" -I -B "$exp/selected.py" "$work" worker > "$work/replay-worker.json" 2> "$work/replay-worker.err" \
    || { tail -c 2450 "$work/replay-worker.err";exit 1; }
cat "$work/replay-worker.json"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_SLOT_LEDGER_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_SLOT_STATUS_COLD_REPORT="$work/cold1.json"
"$py" -I -B "$exp/selected.py" "$work" ledger > "$work/replay-ledger.json" 2> "$work/replay-ledger.err" \
    || { tail -c 2450 "$work/replay-ledger.err";exit 1; }
cat "$work/replay-ledger.json"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"

"$py" -I -B "$exp/selected.py" "$work" agent > "$work/replay-agent.json" 2> "$work/replay-agent.err" \
    || { tail -c 2450 "$work/replay-agent.err";exit 1; }
cat "$work/replay-agent.json"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_SLOT_LEDGER_COLD_REPORT="$work/cold1.json"
"$py" -I -B "$exp/selected.py" "$work" integration > "$work/replay-integration.json" 2> "$work/replay-integration.err" \
    || { tail -c 2450 "$work/replay-integration.err";exit 1; }
cat "$work/replay-integration.json"
echo READY
)
(
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$py"
export HEPTA_HIA_EXECUTION_BUDGET_COLD_REPORT="$work/cold1.json"
export HEPTA_HIA_RETIREMENT_STATE_COLD_REPORT="$work/cold1.json"
"$dbpy" -I -B "$exp/selected.py" "$work" effects > "$work/replay-effects4.json" 2> "$work/replay-effects4.err" \
    || { tail -c 2450 "$work/replay-effects4.err";exit 1; }
cat "$work/replay-effects4.json"
echo READY
)
python3 -I -B "$exp/test_report.py" "$work" > "$work/tests.json"
cat "$work/tests.json"
