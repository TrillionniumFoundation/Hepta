#!/bin/bash
# Replay frozen examples without a hosted language runtime.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash replay.sh LOWER_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cp -- "$1"/{flow,unpack,render,borrowed} "$here/plans.list" "$3/"
cd -- "$3"
pin() {
    local sum
    sum=$(sha256sum < "$1")
    [[ $2 == "${sum%% *}" ]] || { echo "unexpected $1" >&2; exit 1; }
}
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$3" "$4"
}
pin plans.list c2f6291c5c640a39a7fa44a1008be7e86e4741a2f030381b4fe4e33567592999
pin flow ecb21bfb0c30faf783a2461358b7bbefe3026b68529eac49fee9633ad18d6083
pin unpack ea4500fe948bbaae03d1e4238fd3290d6f61df43e31609795d991e9ad328a1e0
pin render fa9af76760a8eed8638e55b79b7dbc526bfe4333470e8389ac722d7a7004ff6e
pin borrowed a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
chmod 500 flow unpack render borrowed
while read -r file source tape fn json asm obj; do
    stem=$(basename "$file" .hepta)
    cp -- "$root/$file" "$stem.input"
    pin "$stem.input" "$source"
    emit ./flow "$stem.input" "$stem.bin" "$tape"
    { printf F; cat "$stem.bin"; } > request
    emit ./unpack request "$stem.function.json" "$fn"
    { printf P; cat "$stem.bin"; } > request
    if [[ $json == - ]]; then
        code=0
        timeout -k 2 30 env -i PATH= ./unpack < request > refused 2> diagnostic || code=$?
        [[ $code == 2 && ! -s refused && ! -s diagnostic && $obj == - && $asm == - ]]
        sha256sum "$stem.function.json"
    else
        emit ./unpack request "$stem.core.json" "$json"
        emit ./render "$stem.core.json" "$stem.hepta" "$asm"
        emit ./borrowed "$stem.hepta" "$stem.o" "$obj"
        sha256sum "$stem.o"
    fi
done < plans.list
