#!/bin/bash
# Seed with the checked Core compiler. Both successor generations take complete HIA source.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh CHECKED_BUILD WHOLE_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$4"
cp -- "$1"/{emitter,resize.hepta,author.hepta,rename.hepta,candidate,hia-verify-core,parse} "$4/"
for name in compiler wide; do
    cp -- "$1/second/$name" "$4/core-$name"
    cp -- "$1/$name.hepta" "$4/core-$name.hepta"
    cp -- "$1/$name.json" "$4/core-$name.json"
done
cp -- "$2"/{whole.hepta,flow} "$4/"
cp -- "$3"/examples/hia_bootstrap/{assembly_core_frontend,selfhost}.hepta "$4/"
cp -- "$here"/{entry.hia.inc,input.sha256,frontend.len,frontend.hia.inc} "$4/"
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
pin input.sha256 df21c9fe2889d2d535be052f5b5615c66a1aaf0414aba4fafb14ff97f639386b
sha256sum --check --strict --status input.sha256
pin emitter 4cbe4f9fcad3c9b5156622e170a05a5aae1ab70fb63a2bac77d3d443975590ad
pin parse ccffbb8013a829b0bfe30b1e4f93c63460248fcc89f6ab228a05b5504b49ae9c
pin candidate a3d4dcfcb67b22d43cfa59fe2c2ce41d37487dc1f6d00d4e677642d57554e84c
pin hia-verify-core 1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b
pin core-compiler 771a407c6c4a4cf232552c7f98d6d7f07bdee65bbcfb7d8a4560fe8bb2a98fc8
pin core-wide 54febb609ebd03efa6bbb5bef8f842a455d0dc79726e5f1f65b9bcbe75a01d0d
pin whole.hepta 84c38469df2dcffc328707aa6f1b05633f35c04bf1727e47ed8cd853a339aff3
pin flow f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8
chmod 500 emitter parse hia-verify-core candidate core-compiler core-wide
emit ./emitter resize.hepta resize
emit ./emitter rename.hepta rename
chmod 500 resize rename
cat frontend.len author.hepta > request
emit ./resize request frontend.author.hepta
emit ./emitter frontend.author.hepta frontend.author
chmod 500 frontend.author
cat assembly_core_frontend.hepta frontend.hia.inc > request
emit ./frontend.author request frontend.hepta b8bcfb6fcfcb07da3cc6e950fb16b7b2493bce38a843939f06c752fccae9d3b7
{ printf p0; cat frontend.hepta; } > request
emit ./rename request p0.inc 0c824f5f1cd4c33ee2996e65d6dced7e6c3f1f00854eae16c9961efb204f5ae3
# Only a seed reader. It is never the admission authority or a successor dependency.
{ head -n1 entry.hia.inc; tail -n +2 frontend.hepta; } > reader.hepta
pin reader.hepta fbdf705b345188d100d94b406633d9e4cae42af1d0c3dc76ebc67d20e1b7558d
emit ./parse reader.hepta reader.json f8378d04f326892041ebf6f4feaf05f866b70f75cac955e5d56316e82e131fac
check ./hia-verify-core reader.json 0
emit ./core-wide reader.json reader
chmod 500 reader
for name in compiler wide; do
    { cat entry.hia.inc; tail -n +2 "core-$name.hepta"; cat p0.inc; } > "$name.hepta"
done
pin compiler.hepta e8aca9ed150a2e53437e0468191de86fe04d2f7573336f221e8b788b09c63d66
pin wide.hepta cd50194384d9d7457978ad83699ba6b3cfdf7345f3ceea49a7f4f020823bb149
emit ./reader compiler.hepta compiler.json 1e44aee37d03de793d496142dff7b2801b67d0db66c58bf6bb2d00fe40fb4b69
emit ./reader wide.hepta wide.json c40af3f630f127732da88f1c0d015ddd5c99340d38f950f0304b3c39c2ed4a3c
emit ./reader whole.hepta whole.json
check ./parse whole.hepta 3
check ./hia-verify-core whole.json 3
check ./candidate whole.json 0
emit ./core-compiler whole.json via-core
cmp via-core flow
mkdir seed
for name in compiler wide; do
    check ./parse "$name.hepta" 3
    check ./hia-verify-core "$name.json" 3
    check ./candidate "$name.json" 0
    emit ./reader "core-$name.hepta" replay.json
    cmp replay.json "core-$name.json"
    emit ./core-wide "$name.json" "seed/$name"
    chmod 500 "seed/$name"
done
sha256sum seed/{compiler,wide} whole.json
last=seed
for stage in first second; do
    mkdir "$stage"
    for name in compiler wide; do
        emit "./$last/wide" "$name.hepta" "$stage/$name"
        cmp "seed/$name" "$stage/$name"
        chmod 500 "$stage/$name"
    done
    emit "./$stage/compiler" whole.hepta "$stage/flow"
    cmp flow "$stage/flow"
    sha256sum "$stage"/{compiler,wide,flow}
    last=$stage
done
for name in compiler wide; do
    emit ./second/wide "core-$name.hepta" "second/core-$name"
    cmp "core-$name" "second/core-$name"
    emit "./second/$name" selfhost.hepta "second/$name.flat" b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
done
emit ./second/wide reader.hepta second/reader
cmp reader second/reader
head -n -1 compiler.hepta > incomplete.hepta
{ cat compiler.hepta; tail -n +2 reader.hepta; tail -n +2 reader.hepta; } > duplicate.hepta
emit ./reader duplicate.hepta duplicate.json
check ./candidate duplicate.json 2
for tool in seed/compiler second/compiler second/wide; do
    check "./$tool" entry.hia.inc 2
    check "./$tool" incomplete.hepta 2
    check "./$tool" duplicate.hepta 2
done
sha256sum compiler.hepta compiler.json wide.hepta wide.json
sha256sum --check --strict --status input.sha256
