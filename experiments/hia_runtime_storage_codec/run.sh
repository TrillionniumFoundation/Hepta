#!/bin/bash
# Only for the pinned, completed Linux replay directory and its original checkouts.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
if [[ $# != 7 ]]; then
    echo 'usage: bash run.sh RUNTIME LINUX_REPLAY TEXT_PAGES ROW_CODEC RECORD_VIEW CATALOG NEW_WORK' >&2
    exit 64
fi
D=$(dirname -- "$(realpath -e -- "$0")")
R=$(realpath -e -- "$1")
W=$(realpath -e -- "$2")
P=$(realpath -e -- "$3")
C=$(realpath -e -- "$4")
V=$(realpath -e -- "$5")
A=$(realpath -e -- "$6")
T=$(realpath -m -- "$7")
mkdir -m 700 -- "$T"
cd -- "$T"
mkdir home tmp trial-1 trial-2
ulimit -c 0
checked_python() {
    env -i PATH="$PATH" LC_ALL="$LC_ALL" HOME="$T/home" TMPDIR="$T/tmp" \
        timeout --kill-after=10s 480s /usr/bin/python3.12 -IB "$@"
}
checked_python "$D/record_replay.py"
for j in 1 2; do
    checked_python "$D/record_replay.py" --work "$W" --scratch "$T/trial-$j" >"events-$j.jsonl"
done
cmp events-1.jsonl events-2.jsonl
checked_python "$D/merge.py" "$R" "$W" "$P" "$C" "$V" "$A" events-1.jsonl events-2.jsonl result
sha256sum result/*
