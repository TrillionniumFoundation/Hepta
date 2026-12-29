#!/bin/bash
# One native image for bounded composite JSON through checked primitive Core to ELF64.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 5 ]]; then
    echo 'Usage: bash rebuild.sh INPUTS_BUILD FOLD_BUILD MULTI_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$5"
root=$(realpath -e -- "$4")
cp -- "$1/compiler.hepta" "$5/"
cp -- "$2"/{base-compiler,base-wide,candidate,hia-verify-core,reader.hepta,flow,fold.hepta,plans.list,compiler,selected.hepta,selected} "$5/"
cp -- "$3"/borrowed.out/{unpack.hepta,unpack} "$5/"
cp -- "$here"/{prepare.hepta,entry.hia.inc,aliases.list,input.sha256} "$5/"
cd -- "$5"
pin() {
    local digest
    digest=$(sha256sum < "$1")
    [[ "$2" == "${digest%% *}" ]] || { echo "Unexpected $1 $digest" >&2; exit 1; }
}
emit() {
    local code=0
    timeout -k 2 180 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic || code=$?
    [[ $code == 0 && -s $3 && ! -s diagnostic ]] || { echo "Unexpected $1 $2 to $3 status $code" >&2; exit 1; }
    if [[ $# == 4 ]]; then pin "$3" "$4"; fi
}
check() {
    local code=0
    timeout -k 2 180 env -i PATH= "$1" < "$2" > response 2> diagnostic || code=$?
    [[ $code == "$3" && ! -s response && ! -s diagnostic ]] || { echo "Unexpected $1 $2 status $code" >&2; exit 1; }
}
pin input.sha256 96e8938650a898fba6debd5719e7255ab990564c14255152b83dc0d2d41f8d85
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide candidate hia-verify-core compiler flow selected unpack
emit ./base-wide reader.hepta reader
emit ./base-wide prepare.hepta prepare
chmod 500 reader prepare
check ./prepare aliases.list 2
emit ./prepare fold.hepta specialize.hepta f29aef8f8d57a28d11f054c7068b7c3f7cfff19872da18a250740500a21efd3c
emit ./prepare compiler.hepta raw.inc 1339602b8a8101861ac24ce9d955c250f69511cdafd061f80fca761144ec7f36
emit ./prepare selected.hepta providers.inc
emit ./prepare unpack.hepta decoder.inc
emit ./base-wide specialize.hepta specialize
chmod 500 specialize
cat aliases.list raw.inc > request
check ./specialize raw.inc 2
emit ./specialize request chosen.inc 307e1bd8dd46e88e3302094281ae97b108e5b19b44f385484c18972b164ad1bd
cat entry.hia.inc providers.inc decoder.inc chosen.inc > composite.hepta
[[ $(grep -c '^fn ' composite.hepta) == 743 ]]
emit ./reader composite.hepta composite.json
check ./candidate composite.json 0
check ./hia-verify-core composite.json 3
emit ./base-compiler composite.hepta reference
emit ./compiler composite.hepta composite
emit ./compiler composite.json replay
cmp composite reference
cmp composite replay
chmod 500 composite
mkdir results
index=0
while read -r name src tape function_json core_json assembly product; do
    ((index+=1))
    cp -- "$root/$name" "results/$index.raw"
    pin "results/$index.raw" "$src"
    emit ./flow "results/$index.raw" "results/$index.before" "$tape"
    emit ./selected "results/$index.raw" "results/$index.after" "$tape"
    cmp "results/$index.before" "results/$index.after"
    { printf P; cat "results/$index.after"; } > packet
    emit ./unpack packet "results/$index.json" "$core_json"
    emit ./compiler "results/$index.json" "results/$index.reference" "$product"
    emit ./composite "results/$index.raw" "results/$index.o" "$product"
    cmp "results/$index.reference" "results/$index.o"
done < plans.list
[[ $index == 5 ]]
sha256sum --check --strict --status input.sha256
sha256sum results/*.o > products.sha256
sha256sum prepare specialize providers.inc decoder.inc composite.hepta composite.json composite products.sha256
wc -c composite.hepta composite.json composite
