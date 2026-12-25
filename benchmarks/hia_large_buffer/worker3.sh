#!/usr/bin/env bash
# Recreate the private worker and controller from modular experiments using one clean, pinned Linux x86-64 checkout.
# The checkout, cold report, interpreter and new external directory are arguments.
set -euo pipefail
umask 077
test "$#" = 4 || { echo 'usage: bash worker3.sh ROOT COLD PYTHON MODULAR_BUILD' >&2; exit 2; }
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
test -d "$d/home" && test -d "$d/tmp"
test ! -e "$d/modv9stage0"
mkdir -m700 "$d/home-worker" "$d/tmp-worker"
report_digest() {
    sha256sum "$1" | cut -d' ' -f1
}
isolated_python() {
    env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME="$d/home-worker" TMPDIR="$d/tmp-worker" "$py" -I -B "$@"
}
v9=experiments/hia_compiler_modules_v9_generations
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
check_sources
