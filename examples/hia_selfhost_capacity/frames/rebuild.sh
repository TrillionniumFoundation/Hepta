#!/bin/bash
# Join two checked HIA function renderer frames.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh DECLARATIONS_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$3"
root=$(realpath -e -- "$2")
cp -- "$1"/{base-compiler,base-wide,candidate,hia-verify-core,reader.hepta,selfhost.hepta,resize.hepta,author.hepta,decoder.inc,multi.list} "$3/"
for name in compiler wide; do
    cp -- "$1/$name.hepta" "$3/prior-$name.hepta"
    cp -- "$1/second/$name" "$3/prior-$name"
done
cp -- "$here"/{stream.len,stream.hia.inc,finish.hia.inc,input.sha256} "$3/"
cp -- "$1/controller" "$3/parent.inc"
tail -c 39569 "$3/prior-compiler.hepta" > "$3/origins.hia.inc"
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
pin input.sha256 48da9e7b1d3f6d47de215b5f5bb421aa64f3678e36c7666c128f4ab766163a87
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide candidate hia-verify-core prior-compiler prior-wide
emit ./base-compiler resize.hepta resize
emit ./base-wide reader.hepta reader
chmod 500 resize reader
cat stream.len author.hepta > request
emit ./resize request editor.hepta
emit ./base-compiler editor.hepta editor
chmod 500 editor
cat parent.inc decoder.inc > original
cat original stream.hia.inc > request
emit ./editor request combined
pin combined f01fd7043321bafefb86172c06e08b1bc3627f056260c7bf87d2a682c51d54cb
head -c 201721 combined > controller
tail -c +201722 combined > checked-decoder
mkdir seed
for name in compiler wide; do
    if [[ $name == compiler ]]; then at=1668636; else at=1668722; fi
    tail -c "+$((at+1))" "prior-$name.hepta" > previous
    head -c 201909 previous > before
    cmp before parent.inc
    tail -c +201910 previous > modules
    tail -c +1359845 modules > suffix
    cat decoder.inc origins.hia.inc > expected
    cmp suffix expected
    {
        head -c "$at" "prior-$name.hepta"
        cat controller
        head -c 1359844 modules
        cat checked-decoder origins.hia.inc finish.hia.inc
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
