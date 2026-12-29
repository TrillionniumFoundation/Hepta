#!/bin/bash
# Bind nominal declaration replies to their native type session.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh ORIGINS_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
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
cp -- "$here"/{declarations.len,declarations.hia.inc,probe.hia.inc,view.v4.fixture,caller.v4.fixture,definition.v3.fixture,input.sha256} "$3/"
cp -- "$1/controller" "$3/original"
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
pin input.sha256 6828f1af06a268949cce8f0868d66268b3747302c944d5684e3d0851eb40b25e
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide candidate hia-verify-core prior-compiler prior-wide
emit ./base-compiler resize.hepta resize
emit ./base-wide reader.hepta reader
chmod 500 resize reader
cat declarations.len author.hepta > request
emit ./resize request editor.hepta
emit ./base-compiler editor.hepta editor
chmod 500 editor
pin original 3d2140de89bfd2c42e51d3fb2a97cb7e3e1ae12af7a625e8efcdd4a87b306346
cat original declarations.hia.inc > request
emit ./editor request controller
pin controller 6d39c62b1bdd64bf90ae17f632a3f6cc08d972fd118b6034951e7ff7ddc3ff50
mkdir seed
for name in compiler wide; do
    if [[ $name == compiler ]]; then at=1668636; else at=1668722; fi
    tail -c "+$((at+1))" "prior-$name.hepta" > previous
    head -c 198628 previous > before
    cmp before original
    {
        head -c "$at" "prior-$name.hepta"
        cat controller
        tail -c +198629 previous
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
emit ./prior-compiler view.request prior-view.json
check ./prior-compiler view.object 2
emit ./second/compiler view.request view.json
check ./hia-verify-core view.json 0
check ./prior-compiler view.json 2
check ./second/compiler view.json 2
check ./second/compiler view.object 2
{ printf 'elaborate\n'; cat caller.v4.fixture; } > caller.request
{ printf 'composite\n'; cat caller.v4.fixture; } > caller.object
emit ./prior-compiler caller.request prior-caller.json
emit ./prior-compiler caller.object prior-caller.o
emit ./second/compiler caller.request caller.json
check ./hia-verify-core caller.json 0
emit ./prior-compiler caller.json caller.reference
emit ./second/compiler caller.object caller.o
cmp caller.reference caller.o
sha256sum view.v4.fixture view.json caller.v4.fixture caller.json caller.o
cmp prior-view.json view.json
cmp prior-caller.json caller.json
cmp prior-caller.o caller.o
pin caller.o e304b4e2ce2ea8f47f06c23fa2badb0d605ebeb109f52f932ab91a1e813c8fd4
{ printf 'elaborate\n'; cat definition.v3.fixture; } > definition.request
{ printf 'composite\n'; cat definition.v3.fixture; } > definition.object
check ./prior-compiler definition.request 2
check ./prior-compiler definition.object 2
emit ./second/compiler definition.request definition.json
check ./hia-verify-core definition.json 0
emit ./prior-compiler definition.json definition.reference
emit ./second/compiler definition.object definition.o
cmp definition.reference definition.o
{ head -n 1 compiler.hepta; cat probe.hia.inc; tail -n +2 compiler.hepta; } > probe.hepta
emit ./second/wide probe.hepta probe
chmod 500 probe
printf '%s' '{"op":"init","definitions":[],"recursive_chain":true,"partial_records":true}' > empty.types
emit ./probe empty.types result
[[ $(wc -c < result) == 145 ]]
sha256sum definition.json definition.o probe.hepta probe
