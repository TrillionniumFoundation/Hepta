#!/bin/bash
# Carry v4 return origins through the native composite pipeline.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh ELABORATE_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$3"
root=$(realpath -e -- "$2")
cp -- "$1"/{base-compiler,base-wide,candidate,hia-verify-core,reader.hepta,selfhost.hepta,resize.hepta,author.hepta,providers.inc,decoder.inc,multi.list} "$3/"
for name in compiler wide; do
    cp -- "$1/$name.hepta" "$3/prior-$name.hepta"
    cp -- "$1/second/$name" "$3/prior-$name"
done
cp -- "$here"/{protocol.len,protocol.hia.inc,origins.hia.inc,view.v4.fixture,caller.v4.fixture,input.sha256} "$3/"
cd -- "$3"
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
pin input.sha256 6ea9595d4b62da31566e5d7b3a2b22d7636da708afc6dd3713677f392e101784
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide candidate hia-verify-core prior-compiler prior-wide
emit ./base-compiler resize.hepta resize
emit ./base-wide reader.hepta reader
chmod 500 resize reader
cat protocol.len author.hepta > request
emit ./resize request editor.hepta
emit ./base-compiler editor.hepta editor
chmod 500 editor
head -c 198160 providers.inc > original
pin original 6e0233053306e7e387817674a7c7cdcdc775104ebe10b8c9da492cb874364179
cat original protocol.hia.inc > request
emit ./editor request controller
pin controller 3d2140de89bfd2c42e51d3fb2a97cb7e3e1ae12af7a625e8efcdd4a87b306346
mkdir seed
for name in compiler wide; do
    if [[ $name == compiler ]]; then at=1668636; else at=1668722; fi
    tail -c "+$((at+1))" "prior-$name.hepta" > previous
    head -c 198160 previous > before
    cmp before original
    {
        head -c "$at" "prior-$name.hepta"
        cat controller
        tail -c +198161 previous
        cat origins.hia.inc
    } > "$name.hepta"
    wc -c "$name.hepta"
    emit ./reader "$name.hepta" "$name.json"
    check ./hia-verify-core "$name.json" 3
    check ./candidate "$name.json" 0
    emit ./prior-wide "$name.hepta" "seed/$name"
    chmod 500 "seed/$name"
done
sha256sum seed/{compiler,wide} compiler.hepta compiler.json wide.hepta wide.json
last=seed
for stage in first second; do
    mkdir "$stage"
    for name in compiler wide; do
        for ext in hepta json; do
            emit "./$last/wide" "$name.$ext" "$stage/$name.from-$ext"
            cmp "seed/$name" "$stage/$name.from-$ext"
        done
        cp "$stage/$name.from-hepta" "$stage/$name"
        chmod 500 "$stage/$name"
    done
    last=$stage
done
for name in compiler wide; do
    emit ./second/wide "prior-$name.hepta" "second/prior-$name"
    cmp "prior-$name" "second/prior-$name"
done
emit ./second/compiler selfhost.hepta second/B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
mkdir results
index=0
while read -r name source tape first_function core assembly image; do
    ((index+=1))
    cp -- "$root/$name" "results/$index.raw"
    pin "results/$index.raw" "$source"
    { printf 'elaborate\n'; cat "results/$index.raw"; } > request
    emit ./second/compiler request "results/$index.json" "$core"
    check ./hia-verify-core "results/$index.json" 0
    emit ./prior-compiler "results/$index.json" "results/$index.reference" "$image"
    { printf 'composite\n'; cat "results/$index.raw"; } > request
    emit ./second/compiler request "results/$index.o" "$image"
    cmp "results/$index.reference" "results/$index.o"
done < multi.list
[[ $index == 5 ]]
printf 'elaborate\n' > empty
check ./second/compiler empty 2
sha256sum --check --strict --status input.sha256
sha256sum results/*.o > products.sha256
pin products.sha256 19a50026a36fb9996a49d6fe6ec33a6022a4506ce611800bc6220de829b06bc5
sha256sum compiler.hepta compiler.json wide.hepta wide.json second/{compiler,wide}
wc -c compiler.hepta compiler.json wide.hepta wide.json second/{compiler,wide}
{ printf 'elaborate\n'; cat view.v4.fixture; } > view.request
{ printf 'composite\n'; cat view.v4.fixture; } > view.object
check ./prior-compiler view.request 2
check ./prior-compiler view.object 2
emit ./second/compiler view.request view.json
check ./hia-verify-core view.json 0
check ./prior-compiler view.json 2
check ./second/compiler view.json 2
check ./second/compiler view.object 2
{ printf 'elaborate\n'; cat caller.v4.fixture; } > caller.request
{ printf 'composite\n'; cat caller.v4.fixture; } > caller.object
check ./prior-compiler caller.request 2
check ./prior-compiler caller.object 2
emit ./second/compiler caller.request caller.json
check ./hia-verify-core caller.json 0
emit ./prior-compiler caller.json caller.reference
emit ./second/compiler caller.object caller.o
cmp caller.reference caller.o
sha256sum view.v4.fixture view.json caller.v4.fixture caller.json caller.o
