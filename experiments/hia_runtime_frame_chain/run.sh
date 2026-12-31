#!/bin/bash
# Trusted checkouts and fresh private work only. No service or deployment.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
if [[ $# != 1 && $# != 11 ]]; then
    echo 'usage: bash run.sh RUNTIME [LINUX_REPLAY STORAGE_SUITE TEXT_CALLS PUBLIC_READ STATE ARCHIVE WIRE NUMERIC SEGMENT NEW_WORK]' >&2
    exit 64
fi
D=$(dirname -- "$(realpath -e -- "$0")")
E=$(dirname -- "$D")
R=$(realpath -e -- "$1")
if [[ $# == 1 ]]; then
    exec env -i PATH="$PATH" LC_ALL="$LC_ALL" timeout --kill-after=5s 90s \
        /usr/bin/python3.12 -IB "$D/replay.py" "$R"
fi
B=$(realpath -e -- "$2")
T=$(realpath -e -- "$3")
X=$(realpath -e -- "$4")
Y=$(realpath -e -- "$5")
S=$(realpath -e -- "$6")
A=$(realpath -e -- "$7")
Z=$(realpath -e -- "$8")
N=$(realpath -e -- "$9")
F=$(realpath -e -- "${10}")
W=$(realpath -m -- "${11}")
for source in "$(dirname -- "$E")" "$R" "$B" "$T" "$X" "$Y" "$S" "$A" "$Z" "$N" "$F"; do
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
checked_python "$E/hia_runtime_text_calls/merge.py" "$R" "$B" "$T" \
    "$X/events-1.jsonl" "$X/events-2.jsonl" prior
diff -r -- prior "$X/result"
checked_python "$E/hia_runtime_public_read/merge.py" "$R" "$B" "$T" "$X" \
    "$Y/events-1.jsonl" "$Y/events-2.jsonl" latest
diff -r -- latest "$Y/result"
checked_python "$E/hia_runtime_state_links/merge.py" "$R" "$B" "$T" "$X" "$Y" \
    "$S/events-1.jsonl" "$S/events-2.jsonl" state
diff -r -- state "$S/result"
checked_python "$E/hia_runtime_archive_profiles/merge.py" "$R" "$B" "$T" "$X" "$Y" "$S" \
    "$A/events-1.jsonl" "$A/events-2.jsonl" archive
diff -r -- archive "$A/result"
checked_python "$E/hia_runtime_wire_projection/merge.py" "$R" "$B" "$T" "$X" "$Y" "$S" "$A" \
    "$Z/events-1.jsonl" "$Z/events-2.jsonl" wire
diff -r -- wire "$Z/result"
checked_python "$E/hia_runtime_numeric_projection/merge.py" "$R" "$B" "$T" "$X" "$Y" "$S" "$A" "$Z" \
    "$N/events-1.jsonl" "$N/events-2.jsonl" numeric
diff -r -- numeric "$N/result"
checked_python "$E/hia_runtime_segment_projection/merge.py" "$R" "$B" "$T" "$X" "$Y" "$S" "$A" "$Z" "$N" \
    "$F/events-1.jsonl" "$F/events-2.jsonl" segment
diff -r -- segment "$F/result"
for j in 1 2; do
    checked_python "$D/replay.py" "$R" --work "$B" --scratch "$W/trial-$j" >"events-$j.jsonl"
done
cmp events-1.jsonl events-2.jsonl
checked_python "$D/merge.py" "$R" "$B" "$T" "$X" "$Y" "$S" "$A" "$Z" "$N" "$F" events-1.jsonl events-2.jsonl result
sha256sum result/*
