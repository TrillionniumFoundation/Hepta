#!/bin/bash
# Explicit capacity experiment. Combine the versioned CLI and composite pipeline in HIA.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 5 ]]; then
    echo 'Usage: bash rebuild.sh VERSIONS_BUILD COMPOSITE_CLI_BUILD PRIOR_CAPACITY FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$5"
root=$(realpath -e -- "$4")
cp -- "$1"/{base-compiler,base-wide,candidate,hia-verify-core,whole.hepta,whole.json,flow,selfhost.hepta,plans.list} "$5/"
for name in compiler wide; do
    cp -- "$1/$name.hepta" "$5/prior-$name.hepta"
    cp -- "$1/second/$name" "$5/prior-$name"
done
cp -- "$2"/{fold.hepta,aliases.list,providers.inc,decoder.inc,composite.hepta,composite.json,composite} "$5/"
cp -- "$2/entry.hia.inc" "$5/composite.entry.hia.inc"
cp -- "$2/plans.list" "$5/multi.list"
cp -- "$3"/advance/resize.hepta "$3"/borrowed/author.hepta "$5/"
cp -- "$here"/{entry.hia.inc,input.sha256} "$here"/{compiler,wide}.{len,hia.inc} "$5/"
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
pin input.sha256 7b0b32b428e2cb2894d0f44a7c5db91a772486e55096be8c2cc5675195c3fa4c
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide candidate hia-verify-core prior-compiler prior-wide composite
emit ./base-compiler resize.hepta resize
chmod 500 resize
head -c 2445 composite.entry.hia.inc | tail -c 2399 > composite.fn
for name in compiler wide; do
    mkdir "$name.out"
    dir="$name.out"
    if [[ $name == compiler ]]; then
        body=713631
        expected=b6eb15be2977086216db0e130c2723e48d0f3ed7562cf58d71015ad8a90d4eea
        folded=4f8ae91bc04560c2db3e9efc2bfad54903efa3420c4418414f1d9b713f92d33c
        partial=c5c10acc117fedd8a963e5bc7d523465da5b7fa698637ce36ab7258489156933
    else
        body=713717
        expected=af4786325fe0ffabb59e2216377d8bab3287652480d8de17c3db2d8b330717a2
        folded=02b74a4d129aee274ac4f0cab880fcd007ce26b0e2a06358309fe3751f8b671d
        partial=659d5c13ceeefc2c5402c3a03c233c5e84ec30e9d2d97f5bc2f6ea713e87b16e
    fi
    cat "$name.len" author.hepta > request
    emit ./resize request "$dir/editor.hepta"
    emit ./base-compiler "$dir/editor.hepta" "$dir/editor"
    chmod 500 "$dir/editor"
    head -c 586904 "prior-$name.hepta" > "$dir/prefix"
    tail -c +586905 "prior-$name.hepta" > "$dir/remainder"
    head -c "$body" "$dir/remainder" > "$dir/body"
    tail -c "+$((body+1))" "$dir/remainder" > "$dir/suffix"
    cat "$dir/body" fold.hepta composite.fn "$name.hia.inc" > request
    emit "./$dir/editor" request "$dir/bundle"
    head -c "$((body+12))" "$dir/bundle" > "$dir/expanded"
    tail -c "+$((body+13))" "$dir/bundle" > "$dir/extras"
    head -c 7859 "$dir/extras" > "$dir/fold.hepta"
    tail -c +7860 "$dir/extras" > "$dir/route.inc"
    pin "$dir/fold.hepta" "$folded"
    pin "$dir/route.inc" af29a257fc453479a741388c5707eea9e820991abe821d29924ab7deed5769ac
    cat "$dir"/{prefix,expanded,suffix} > "$dir/raised.hepta"
    pin "$dir/raised.hepta" "$expected"
    emit ./base-wide "$dir/fold.hepta" "$dir/fold"
    chmod 500 "$dir/fold"
    cat aliases.list "$dir/raised.hepta" > request
    emit "./$dir/fold" request "$dir/selected.hepta"
    { cat entry.hia.inc "$dir/route.inc"; tail -c +47 "$dir/selected.hepta"; } > "$dir/partial"
    pin "$dir/partial" "$partial"
    cat "$dir/partial" providers.inc decoder.inc > "$name.hepta"
    [[ $(grep -c '^fn ' "$name.hepta") == 928 ]]
done
{ head -n 1 entry.hia.inc; tail -c 228214 compiler.out/expanded; } > reader.hepta
pin reader.hepta 84549adc7bd1c014fa6804c3847b6028707ce31df3ba89f8465588e4111a14e9
emit ./base-wide reader.hepta reader
chmod 500 reader
emit ./prior-wide wide.out/raised.hepta boot
chmod 500 boot
emit ./boot wide.out/raised.hepta repeat
cmp boot repeat
mkdir seed
for name in compiler wide; do
    emit ./reader "$name.hepta" "$name.json"
    check ./hia-verify-core "$name.json" 3
    check ./candidate "$name.json" 0
    emit ./boot "$name.hepta" "seed/$name"
    chmod 500 "seed/$name"
done
sha256sum boot seed/{compiler,wide}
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
for ext in hepta json; do
    emit ./second/compiler "whole.$ext" "second/flow.from-$ext"
    cmp flow "second/flow.from-$ext"
    emit ./second/compiler "composite.$ext" "second/composite.from-$ext"
    cmp composite "second/composite.from-$ext"
done
emit ./second/compiler selfhost.hepta second/B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
mkdir historical results
index=0
while read -r name source prefix assembly image; do
    ((index+=1))
    cp -- "$root/$name" "historical/$index.raw"
    pin "historical/$index.raw" "$source"
    check ./second/compiler "historical/$index.raw" 2
    {
        printf 'upgrade-v6\n'
        if [[ $prefix != - ]]; then printf '%s\n' "$prefix"; fi
        cat "historical/$index.raw"
    } > "historical/$index.wire"
    emit ./prior-compiler "historical/$index.wire" "historical/$index.reference" "$image"
    emit ./second/compiler "historical/$index.wire" "historical/$index.o" "$image"
    cmp "historical/$index.reference" "historical/$index.o"
done < plans.list
[[ $index == 9 ]]
index=0
while read -r name source tape function_json core_json assembly image; do
    ((index+=1))
    cp -- "$root/$name" "results/$index.raw"
    pin "results/$index.raw" "$source"
    { printf 'composite\n'; cat "results/$index.raw"; } > "results/$index.wire"
    emit ./composite "results/$index.raw" "results/$index.reference" "$image"
    emit ./second/compiler "results/$index.wire" "results/$index.o" "$image"
    cmp "results/$index.reference" "results/$index.o"
done < multi.list
[[ $index == 5 ]]
printf 'composite\n' > empty
check ./second/compiler empty 2
sha256sum --check --strict --status input.sha256
sha256sum historical/*.o > history.sha256
sha256sum results/*.o > products.sha256
pin history.sha256 14c1c7ea2344fc6ab2e68a8623d8ca9fb3f15de40d1a80316d7e634cebef5be2
pin products.sha256 19a50026a36fb9996a49d6fe6ec33a6022a4506ce611800bc6220de829b06bc5
sha256sum compiler.hepta compiler.json wide.hepta wide.json second/{compiler,wide}
wc -c compiler.hepta compiler.json wide.hepta wide.json second/{compiler,wide}
