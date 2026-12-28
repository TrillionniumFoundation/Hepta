#!/usr/bin/env bash
# Run one original development gate per invocation. See MATRIX_4A.md.
set -euo pipefail
umask 077
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1 GIT_NO_LAZY_FETCH=1
if (( $# != 8 )); then
  echo "usage: $0 STEP HEPTA RUNTIME PYTHON BINARY SHA256 CHAIN PRIVATE_WORK" >&2
  exit 64
fi
H=$(realpath -e "$2")
R=$(realpath -e "$3")
P=$4
BIN=$(realpath -e "$5")
EXPECTED=$6
CHAIN=$(realpath -e "$7")
W=$(realpath -e "$8")
[[ $P == /* && -x $P && -x $BIN && $EXPECTED =~ ^[0-9a-f]{64}$ ]]
[[ $W != / && $(stat -c '%u:%a' "$W") == "$(id -u):700" ]]
for root in "$H" "$R" "$CHAIN"; do
  [[ "$W/" != "$root/"* ]] || exit 64
done
MODULES="$W/modules"
SSH_ROOT="$W/ssh"
export TMPDIR="$W/temp" TMP="$W/temp" TEMP="$W/temp"
cd "$H"
hepta=$(git rev-parse HEAD)
runtime=ea03612e3814a02c0121e68dab66cd26e2eca0d1
test "$hepta" = 4a937257d1763cead7844c905743bd5203fd2ba9
test -z "$(git status --porcelain)"
test "$runtime" = "$(git -C "$R" rev-parse HEAD)"
test -z "$(git -C "$R" status --porcelain)"
digest() { sha256sum "$1" | cut -d' ' -f1; }
test "$(digest "$BIN")" = "$EXPECTED"
test "$(git -C "$R" show 02c390876d4681ddfb90bb9dd6269bbf4e6f6419:deploy/mcp_tool_contract.py | sha256sum | cut -d' ' -f1)" = e2b29f987d3aaa863d7bf6879d0d6a835a807c133c5c355b6a4e69bce9c3e216
case "$1" in
  init)
    test -z "$(ls -A "$W")"
    mkdir -m 700 "$TMPDIR" "$MODULES" "$SSH_ROOT"
    exit 0
    ;;
  preflight) test ! -e "$W/preflight.json" ;;
  modules) test -z "$(ls -A "$MODULES")" ;;
  m0|m0core|m3|core|json) test ! -e "$SSH_ROOT/$1-mcp"; test ! -e "$SSH_ROOT/$1-mcp.private" ;;
  default|extended|arm64|typed)
    test ! -e "$SSH_ROOT/$1"; test ! -e "$SSH_ROOT/$1.private"
    if [[ $1 == typed ]]; then test ! -e "$SSH_ROOT/typed-installed"; test ! -e "$SSH_ROOT/typed-agent"; fi ;;
  matrix) ;;
  *) exit 64 ;;
esac
for dir in "$TMPDIR" "$MODULES" "$SSH_ROOT"; do
  test -d "$dir" && test ! -L "$dir" || exit 64
done

pair=(--runtime "$BIN" --runtime-source "$R" --expected-runtime-source "$runtime"
      --hepta "$H" --expected-hepta-source "$hepta" --environment-profile private-local-ssh-v1
      --allow-private-local-sshd --private-local-root "$SSH_ROOT")
tests_dir="$R/tests"
joint="$tests_dir/hia_native_helper_mcp_integration.py"

worker=experiments/hia_compiler_modules_v9_worker
observe_module() {
  local label=$1 manifest=$2 suffix=$3 folder="$4/$1-worker"
  "$P" -I -B "$worker/run_mcp_qualification.py" "${pair[@]}" --manifest "$manifest" \
    --expected-manifest-sha256 "$(digest "$manifest")" \
    --worker-profile "module-built-classic-v9-${suffix}object-development-v1" \
    --expected-word-object-sha256 "$(digest "$folder/candidate.o")" \
    --expected-word-object-bytes "$(stat -c %s "$folder/candidate.o")" \
    --expected-complete-object-sha256 "$(digest "$folder/complete-compiler.o")" \
    --expected-complete-object-bytes "$(stat -c %s "$folder/complete-compiler.o")" \
    --output "$SSH_ROOT/$label-mcp"
}

case "$1" in
modules)
m0="$CHAIN/m0/installation-files/module-manifest.json"
"$P" -I -B "$worker/build_core_profile.py" --expected-head "$hepta" \
  --module-manifest "$m0" --module-manifest-sha256 "$(digest "$m0")" --output "$MODULES/m0core"
m0core="$MODULES/m0core/installation-files/module-core-manifest.json"
"$P" -I -B "$worker/run_worker_qualification.py" --manifest "$m0" \
  --manifest-sha256 "$(digest "$m0")" --output "$MODULES/m0-worker"
"$P" -I -B "$worker/run_worker_qualification.py" --native-core --manifest "$m0core" \
  --manifest-sha256 "$(digest "$m0core")" --output "$MODULES/m0core-worker"
;;
default)
"$P" -I -B "$joint" "${pair[@]}" --keyed-discovery --assembly-v2 \
  --cold-report "$CHAIN/cold.json" --output "$SSH_ROOT/default"
;;
extended)
"$P" -I -B "$joint" "${pair[@]}" --keyed-discovery --selfhost-object-producer \
  --selfhost-scalar-shared-producer --selfhost-scalar-shared-execution \
  --selfhost-scalar-leaf-execution --native-slot-status \
  --cold-report "$CHAIN/cold.json" --output "$SSH_ROOT/extended"
;;
arm64)
"$P" -I -B "$joint" "${pair[@]}" --keyed-discovery --hosted-arm64-objects \
  --hosted-arm64-object-proofs --hosted-arm64-native-owners --hosted-arm64-native-core-owners \
  --hosted-arm64-native-json-core-owners --cold-report "$CHAIN/cold.json" --output "$SSH_ROOT/arm64"
;;
typed)
HEPTA_HIA_TYPED_WORKSPACE_INSTALLED_COLD_REPORT="$CHAIN/cold.json" \
HEPTA_HIA_TYPED_WORKSPACE_INSTALLED_FIXTURE_EVIDENCE="$SSH_ROOT/typed-installed" \
  "$P" -I -B tools/run_hia_unittest_gate.py \
  tests.test_hia_typed_workspace_installed_pipeline.TypedWorkspaceInstalledNativeTests
HEPTA_HIA_TYPED_WORKSPACE_AGENT_COLD_REPORT="$CHAIN/cold.json" \
HEPTA_HIA_TYPED_WORKSPACE_AGENT_FIXTURE_EVIDENCE="$SSH_ROOT/typed-agent" \
  "$P" -I -B tools/run_hia_unittest_gate.py \
  tests.test_hia_typed_workspace_agent.TypedWorkspaceAgentNativeTests
typed=(--typed-scalar-workspace-profile hepta.hia.agent.typed-scalar-workspace-elf.v1)
for role in graph object linker; do
  file="$SSH_ROOT/typed-agent/build-$role/manifest.json"
  typed+=("--typed-scalar-workspace-$role-manifest" "$file"
          "--typed-scalar-workspace-$role-manifest-sha256" "$(digest "$file")")
done
"$P" -I -B "$joint" "${pair[@]}" --keyed-discovery "${typed[@]}" \
  --cold-report "$CHAIN/cold.json" --output "$SSH_ROOT/typed"
;;
m0)
m0="$CHAIN/m0/installation-files/module-manifest.json"
observe_module m0 "$m0" "" "$MODULES"
;;
m0core)
m0core="$MODULES/m0core/installation-files/module-core-manifest.json"
observe_module m0core "$m0core" native-core- "$MODULES"
;;
m3)
observe_module m3 "$CHAIN/m3/installation-files/module-generation-manifest.json" generational- "$CHAIN"
;;
core)
observe_module core "$CHAIN/core/installation-files/module-generation-core-manifest.json" \
  generational-native-core- "$CHAIN"
;;
json)
observe_module json "$CHAIN/json/installation-files/module-generation-json-core-manifest.json" \
  generational-native-json-core- "$CHAIN"
;;
matrix)
"$P" -I -B "$H/tools/summarize_hia_mcp_matrix.py" --chain "$CHAIN" --modules "$MODULES" --ssh "$SSH_ROOT" --hepta "$hepta" --runtime "$runtime" --binary "$EXPECTED" --extended --arm64 --typed
;;
preflight)
"$P" -I -B "$H/tests/hia_cross_host_preflight_integration.py" --runtime-checkout "$R" --runtime-revision "$runtime" --report "$W/preflight.json"
;;
*) exit 64 ;;
esac

