#!/usr/bin/env bash
# Recreate modular experiments using one clean, pinned Linux x86-64 checkout.
# The checkout, cold report, interpreter and new external directory are arguments.
set -euo pipefail
umask 077
test "$#" = 4 || { echo 'usage: bash large_modules.sh ROOT COLD PYTHON FRESH_DIRECTORY' >&2; exit 2; }
root=$(realpath "$1")
cold=$(realpath "$2")
py=$3
d=$(realpath -m "$4")
revision=3c734c34ab7e6c222dda95ea4b7b405d59f0fdff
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
base="$d/module1"
gen="$d/bool1"
owners="$d/owners1/owners-build"
# Separate logs and a checked wait for every concurrent branch. The original
# process owners still impose their own wall, CPU, stack and address limits.
pids=()
names=()
job() {
    local name=$1
    shift
    names+=("$name")
    ( set -e; "$@" ) > "$d/$name.log" 2>&1 &
    pids+=("$!")
}
barrier() {
    local i failed=0
    for i in "${!pids[@]}"; do
        if wait "${pids[$i]}"; then
            printf '%s ok\n' "${names[$i]}"
        else
            printf '%s failed\n' "${names[$i]}" >&2
            tail -c 500 "$d/${names[$i]}.log" >&2
            failed=1
        fi
    done
    pids=()
    names=()
    test "$failed" -eq 0
}
job owners isolated_python experiments/hia_compiler_modules_v5_workspace/run_qualification.py \
    --cold-report "$cold" --output "$d/owners1"
job base isolated_python "$t/run_cold_chain.py" --cold-report "$cold" --output "$base"
barrier
bpin=$(report_digest "$base/chain.json")
owner_args=(--original-owners-build "$owners" --original-owners-build-sha256 "$(report_digest "$owners/build-report.json")")
job behavior isolated_python "$t/run_cold_behavior.py" --chain "$base" --chain-report-sha256 "$bpin" \
    "${owner_args[@]}" --output "$d/mbehavior1"
baseline=(--baseline-chain "$base" --baseline-report-sha256 "$bpin")
job generations isolated_python "$t/run_recursive_bool_chain.py" "${baseline[@]}" --output "$gen"
barrier
gpin=$(report_digest "$gen/chain.json")
generations=(--generations "$gen" --generations-report-sha256 "$gpin")
for mode in baseline behavior; do
    job "bool-$mode" isolated_python "$t/run_recursive_bool_$mode.py" "${baseline[@]}" "${generations[@]}" \
        "${owner_args[@]}" --output "$d/bool-$mode"
done
current=(--compiler-root "$root" --baseline "$base" --baseline-report-sha256 "$bpin" "${generations[@]}")
job word64 isolated_python "$w/build_word64_owner.py" "${current[@]}" --output "$d/w64ob"
barrier
opin=$(report_digest "$d/w64ob/report.json")
object=(--object "$d/w64ob" --object-report-sha256 "$opin")
consume_source() {
    local script=$1 source=$2 namespace=$3 output=$4
    shift 4
    isolated_python "$script" "${current[@]}" --source "$source" --source-sha256 "$(report_digest "$source")" \
        --namespace "$namespace" --parts 4 --output "$output" "$@"
}
job self consume_source "$w/run_word64_consumer.py" "$root/$w/word64_sources/object_recursive_bool_word64.hepta" \
    word64_object "$d/w64self" "${object[@]}"
job bridge consume_source "$g3/run_current_consumer.py" "$root/$t/slot_bridge.hepta" slot_packer "$d/packslot1"
barrier
job fixed isolated_python "$w/verify_word64_selfhost.py" "${current[@]}" "${object[@]}" \
    --selfhost "$d/w64self" --selfhost-report-sha256 "$(report_digest "$d/w64self/report.json")" --output "$d/w64fixed"
ppin=$(report_digest "$d/packslot1/report.json")
schema_case() {
    local name=$1
    consume_source "$g3/run_current_consumer.py" "$root/examples/hia_bootstrap/$name.hepta" consumer "$d/g3-$name"
    isolated_python "$g3/run_current_source_slot_bridge.py" "${current[@]}" \
        --consumer "$d/g3-$name" --consumer-report-sha256 "$(report_digest "$d/g3-$name/report.json")" \
        --packer "$d/packslot1" --packer-report-sha256 "$ppin" --output "$d/schema-$name"
}
for name in agent_schema agent_response_schema agent_verify_response_schema; do
    job "g3-$name" schema_case "$name"
done
barrier
for name in mcp_input_diagnostic mcp_sdk_request mcp_service_setup; do
    job "g3-$name" consume_source "$w/run_word64_consumer.py" "$root/examples/hia_bootstrap/$name.hepta" \
        "${name#mcp_}" "$d/g3-$name" "${object[@]}"
done
barrier
check_sources
echo "All six complete sources linked"
