#!/usr/bin/env bash
# Recreate the private worker and controller from modular experiments using one clean, pinned Linux x86-64 checkout.
# The checkout, cold report, interpreter and new external directory are arguments.
set -euo pipefail
umask 077
test "$#" = 4 || { echo 'usage: bash fixture3.sh ROOT COLD PYTHON MODULAR_BUILD' >&2; exit 2; }
root=$(realpath "$1")
cold=$(realpath "$2")
py=$3
d=$(realpath -m "$4")
scripts=$(cd "$(dirname "$0")" && pwd -P)
revision=8fe14b8a3b27d7c304fea0ba8533b61c44a50f12
test -f "$cold" && test -x "$py" && test "${py:0:1}" = /
case "$d/" in "$root/"*) exit 2;; esac
cd "$root"
check_sources() {
    test "$(git rev-parse HEAD)" = "$revision"
    test -z "$(git status --porcelain)"
}
check_sources
report_digest() {
    sha256sum "$1" | cut -d' ' -f1
}
isolated_python() {
    env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME="$d/home" TMPDIR="$d/tmp" "$py" -I -B "$@"
}
isolated_python "$scripts/controller_check.py" --base "$d" --output "$d/fixture" \
    --stdio "$(report_digest "$d/controllers-stdio/REPORT.json")" \
    --stateful "$(report_digest "$d/controllers-stateful/REPORT.json")" \
    --worker "$(report_digest "$d/worker-m31/report.json")" --inspection "$d/inspection" \
    --extra "$(report_digest "$d/inspection/inspection.json")" \
    --input "$(report_digest "$d/schema-agent_schema/bridge.json")" \
    --response "$(report_digest "$d/schema-agent_response_schema/bridge.json")" \
    --proof "$(report_digest "$d/schema-agent_verify_response_schema/bridge.json")"
check_sources
