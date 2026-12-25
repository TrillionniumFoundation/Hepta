#!/usr/bin/env bash
# Recreate modular experiments using one clean, pinned Linux x86-64 checkout.
# The checkout, cold report, interpreter and new external directory are arguments.
set -euo pipefail
umask 077
test "$#" = 4 || { echo 'usage: bash module_chain.sh ROOT COLD PYTHON FRESH_DIRECTORY' >&2; exit 2; }
root=$(realpath "$1")
cold=$(realpath "$2")
py=$3
d=$(realpath -m "$4")
scripts=$(cd "$(dirname "$0")" && pwd -P)
revision=cb9167f7ccb31016b0b93e3b73fe09821dc56a27
test -f "$cold" && test -x "$py" && test "${py:0:1}" = /
case "$d/" in "$root/"*) exit 2;; esac
cd "$root"
check_sources() {
    test "$(git rev-parse HEAD)" = "$revision"
    test -z "$(git status --porcelain)"
}
check_sources
mkdir -m700 "$d"
mkdir -m700 "$d/home" "$d/tmp"
report_digest() {
    sha256sum "$1" | cut -d' ' -f1
}
isolated_python() {
    env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME="$d/home" TMPDIR="$d/tmp" "$py" -I -B "$@"
}
t=experiments/hia_compiler_owners_modular
g3=experiments/hia_current_g3_consumers
w=experiments/hia_word64_consumers
v9=experiments/hia_compiler_modules_v9_generations
base="$d/module1"
gen="$d/bool1"
owners="$d/owners1/owners-build"
isolated_python experiments/hia_compiler_modules_v5_workspace/run_qualification.py \
    --cold-report "$cold" --output "$d/owners1"
isolated_python "$t/run_cold_chain.py" --cold-report "$cold" --output "$base"
bpin=$(report_digest "$base/chain.json")
owner_args=(--original-owners-build "$owners" --original-owners-build-sha256 "$(report_digest "$owners/build-report.json")")
isolated_python "$t/run_cold_behavior.py" --chain "$base" --chain-report-sha256 "$bpin" \
    "${owner_args[@]}" --output "$d/mbehavior1"
baseline=(--baseline-chain "$base" --baseline-report-sha256 "$bpin")
isolated_python "$t/run_recursive_bool_chain.py" "${baseline[@]}" --output "$gen"
gpin=$(report_digest "$gen/chain.json")
generations=(--generations "$gen" --generations-report-sha256 "$gpin")
for mode in baseline behavior; do
    isolated_python "$t/run_recursive_bool_$mode.py" "${baseline[@]}" "${generations[@]}" \
        "${owner_args[@]}" --output "$d/bool-$mode"
done
current=(--compiler-root "$root" --baseline "$base" --baseline-report-sha256 "$bpin" "${generations[@]}")
isolated_python "$w/build_word64_owner.py" "${current[@]}" --output "$d/w64ob"
opin=$(report_digest "$d/w64ob/report.json")
object=(--object "$d/w64ob" --object-report-sha256 "$opin")
consume_source() {
    local script=$1 source=$2 namespace=$3 output=$4
    shift 4
    isolated_python "$script" "${current[@]}" --source "$source" --source-sha256 "$(report_digest "$source")" \
        --namespace "$namespace" --parts 4 --output "$output" "$@"
}
consume_source "$w/run_word64_consumer.py" "$root/$w/word64_sources/object_recursive_bool_word64.hepta" \
    word64_object "$d/w64self" "${object[@]}"
isolated_python "$w/verify_word64_selfhost.py" "${current[@]}" "${object[@]}" \
    --selfhost "$d/w64self" --selfhost-report-sha256 "$(report_digest "$d/w64self/report.json")" --output "$d/w64fixed"
consume_source "$g3/run_current_consumer.py" "$root/$t/slot_bridge.hepta" slot_packer "$d/packslot1"
ppin=$(report_digest "$d/packslot1/report.json")
for name in agent_schema agent_response_schema agent_verify_response_schema; do
    consume_source "$g3/run_current_consumer.py" "$root/examples/hia_bootstrap/$name.hepta" consumer "$d/g3-$name"
    isolated_python "$g3/run_current_source_slot_bridge.py" "${current[@]}" \
        --consumer "$d/g3-$name" --consumer-report-sha256 "$(report_digest "$d/g3-$name/report.json")" \
        --packer "$d/packslot1" --packer-report-sha256 "$ppin" --output "$d/schema-$name"
