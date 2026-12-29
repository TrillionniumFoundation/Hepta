#!/bin/bash
# Compare object emission and checked primitive JSON from the same composite pipeline.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh UNIFIED_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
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
cp -- "$here"/{policy.len,policy.hia.inc,input.sha256} "$3/"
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
pin input.sha256 1a60d4a4345b29509158ceb1e0f31f2c132d46f5b4804526d8dbea239bd893d5
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide candidate hia-verify-core prior-compiler prior-wide
emit ./base-compiler resize.hepta resize
emit ./base-wide reader.hepta reader
chmod 500 resize reader
cat policy.len author.hepta > request
emit ./resize request editor.hepta
emit ./base-compiler editor.hepta editor
chmod 500 editor
head -c 100000 prior-compiler.hepta > header
pin header e41dc2b22fcfb6c3f844570a044343cb0c20a998f290e03ec7a0cb16b379b61b
{ cat header; head -c 300000 providers.inc; cat policy.hia.inc; } > request
emit ./editor request bound
[[ $(wc -c < bound) == 401702 ]]
head -c 101703 bound > checked-header
pin checked-header 1118a487c5a340cbe6e17fdff7e75bd73ba5413ebf04b106bb482e6116e61b9d
{ tail -c +101704 bound; tail -c +300001 providers.inc; cat decoder.inc; } > checked-tail
cat providers.inc decoder.inc > parent-tail
mkdir seed
for name in compiler wide; do
    head -c 100000 "prior-$name.hepta" > before
    cmp before header
    tail -c 1594966 "prior-$name.hepta" > after
    cmp after parent-tail
    size=$(wc -c < "prior-$name.hepta")
    head -c "$((size-1594966))" "prior-$name.hepta" > partial
    { cat checked-header; tail -c +100001 partial; cat checked-tail; } > "$name.hepta"
    [[ $(wc -c < "$name.hepta") == "$((size+1702))" ]]
    emit ./reader "$name.hepta" "$name.json"
    check ./hia-verify-core "$name.json" 3
    check ./candidate "$name.json" 0
    emit ./prior-wide "$name.hepta" "seed/$name"
    chmod 500 "seed/$name"
done
sha256sum seed/{compiler,wide}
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
