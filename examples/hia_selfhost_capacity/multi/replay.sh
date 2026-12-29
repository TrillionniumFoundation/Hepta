#!/bin/bash
# Replay frozen examples without a hosted language runtime.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash replay.sh MULTI_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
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
pin plans.list b1b67bdeec4b2ea5685c5c1c61932d16cdbcd120af71b22c5097c5f69d438173
pin flow f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8
pin unpack 0dc195597a4b6a1cf289cc0de13526f9210d55249938a9362b7ba71fe62bedea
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
    emit ./unpack request "$stem.core.json" "$json"
    emit ./render "$stem.core.json" "$stem.hepta" "$asm"
    emit ./borrowed "$stem.hepta" "$stem.o" "$obj"
    sha256sum "$stem.o"
done < plans.list