done
for name in mcp_input_diagnostic mcp_sdk_request mcp_service_setup; do
    consume_source "$w/run_word64_consumer.py" "$root/examples/hia_bootstrap/$name.hepta" \
        "${name#mcp_}" "$d/g3-$name" "${object[@]}"
done
check_sources
isolated_python experiments/hia_compiler_modules_v9_worker/build.py --root "$root" \
    --expected-head "$revision" --cold "$cold" --output "$d/modv9stage0"
m="$d/modv9stage0/installation-files/module-manifest.json"
seed=(--module-manifest "$m" --module-manifest-sha256 "$(report_digest "$m")")
isolated_python -S "$v9/run.py" --baseline-root "$root" --expected-baseline-head "$revision" \
    "${seed[@]}" --output "$d/modv9gen2"
build_twice() {
    local stop=$1 dest=$2
    shift 2
    if isolated_python -S "$@" --expected-head "$revision" --interrupt-after-native --output "$stop"; then
        echo 'interrupted publication unexpectedly succeeded' >&2
        exit 1
    fi
    test ! -e "$stop/installation-files"
    isolated_python -S - "$stop/installation-result.json" <<'PY'
from pathlib import Path
import json, sys
r = json.loads(Path(sys.argv[1]).read_bytes())
if r["status"] != "HOLD" or not r["controlled_interrupt_requested"] or r["manifest_published"]:
    raise ValueError("not a qualified interruption")
PY
    isolated_python -S "$@" --expected-head "$revision" --output "$dest"
}
build_twice "$d/install-stop1" "$d/install-m31" "$v9/build_installation.py" \
    --generation-root "$d/modv9gen2" --expected-generation-inputs-sha256 "$(report_digest "$d/modv9gen2/inputs.json")" \
    --expected-generation-result-sha256 "$(report_digest "$d/modv9gen2/result.json")" "${seed[@]}"
m="$d/install-m31/installation-files/module-generation-manifest.json"
pin=$(report_digest "$m")
isolated_python "$v9/run_worker_qualification.py" --manifest "$m" --manifest-sha256 "$pin" --output "$d/worker-m31"
isolated_python "$scripts/inspect_m3.py" "$m" "$pin" "$d/inspection"
for role in core json_core; do
    if test "$role" = core; then prefix=module; else prefix=core; fi
    dest="$d/stg-$role"
    build_twice "$dest-stop" "$dest" "$v9/build_${role}_profile.py" \
        "--$prefix-manifest" "$m" "--$prefix-manifest-sha256" "$pin"
    m="$dest/installation-files/module-generation-${role//_/-}-manifest.json"
    pin=$(report_digest "$m")
    isolated_python -S "$v9/run_${role}_controls.py" --manifest "$m" --manifest-sha256 "$pin" \
        --output "$dest-test" --expected-head "$revision"
    isolated_python "$v9/run_${role}_worker_qualification.py" --manifest "$m" --manifest-sha256 "$pin" \
        --output "$dest-worker"
done
check_sources
isolated_python tools/qualify_hia_controller_stdio.py --directory "$d/controllers-stdio"
isolated_python tools/qualify_hia_controller_stateful.py --output "$d/controllers-stateful"
isolated_python "$scripts/controller_check.py" --base "$d" --output "$d/fixture" \
    --stdio "$(report_digest "$d/controllers-stdio/REPORT.json")" \
    --stateful "$(report_digest "$d/controllers-stateful/REPORT.json")" \
    --worker "$(report_digest "$d/worker-m31/report.json")" --inspection "$d/inspection" \
    --extra "$(report_digest "$d/inspection/inspection.json")" \
    --input "$(report_digest "$d/schema-agent_schema/bridge.json")" \
    --response "$(report_digest "$d/schema-agent_response_schema/bridge.json")" \
    --proof "$(report_digest "$d/schema-agent_verify_response_schema/bridge.json")"
check_sources
