#!/bin/bash
# Require an accepted primitive program before any final assembly. No products are run.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 6 ]]; then
    echo 'Usage: bash guard.sh VERIFY_BUILD PRIMITIVE_BUILD HISTORICAL_BUILD MULTI_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$5")
mkdir -m 700 -- "$6"
out=$(realpath -e -- "$6")
mkdir "$out"/{programs,cores,checked}
cp -- "$1"/hia-verify-core "$4"/{flow,unpack} "$out/"
for role in primitive historical multi; do
    mkdir "$out/checked/$role"
    cp -- "$here/../$role"/{plans.list,replay.sh} "$out/checked/$role/"
done
cp -- "$here/../multi/all.sh" "$out/checked/multi/"
original=$(realpath -e -- "$2")
historical=$(realpath -e -- "$3")
multi=$(realpath -e -- "$4")
cd -- "$out"
pin() {
    local digest
    digest=$(sha256sum < "$1")
    [[ "$2" == "${digest%% *}" ]] || { echo "Unexpected $1" >&2; exit 1; }
}
admission() {
    local code=0
    timeout -k 2 45 env -i PATH= ./hia-verify-core < "$1" > response 2> diagnostic || code=$?
    [[ $code == "$2" && ! -s response && ! -s diagnostic ]] || { echo "Unexpected verifier result for $1" >&2; exit 1; }
}
pin hia-verify-core 1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b
pin flow f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8
pin unpack 0dc195597a4b6a1cf289cc0de13526f9210d55249938a9362b7ba71fe62bedea
pin checked/primitive/plans.list f06b718644c062df7770877a9e3d41938158053699aeea4790f0b57e199337e7
pin checked/historical/plans.list eb998497aed189e5bc456d1b73dbd1e23390808785d676972fe0534019fbc570
pin checked/multi/plans.list b1b67bdeec4b2ea5685c5c1c61932d16cdbcd120af71b22c5097c5f69d438173
pin checked/multi/all.sh c9afa3f89accb81912ac609e00a958dd547a1d11fb614b0c2eec9e44081678e3
chmod 500 hia-verify-core flow unpack
for role in primitive historical multi; do
    while read -r path source third fourth fifth rest; do
        file=programs/"$path"
        [[ ! -e "$file" ]]
        mkdir -p -- "$(dirname -- "$file")"
        cp -- "$root/$path" "$file"
        pin "$file" "$source"
        if [[ $role == multi ]]; then
            # Composite validation is a separate obligation. The primitive checker must refuse the input.
            admission "$file" 2
            stem=$(basename -- "$path" .hepta)
            timeout -k 2 30 env -i PATH= ./flow < "$file" > "cores/$stem.bin" 2> diagnostic
            [[ ! -s diagnostic ]]
            pin "cores/$stem.bin" "$third"
            { printf P; cat "cores/$stem.bin"; } > request
            timeout -k 2 30 env -i PATH= ./unpack < request > "cores/$stem.core.json" 2> diagnostic
            [[ ! -s diagnostic ]]
            pin "cores/$stem.core.json" "$fifth"
            admission "cores/$stem.core.json" 0
            printf '%s %s %s %s\n' "$role" "$path" "$source" "$fifth"
        else
            admission "$file" 0
            printf '%s %s %s %s\n' "$role" "$path" "$source" "$source"
        fi
    done < "checked/$role/plans.list"
done > admitted.list
{
    awk '{print "primitive", $1, $2, $2}' checked/primitive/plans.list
    awk '{print "historical", $1, $2, $2}' checked/historical/plans.list
    awk '{print "multi", $1, $2, $5}' checked/multi/plans.list
} | cmp - admitted.list
[[ $(wc -l < admitted.list) == 56 ]]
bash checked/multi/all.sh "$original" "$historical" "$multi" "$out/programs" "$out/replay"
for file in cores/*; do cmp "$file" "replay/multi/$(basename -- "$file")"; done
sha256sum admitted.list
