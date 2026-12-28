#!/usr/bin/env bash
# Run in a clean checkout with a private executable TMPDIR.
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
: "${SEED:?Set the reviewed compiler path}"
: "${CHECK_PYTHON:?Set the offline solver and packaging interpreter}"
exp=experiments/hia_native_store_cost_build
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
cpus=$(python3 -B -I "$exp/select_cpu.py" "$work/cpus.json" 8)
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



tool=tools/build_hia_agent_store_cost_sequence.py
python3 -I -B "$tool" "${common[@]}" --output "$work/ordinary"
python3 -I -B "$tool" "${common[@]}" "${selected[@]}" --output "$work/selected"
python3 -I -B - "$work" <<'PY'
import json,hashlib,sys
from pathlib import Path
work=Path(sys.argv[1])
original=json.loads((Path('experiments/hia_native_store_cost_build/original.json')).read_bytes())
assert len(original)==8
for name in list(original)+['sqlite-agent-cost-sequence/link.json']:
    raw=(work/'ordinary'/name).read_bytes()
    assert raw==(work/'selected'/name).read_bytes()
    value=hashlib.sha256(raw).hexdigest()
    if name in original: assert original[name]==dict(bytes=len(raw),sha256=value)
    print('EQUAL',name,value)
PY
du -sh "$work"
echo READY
for route in ordinary isolated selected; do
  extra=()
  if [ "$route" != ordinary ]; then extra=(--cost-source-builder-manifest "$record" --cost-source-builder-manifest-sha256 "$sha"); fi
  if [ "$route" = selected ]; then extra+=(--transaction-source-builder-manifest "$record" --transaction-source-builder-manifest-sha256 "$sha"); fi
  python3 -B -I tools/qualify_hia_native_store.py "${common[@]}" --compiler-profile historical-v95-source "${extra[@]}" --output "$work/gate-$route" || { tail -c 900 "$work/gate-$route/native-controls.log" || :; exit 1; }
  tail -c 250 "$work/gate-$route/native-controls.log"
  du -sh "$work/gate-$route"
done
du -sh "$work"
echo READY
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_store_cost_build tests.test_hia_agent_transaction_build tests.test_hia_native_store_source tests.test_hia_core_loan_module_build tests.test_hia_controller_tools_build tests.test_hia_agent_stdio_build tests.test_hia_worker_build tests.test_hia_leaf_build tests.test_hia_core_pair_build tests.test_hia_keyword_build tests.test_hia_continuation_build tests.test_hia_machine_build tests.test_hia_composite_build tests.test_hia_workspace_build tests.test_hia_filter_build tests.test_hia_core_json_build tests.test_hia_candidate_build tests.test_hia_native_builder_source_binding tests.test_hia_keyword_compiler_producer tests.test_hia_source_build_entrypoint tests.test_hia_standalone_builder_source_binding tests.test_hia_sha256_builder_source_binding tests.test_hia_core_json_frontend_native tests.test_hia_source_envelope tests.test_hia_runtime_manifest tests.test_hia_release_native_pack > "$work/reg.out" 2> "$work/reg.err" || { tail -c 900 "$work/reg.err"; exit 1; }; tail -c 170 "$work/reg.err"
echo REG

"$py" -B tools/run_hia_unittest_gate.py tests.test_hia_controller_install_tools > "$work/consumer.out" 2> "$work/consumer.err" || { tail -c 1520 "$work/consumer.err"; exit 1; }
tail -c 220 "$work/consumer.err"
echo AUX
python3 -I -B - "$work" <<'PY'
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path.cwd()))
from tools import build_hia_controller_install_tools as builder
work=Path(sys.argv[1]);cold=work/'cold1.json';manifest=work/'builder/build.json'
compiler=Path(json.loads(Path(json.loads(cold.read_bytes())['nested_report']).read_bytes())['generations'][-1]['produced_image'])
folder=work/'controller'
r=builder.build(folder,compiler=compiler,cold_report=cold,source_builder_manifest=manifest,source_builder_manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest())
expected=json.loads((Path('experiments/hia_native_store_cost_build/controller.json')).read_bytes())
assert len(expected)==12 and len(r['native_build']['fresh_controller_abi_calls'])==12
for p,row in expected.items():
    assert hashlib.sha256((folder/p).read_bytes()).hexdigest()==row['sha256']
print('CONTROLLER REPLAY')
PY
cold="$work/cold1.json"
compiler=$(python3 -B -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"])==11 and all(cold["checks"].values())
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$cold")
common=(--compiler "$compiler" --cold-report "$cold")
record="$work/builder/build.json"
sha=$(sha256sum "$record" | cut -c1-64)


python3 -B -I tools/qualify_hia_core_loan_modules.py "${common[@]}" --source-builder-manifest "$record" --source-builder-manifest-sha256 "$sha" --output "$work/loan" || { tail -c 1400 "$work/loan/stderr.log"; exit 1; }
tail -c 190 "$work/loan/stderr.log"
echo READY
for stage in audit controls bounds; do
    python3 -I -B "$exp/$stage.py" "$work" > "$work/$stage.json"
done
python3 -I -B "$exp/test_report.py" "$work" > "$work/tests.json"
cat "$work/tests.json"
