#!/bin/bash
# Trusted checkouts and fresh private work only. No service or deployment.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
if [[ $# != 1 && $# != 4 ]]; then
    echo 'usage: bash run.sh RUNTIME [LINUX_REPLAY STORAGE_SUITE NEW_WORK]' >&2
    exit 64
fi
D=$(dirname -- "$(realpath -e -- "$0")")
E=$(dirname -- "$D")
R=$(realpath -e -- "$1")
if [[ $# == 1 ]]; then
    exec env -i PATH="$PATH" LC_ALL="$LC_ALL" timeout --kill-after=5s 90s \
        /usr/bin/python3.12 -IB "$D/contracts.py" "$R"
fi
B=$(realpath -e -- "$2")
T=$(realpath -e -- "$3")
W=$(realpath -m -- "$4")
for source in "$(dirname -- "$E")" "$R" "$B" "$T"; do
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
checked_python "$D/contracts.py" "$R"
checked_python "$E/hia_runtime_storage_codec/merge.py" "$R" "$B" "$T/pages" "$T/codec" \
    "$T/view" "$T/catalog" "$T/storage/events-1.jsonl" "$T/storage/events-2.jsonl" reviewed
diff -r -- reviewed "$T/storage/result"
for j in 1 2; do
    checked_python "$D/replay_abi.py" "$R" "$B" "$W/trial-$j" >"events-$j.jsonl"
done
cmp events-1.jsonl events-2.jsonl
checked_python "$D/review_abi.py" "$R" "$B" reviewed events-1.jsonl events-2.jsonl result
cmp result/remaining.jsonl "$T/storage/result/remaining.jsonl"
sha256sum result/*
