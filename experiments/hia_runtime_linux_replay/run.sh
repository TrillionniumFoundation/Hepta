#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Two trusted checkouts. The work directory must be new, private and executable.
set -euo pipefail
umask 077
export LC_ALL=C.UTF-8 PATH=/usr/bin:/bin
if [[ $# != 2 ]]; then
    echo "usage: bash run.sh TRUSTED_RUNTIME NEW_PRIVATE_WORK" >&2
    exit 64
fi
D=$(dirname -- "$(realpath -e -- "$0")")
E=$(dirname -- "$D")
H=$(dirname -- "$E")
R=$(realpath -e -- "$1")
W=$(realpath -m -- "$2")
for source in "$H" "$R"; do
    case "$W/" in "$source/"*) echo "work must be outside both checkouts" >&2; exit 64;; esac
done
[[ $(uname -sm) == 'Linux x86_64' && $(getconf PAGESIZE) == 4096 ]]
[[ -x /usr/bin/python3.12 ]]
mkdir -m 700 -- "$W"
cd "$W"
mkdir home tmp
export HOME="$W/home" TMPDIR="$W/tmp"
ulimit -c 0
# All subsequent child commands receive the minimal environment.
bounded() {
    local seconds="$1"
    shift
    env -i HOME="$HOME" TMPDIR="$TMPDIR" LC_ALL="$LC_ALL" PATH="$PATH" \
        timeout --kill-after=10s "$seconds" "$@"
}
py=(/usr/bin/python3.12 -IB)
bounded 15s "${py[@]}" -c 'from ctypes import CDLL; CDLL("libseccomp.so.2")'
bounded 30s "${py[@]}" "$D/preflight.py" "$R"
bounded 60s "${py[@]}" "$D/catalog.py" "$R" "$W/originals"

echo "Cold start and dispatch"
bounded 1100s /bin/bash "$E/hia_dispatch_release/build.sh" "$H" "$W/build"
cold="$W/build/cold"
compiler="$cold/nominal/g3/hia-complete"
dispatch="$W/build/hia-linux-x86_64/hia"
ledger="$W/ledger.jsonl"
echo "Reconstruct the full 791-path ledger"
bounded 1800s "${py[@]}" "$E/hia_runtime_corpus/replay.py" "$H" "$W/originals" "$cold" \
    --jobs 2 --ledger "$ledger" > corpus.json
cmp corpus.json "$E/hia_runtime_corpus/result.json"
sha256sum --check --strict <<'PINS'
801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e  build/cold/nominal/g3/hia-complete
157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e  build/hia-linux-x86_64/hia
ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a  ledger.jsonl
PINS

P="$E/hia_runtime_memory_packing"
port="$R/experiments/hia_arm64_portable_inputs/receipts.jsonl"
prior="$E/hia_runtime_large_catalog/remaining.jsonl"
support=(--root "$H" --runtime "$W/originals" --ledger "$ledger" --compiler "$compiler"
         --dispatch "$dispatch" --first "$E/hia_runtime_entries" --second "$E/hia_runtime_entry_batch"
         --base "$E/hia_runtime_business_examples")
echo "Replay 63 packing calls against the frozen native transcript"
mkdir packing
bounded 1120s "${py[@]}" "$P/compare.py" "${support[@]}" --scratch "$W/packing" \
    --portable "$port" --prior "$prior" > packing.jsonl
cmp packing.jsonl "$P/events.jsonl"
archive=(--portable "$port" --prior "$prior" --ledger "$ledger")
bounded 60s "${py[@]}" "$P/review.py" --records packing.jsonl "${archive[@]}" > packing-summary.json
cmp packing-summary.json "$P/summary.json"
bounded 90s "${py[@]}" "$P/test_memory.py" "${archive[@]}"
bounded 120s "${py[@]}" "$P/continue_ledger.py" --ledger "$ledger"

for pass in 1 2; do
    echo "146 projection, transition and control calls, pass $pass"
    mkdir "pass-$pass"
    bounded 1120s "${py[@]}" "$D/compare.py" --runtime "$W/originals" --ledger "$ledger" \
        --compiler "$compiler" --dispatch "$dispatch" --references "$R" \
        --scratch "$W/pass-$pass" > "events-$pass.jsonl"
done
cmp events-1.jsonl events-2.jsonl
bounded 120s "${py[@]}" "$D/review.py" --ledger "$ledger" --references "$R" \
    --records events-1.jsonl --repeat events-2.jsonl --destination result
sha256sum ledger.jsonl packing.jsonl result/*
echo "Verified the fixed Linux replay"
