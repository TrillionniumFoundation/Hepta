#!/bin/bash
# Trusted checkouts and fresh private work only. No service or deployment.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
if [[ $# != 1 && $# != 15 ]]; then
    echo 'usage: bash run.sh RUNTIME [LINUX_REPLAY STORAGE_SUITE TEXT_CALLS PUBLIC_READ STATE ARCHIVE WIRE NUMERIC SEGMENT FRAME RECORD LAYOUT CATALOG NEW_WORK]' >&2
    exit 64
fi
D=$(dirname -- "$(realpath -e -- "$0")")
E=$(dirname -- "$D")
R=$(realpath -e -- "$1")
if [[ $# == 1 ]]; then
    exec env -i PATH="$PATH" LC_ALL="$LC_ALL" timeout --kill-after=5s 90s \
        /usr/bin/python3.12 -IB "$D/replay.py" "$R"
fi
dirs=()
for item in "${@:2:13}"; do
    dirs+=("$(realpath -e -- "$item")")
done
B=${dirs[0]}
T=${dirs[1]}
W=$(realpath -m -- "${15}")
for source in "$(dirname -- "$E")" "$R" "${dirs[@]}"; do
    case "$W/" in "$source/"*) echo 'Use a fresh private sibling work directory' >&2; exit 64;; esac
done
mkdir -m 700 -- "$W"
cd -- "$W"
mkdir home tmp trial-1 trial-2
ulimit -c 0
checked_python() {
    env -i PATH="$PATH" LC_ALL="$LC_ALL" HOME="$W/home" TMPDIR="$W/tmp" \
        timeout --kill-after=10s 900s /usr/bin/python3.12 -IB "$@"
}
checked_python "$D/replay.py" "$R"
checked_python "$E/hia_runtime_storage_codec/merge.py" "$R" "$B" "$T/pages" "$T/codec" \
    "$T/view" "$T/catalog" "$T/storage/events-1.jsonl" "$T/storage/events-2.jsonl" reviewed
diff -r -- reviewed "$T/storage/result"
# Reuse every preceding verifier in dependency order. No rerunning old native batches.
stages=(text_calls public_read state_links archive_profiles wire_projection
        numeric_projection segment_projection frame_chain record_chain layout_projection catalog_projection)
prior=("$R" "$B" "$T")
for k in "${!stages[@]}"; do
    name=${stages[k]}
    path=${dirs[k+2]}
    checked_python "$E/hia_runtime_$name/merge.py" "${prior[@]}" \
        "$path/events-1.jsonl" "$path/events-2.jsonl" "$name"
    diff -r -- "$name" "$path/result"
    prior+=("$path")
done
for j in 1 2; do
    checked_python "$D/replay.py" "$R" --work "$B" --scratch "$W/trial-$j" >"events-$j.jsonl"
done
cmp events-1.jsonl events-2.jsonl
checked_python "$D/merge.py" "${prior[@]}" events-1.jsonl events-2.jsonl result
sha256sum result/*
