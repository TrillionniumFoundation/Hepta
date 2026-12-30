#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Optional diagnostic. Use only with a trusted source tree and build.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if (( $# != 3 )); then
    echo "usage: replay.sh HEPTA COLD_WORK FRESH_DIR" >&2
    exit 64
fi
H=$(realpath -e -- "$1")
C=$(realpath -e -- "$2")
W=$(realpath -m -- "$3")
mkdir -m 700 -- "$W"
D=$(dirname "$(realpath -e -- "$0")")
EXP="$H/experiments"
N="$EXP/hia_complete_nominal"
B="$C/hia-linux-x86_64/hia-self"
export TMPDIR="$W"
test "$(sha256sum <"$B" | cut -d' ' -f1)" = e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9
test "$(sha256sum <"$N/batch.py" | cut -d' ' -f1)" = d1221d938e052f1f4a4839f2b892c7889fd50fd2f1333008236ea5351cb83b72
sed 's/801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e/e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9/' "$N/batch.py" > "$W/batch.py"
python3.12 -IB "$W/batch.py" --root "$H" --allocator "$EXP/hia_x64_allocator" \
    --shorten "$EXP/hia_v2_corpus/replay.py" --inventory "$EXP/hia_x64_additional/products.json" \
    --tool "$B" --ledger "$N/native-pairs.jsonl" --jobs 3 > "$W/batch.json"
cmp "$D/batch.json" "$W/batch.json"
python3.12 -IB "$D/cross.py" --branch "$H" --root "$H" --assembler "$C/cold/hia-self" \
    --base "$C/nominal/g3/hia-complete" --latest "$B" > "$W/additional.json"
cmp "$D/additional.json" "$W/additional.json"
sha256sum "$W"/{batch,additional}.json
