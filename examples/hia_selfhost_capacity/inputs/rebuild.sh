#!/bin/bash
# Compose the selected native reader, checker and emitter. Replay all frozen MCP products.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh REQUESTS_BUILD ASSEMBLER_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$4"
root=$(realpath -e -- "$3")
cp -- "$1"/{base-compiler,base-wide,candidate,hia-verify-core,reader.hepta,whole.hepta,flow} "$4/"
for name in compiler wide; do
    cp -- "$1/second/$name" "$4/prior-$name"
    cp -- "$1/$name.hepta" "$4/prior-$name.hepta"
done
cp -- "$2"/{rename.hepta,whole.json} "$4/"
cp -- "$root"/experiments/hia_wide_direct/{selector.hepta,native.list} "$4/"
cp -- "$root/examples/hia_bootstrap/selfhost.hepta" "$root/formal/selected_u32_bias.core.hepta" "$4/"
cp -- "$here"/{entry.hia.inc,join.hepta,input.sha256} "$4/"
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
pin input.sha256 fafb28b41b6b47343a8e027bb17ee13e1d8c30b83b86b00b1074154431d59a19
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide prior-compiler prior-wide candidate hia-verify-core
emit ./base-wide join.hepta join
emit ./base-wide reader.hepta reader
emit ./base-compiler rename.hepta rename
chmod 500 reader join rename
{ printf s0; cat selector.hepta; } > request
emit ./rename request s0.inc 335326a1dc55efc605ae8e5da68430b69722a33c1d7033a8c12ddbe91d69f37f
for name in compiler wide; do
    emit ./join "prior-$name.hepta" "$name.inc"
    cat entry.hia.inc "$name.inc" s0.inc > "$name.hepta"
done
pin compiler.hepta 8995615e2653ec712c9b2cd9ee72d112a3536c4015a8da6c5db2dbdc81759077
pin wide.hepta 094e674c0cadce8c13730fe91fa5da344e66665df30fd65413f1ec2e4480f404
emit ./reader compiler.hepta compiler.json 91a1b2f569051ff180e37e41a9ddb40a7a82511412c2e56a76e27c2bbaac6fd6
emit ./reader wide.hepta wide.json 749daa94c6cabff8d2024b475f227f556081869bdda7ba6ac5cd54d4e4db1037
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
{ printf 'exports(add_with_cancelled_bias)\n'; cat selected_u32_bias.core.hepta; } > exported.core
check ./prior-compiler exported.core 2
emit ./second/compiler exported.core selected.o e55e548a5c5512e0e7f6027728ce90e63dff9f48a7f20b513311ad40b69f7db9
printf '{"schema":1}\n' > invalid.core
check ./second/compiler invalid.core 2

# Use the same tag, module bytes and expected machine hashes as the old selector chain.
# No generated MCP program is executed by this replay.
mkdir products
ordinary=0
bounded=0
while read -r name abi src flat elf; do
    file="$root/examples/hia_bootstrap/$name.hepta"
    pin "$file" "$src"
    if [[ $abi == HBR1 ]]; then
        f=F
        o=O
        ((bounded+=1))
        check ./second/compiler "$file" 2
        for tag in f o HBR1; do
            { printf %s "$tag"; cat "$file"; } > request
            check ./second/compiler request 2
        done
    else
        [[ $abi == ordinary ]]
        f=f
        o=o
        ((ordinary+=1))
    fi
    { printf %s "$f"; cat "$file"; } > request
    emit ./second/compiler request "products/$name.flat" "$flat"
    { printf %s "$o"; cat "$file"; } > request
    emit ./second/compiler request "products/$name.o" "$elf"
done < native.list
[[ $ordinary == 59 && $bounded == 3 ]]
sha256sum products/* > products.sha256
sha256sum compiler.hepta compiler.json wide.hepta wide.json selected.o products.sha256
sha256sum --check --strict --status input.sha256
