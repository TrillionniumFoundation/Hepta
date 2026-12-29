#!/bin/bash
# Check original historical Core before rendering. Recheck the target v6 module before emission.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh INPUTS_BUILD PRIOR_CAPACITY FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$4"
root=$(realpath -e -- "$3")
cp -- "$1"/{base-compiler,base-wide,candidate,hia-verify-core,reader.hepta,whole.hepta,whole.json,flow} "$4/"
for name in compiler wide; do
    cp -- "$1/second/$name" "$4/prior-$name"
    cp -- "$1/$name.hepta" "$4/prior-$name.hepta"
done
cp -- "$1"/{rename.hepta,selfhost.hepta,selected_u32_bias.core.hepta} "$4/"
cp -- "$2"/historical/{author.hepta,gate.hia.inc,profile.hia.inc,versions.hia.inc,plans.list} "$4/"
cp -- "$2/primitive/entry.hia.inc" "$4/primitive.entry.hia.inc"
cp -- "$root/examples/hia_bootstrap/assembly_renderer.hepta" "$4/"
cp -- "$here"/{entry.hia.inc,rebind.hepta,input.sha256} "$4/"
cd -- "$4"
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
pin input.sha256 66497000d4caf75fe0c0db400c51d2a357e12c46ff77ad0c67a9c7f956e48503
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide prior-compiler prior-wide candidate hia-verify-core
emit ./base-wide reader.hepta reader
emit ./prior-compiler rename.hepta rename
emit ./prior-compiler rebind.hepta rebind
emit ./prior-compiler author.hepta author dc5b186eef447d6c7805f92140e916b97bf017c43acac56cd1ca0288277df38d
chmod 500 reader rename rebind author
{ cat primitive.entry.hia.inc; tail -n +2 assembly_renderer.hepta; } > render.hepta
pin render.hepta 8c06a14c5316a537676fc1fb25c182789959bbde055c565d5bc3bbbc0ead6366
cat render.hepta gate.hia.inc > request
emit ./author request upgraded.inc a1b6eb47fa5dbcc28cd4b360fd24cb8ed4c9d3094c5e2a0786198e47fa763ca8
cat upgraded.inc profile.hia.inc versions.hia.inc > upgrade.hepta
pin upgrade.hepta 7bdd1e05c3a7e1415e5363dc39fb120ce7a0bd8b2cb3020bdf79c3f5e7717ab7
emit ./prior-compiler upgrade.hepta upgrade 2bb13caa451bd91b4568a42aadbf0155ec115278e32f5ff419725da6e055ba5c
chmod 500 upgrade

# Keep render, f0 and the three historical helpers. Call the integrated renderer's
# remaining functions with their original 1 MiB output slice.
{ head -c 9065 upgrade.hepta; tail -c +166414 upgrade.hepta; } > subset.hepta
pin subset.hepta 94b005fe6c0d8089d6eabe083a6e1c1938892125dbc1e79489b34758330a6692
{ printf r0; cat subset.hepta; } > request
emit ./rename request rebased.inc bc9bf2eeedf2e3bd9701235dae2804273b549f5183424b8764568ca78c9a9ca9
emit ./rebind rebased.inc h0.inc 3913b9342a0d6df6b0305670103b46fc831f284dba88ebe859c9891705b3ee9d
for name in compiler wide; do
    { cat entry.hia.inc; tail -n +2 "prior-$name.hepta"; cat h0.inc; } > "$name.hepta"
done
pin compiler.hepta 127e07f4535918043d1e147e9d18d08dd646ff4f5387a797a53f75b4914b7702
pin wide.hepta 1040f2a94b4f1dc9ef85cd1dce6456545656f229377cfa9fee02a23e6d69e973
emit ./reader compiler.hepta compiler.json daacf776353497b12dc6294a9fdbecfae0ac99bd9053c1f987b14ad6e7a93c32
emit ./reader wide.hepta wide.json 3b3d24e2dda20d94dc74fcb24107aebb4e14d1938fc94a0538374dc5ab04871a
mkdir seed
for name in compiler wide; do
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
    for ext in hepta json; do
        emit "./$stage/compiler" "whole.$ext" "$stage/flow.from-$ext"
        cmp flow "$stage/flow.from-$ext"
    done
    sha256sum "$stage"/{compiler,wide,flow.from-hepta,flow.from-json}
    last=$stage
done
for name in compiler wide; do
    emit ./second/wide "prior-$name.hepta" "second/prior-$name"
    cmp "prior-$name" "second/prior-$name"
done
emit ./second/compiler selfhost.hepta second/B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
index=0
mkdir historical
while read -r name src prefix asm image; do
    ((index+=1))
    cp -- "$root/$name" "historical/$index.raw"
    pin "historical/$index.raw" "$src"
    check ./prior-compiler "historical/$index.raw" 2
    check ./second/compiler "historical/$index.raw" 2
    emit ./upgrade "historical/$index.raw" "historical/$index.hepta" "$asm"
    {
        if [[ $prefix != - ]]; then printf '%s\n' "$prefix"; fi
        cat "historical/$index.hepta"
    } > request
    emit ./prior-compiler request "historical/$index.reference" "$image"
    {
        printf 'upgrade-v6\n'
        if [[ $prefix != - ]]; then printf '%s\n' "$prefix"; fi
        cat "historical/$index.raw"
    } > "historical/$index.wire"
    # An unknown prefix takes the old assembly path. Its line checks precede
    # header parsing. The ninth frozen request has a 143935-byte JSON line.
    previous=2
    if [[ $name == tests/fixtures/hia_payload_bound/legacy_core.core.hepta ]]; then
        [[ $(wc -L < "historical/$index.wire") == 143935 ]]
        previous=3
    fi
    check ./prior-compiler "historical/$index.wire" "$previous"
    emit ./second/compiler "historical/$index.wire" "historical/$index.o" "$image"
    cmp "historical/$index.reference" "historical/$index.o"
done < plans.list
[[ $index == 9 ]]
{ printf 'upgrade-v6\nexports(add_with_cancelled_bias)\n'; cat selected_u32_bias.core.hepta; } > current
check ./second/compiler current 2
sha256sum historical/*.o > products.sha256
sha256sum compiler.hepta compiler.json wide.hepta wide.json products.sha256
sha256sum --check --strict --status input.sha256
