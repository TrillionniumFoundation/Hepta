#!/bin/bash
# Apply the five offline increments after a completed trusted Linux replay.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
if [[ $# != 1 && $# != 3 ]]; then
    echo 'usage: bash suite.sh TRUSTED_RUNTIME [COMPLETED_LINUX_REPLAY NEW_WORK]' >&2
    exit 64
fi
D=$(dirname -- "$(realpath -e -- "$0")")
E=$(dirname -- "$D")
R=$(realpath -e -- "$1")
check() {
    env -i PATH="$PATH" LC_ALL="$LC_ALL" timeout --kill-after=5s 90s /usr/bin/python3.12 -IB "$@"
}
check "$E/hia_runtime_text_pages/observe.py"
check "$E/hia_runtime_row_codec/measure.py"
check "$E/hia_runtime_record_view/replay.py"
check "$E/hia_runtime_catalog_readback/catalog_replay.py" "$R"
check "$D/record_replay.py"
if [[ $# == 1 ]]; then
    echo 'Five layout preflights passed. No native replay.'
    exit 0
fi
B=$(realpath -e -- "$2")
T=$(realpath -m -- "$3")
for path in "$(dirname -- "$E")" "$R" "$B"; do
    case "$T/" in "$path/"*) echo 'Use a new private sibling work directory' >&2; exit 64;; esac
done
mkdir -m 700 -- "$T"
run_stage() {
    env -i PATH="$PATH" LC_ALL="$LC_ALL" timeout --kill-after=10s 30m /bin/bash "$@"
}
P="$T/pages"
C="$T/codec"
V="$T/view"
A="$T/catalog"
run_stage "$E/hia_runtime_text_pages/run.sh" "$R" "$B" "$P"
run_stage "$E/hia_runtime_row_codec/run.sh" "$R" "$B" "$P" "$C"
run_stage "$E/hia_runtime_record_view/run.sh" "$R" "$B" "$P" "$C" "$V"
run_stage "$E/hia_runtime_catalog_readback/run.sh" "$R" "$B" "$P" "$C" "$V" "$A"
run_stage "$D/run.sh" "$R" "$B" "$P" "$C" "$V" "$A" "$T/storage"
cd -- "$T"
sha256sum --check --strict <<'PINS'
20ab9d5d814996527224fa7b9db6ff23e41b98d6d713f535ccddf6455ebefb4b  pages/result/remaining.jsonl
295cc0edb6ca832036a194e4cea10c62c5cf99d462aeb9fe943051216880224e  codec/result/remaining.jsonl
a1969dcea2c577a8ea48dcefc2c5add47b7839c883233eee76cc93e7e208d71f  view/result/remaining.jsonl
add002c216544707483d62c77ea6f771ec1176cddcb95b1703c90603a454fc7f  catalog/result/remaining.jsonl
c4a8aa2c49f47999a103607d84b6dc47bd31553dc11247c0060ca3d526ce6f6a  storage/result/remaining.jsonl
PINS
sha256sum */result/events.jsonl
