#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# H ROOT_OF_RUNTIME COLD_BUILD HIA_DUAL RUNTIME_ROWS NEW_DIRECTORY
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 6 ]] || exit 64
H=$(realpath -e -- "$1")
R=$(realpath -e -- "$2")
C=$(realpath -e -- "$3")
B=$(realpath -e -- "$4")
L=$(realpath -e -- "$5")
mkdir -m 700 -- "$6"
W=$(realpath -e -- "$6")
export TMPDIR="$W"
E=$H/experiments
N=$E/hia_complete_nominal
D=$E/hia_dispatch_release
old=157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e
new=3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f
check() {
    local got
    got=$(sha256sum <"$1")
    [[ ${got%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
check "$B" "$new"
check "$D/replay.py" 7aaa90d5ccebfe80a9e1ff3dc67344ecd529428ce91e27d28631624eb04c8163
check "$D/cross.py" 353a5adb0591e74792c3cba138e7daf7f7dafebb9f306db184fd4286057f0fed
check "$N/batch.py" d1221d938e052f1f4a4839f2b892c7889fd50fd2f1333008236ea5351cb83b72
# Replace only the identity of the candidate command in private test copies.
sed "s/^NEW = \"$old\"$/NEW = \"$new\"/" "$D/replay.py" >"$W/replay.py"
sed "s/^LATEST=\"$old\"$/LATEST=\"$new\"/" "$D/cross.py" >"$W/cross.py"
sed "s/^APP = '801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e'$/APP = '$new'/" "$N/batch.py" >"$W/batch.py"
python3.12 -IB "$W/batch.py" --root "$H" --allocator "$E/hia_x64_allocator" \
    --shorten "$E/hia_v2_corpus/replay.py" --inventory "$E/hia_x64_additional/products.json" \
    --tool "$B" --ledger "$N/native-pairs.jsonl" --jobs 3 >"$W/batch.json"
sed "s/\"executable_sha256\": \"$old\"/\"executable_sha256\": \"$new\"/" "$D/batch.json" | cmp - "$W/batch.json"
python3.12 -IB "$W/cross.py" --branch "$H" --root "$H" --assembler "$C/cold/cold/hia-self" \
    --base "$C/cold/nominal/g3/hia-complete" --latest "$B" >"$W/additional.json"
sed "s/\"latest\": \"$old\"/\"latest\": \"$new\"/" "$D/additional.json" | cmp - "$W/additional.json"
python3.12 -IB "$W/replay.py" "$H" "$R" "$B" "$L" >"$W/runtime.json"
cmp "$D/runtime.json" "$W/runtime.json"
(cd "$W";sha256sum batch.json additional.json runtime.json)
