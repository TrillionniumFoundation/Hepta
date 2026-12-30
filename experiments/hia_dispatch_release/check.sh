#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Optional source replay on the recorded checkout. Does not run application outputs.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 ]] || { echo "usage: check.sh HEPTA COLD_BUILD NEW_DIRECTORY" >&2; exit 64; }
H=$(realpath -e -- "$1")
C=$(realpath -e -- "$2")
W=$(realpath -m -- "$3")
mkdir -m 700 -- "$W"
D=$(dirname "$(realpath -e -- "$0")")
EXP="$H/experiments"
N="$EXP/hia_complete_nominal"
B="$C/hia-linux-x86_64/hia"
export TMPDIR="$W"
test "$(sha256sum <"$B" | cut -d' ' -f1)" = 157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e
test "$(sha256sum <"$N/batch.py" | cut -d' ' -f1)" = d1221d938e052f1f4a4839f2b892c7889fd50fd2f1333008236ea5351cb83b72
sed 's/801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e/157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e/' "$N/batch.py" > "$W/batch.py"
python3.12 -IB "$W/batch.py" --root "$H" --allocator "$EXP/hia_x64_allocator" \
    --shorten "$EXP/hia_v2_corpus/replay.py" --inventory "$EXP/hia_x64_additional/products.json" \
    --tool "$B" --ledger "$N/native-pairs.jsonl" --jobs 3 > "$W/batch.json"
cmp "$D/batch.json" "$W/batch.json"
python3.12 -IB "$D/cross.py" --branch "$H" --root "$H" --assembler "$C/cold/cold/hia-self" \
    --base "$C/cold/nominal/g3/hia-complete" --latest "$B" > "$W/additional.json"
cmp "$D/additional.json" "$W/additional.json"
sha256sum "$W"/{batch,additional}.json
