#!/bin/bash
# Compile all source authors with the checked assembler and replay the direct successor.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh ASSEMBLER_BUILD PRIOR_CAPACITY FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$4"
cp -- "$1"/{candidate,hia-verify-core,reader.hepta,whole.hepta,flow} "$4/"
for name in compiler wide; do
    cp -- "$1/second/$name" "$4/base-$name"
    cp -- "$1/$name.hepta" "$4/base-$name.hepta"
done
cp -- "$here"/{entry.hia.inc,route.hia.inc,join.hepta,input.sha256} "$4/"
mkdir -p -- "$4"/prior/{wide,shared,blocks,exports,legacy,normalize,borrowed}
cp -- "$2"/{author.hepta,expand.hia.inc} "$4/prior/"
cp -- "$2"/wide/{entry.hia.inc,restore.hepta} "$4/prior/wide/"
for dir in shared blocks exports legacy normalize borrowed; do
    cp -- "$2/$dir"/{author.hepta,*.hia.inc} "$4/prior/$dir/"
done
cp -- "$3"/examples/hia_bootstrap/{selfhost,assembly_v2_frontend,components}.hepta "$4/"
cp -- "$3/benchmarks/hia_source_scan/scan.hepta" "$4/"
cp -- "$3/benchmarks/hia_upstream_factorial/c_stb_div_floor-before.hepta" "$4/"
cp -- "$3/experiments/hia_wide_direct/bounded.hepta" "$4/"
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
pin input.sha256 a5c652844f1f1d3bd42d0fd1a5f57eb66decbeb7dad6ee95aaa5f1d3896f57f9
sha256sum --check --strict --status input.sha256
pin base-compiler 01d24f08efc0a1f1412f8bb12b343887fe66572e8dc426837cc1aae3e5dfa102
pin base-wide ece206cf786e22138b6fc3684724f8630e1d6cc3fc383a91c0cb1e308fbef6f2
pin base-compiler.hepta e8aca9ed150a2e53437e0468191de86fe04d2f7573336f221e8b788b09c63d66
pin base-wide.hepta cd50194384d9d7457978ad83699ba6b3cfdf7345f3ceea49a7f4f020823bb149
pin candidate a3d4dcfcb67b22d43cfa59fe2c2ce41d37487dc1f6d00d4e677642d57554e84c
pin hia-verify-core 1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b
pin whole.hepta 84c38469df2dcffc328707aa6f1b05633f35c04bf1727e47ed8cd853a339aff3
pin flow f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8
pin reader.hepta fbdf705b345188d100d94b406633d9e4cae42af1d0c3dc76ebc67d20e1b7558d
chmod 500 candidate hia-verify-core base-compiler base-wide
emit ./base-wide reader.hepta reader
emit ./base-wide join.hepta join
chmod 500 reader join

# Reuse the HIA author chain. Only source fragments are copied from that tree.
author() {
    emit ./base-compiler "$1" author
    chmod 500 author
    emit ./author request "$2" "$3"
    chmod 600 author
}
{ printf E; cat assembly_v2_frontend.hepta; } > request
author prior/author.hepta frontend.inc 38b97610931d6db7d6765896c564f2b8e90c4d9d2bcb710bd89faa2ad1aba832
cat bounded.hepta selfhost.hepta > request
author prior/wide/restore.hepta backend.inc a9796d726954295af7f5e68325c22e013777626daec4ad7af21b7843b7c70d1c
cat backend.inc prior/shared/{args,mode,type,root}.hia.inc > request
author prior/shared/author.hepta body.inc e96c2bf69b5a0371098f9c783d34ed820585ccea822fa8e72e801a728b18c1b4
cat prior/wide/entry.hia.inc prior/expand.hia.inc body.inc frontend.inc prior/shared/shared.hia.inc > shared.hepta
pin shared.hepta 69235bf309cffbf8e4ca186132e5952c150ae3401ad226de4732d87904faa4ac
cat shared.hepta prior/blocks/0*.hia.inc > request
author prior/blocks/author.hepta body.inc 6d64f6cc3f32010306305b0a3d3e0ea2e4d8e486e26aa01fd07021e281590bc2
cat body.inc prior/blocks/limits.hia.inc > blocks.hepta
pin blocks.hepta 299719ff3642fa3ecc0f403458dfaf190a533ef878fe29cc525ebc7fcc0d54ec
cat blocks.hepta prior/exports/0*.hia.inc > request
author prior/exports/author.hepta body.inc 1e75f95e010e4f7a948aa83fc68e26c9e44ee64a577decbeb940f61cec1afb6b
cat body.inc prior/exports/request.hia.inc > exports.hepta
pin exports.hepta e39535ae99bdf46edefcd4aeeab52fbb560f08bed6599ffe0fad6a3380681c02
cat exports.hepta prior/legacy/0*.hia.inc > request
author prior/legacy/author.hepta body.inc f1bc9b166c729cd73ded36f5e6d8271386a803735ed6ffd0f810254cb5ec1ec0
cat body.inc prior/legacy/schema.hia.inc > legacy.hepta
pin legacy.hepta 4e66b780a57fa19db25609f04877ae7020a6e9cb47d1283754943402c4678986
cat legacy.hepta prior/normalize/edits.hia.inc > request
author prior/normalize/author.hepta body.inc 4335db826f37bb35dd830b0d3f8814644adf1f67d16e1094c7d4cfcfe7e1fc6c
cat body.inc prior/normalize/tuples.hia.inc > tuples.hepta
pin tuples.hepta 49eb80463ae50b284a7da21207dbf2b030018f8532f2f6f63923a6abebd84e8c
cat tuples.hepta prior/borrowed/edits.hia.inc > request
author prior/borrowed/author.hepta body.inc 7efae197877e11351bbd5136dc2a82997405eb8430509e76eb691a7fc5ccb3c8
cat body.inc prior/borrowed/{admission,emit}.hia.inc > borrowed.hepta
pin borrowed.hepta 1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715
emit ./base-compiler borrowed.hepta borrowed a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
chmod 500 borrowed

# Keep both executables so that the existing ordinary CLI bytes remain testable.
for name in compiler wide; do
    cat "base-$name.hepta" route.hia.inc borrowed.hepta > request
    emit ./join request "$name.inc"
    cat entry.hia.inc "$name.inc" > "$name.hepta"
done
pin compiler.hepta 5eda2205f3c30e6a94d22d7a1f2036da71e29959f01f2c57f7d0b910baff02cd
pin wide.hepta 848bd3916210f5befb7e6b78ad5c1edbefffba03ca8b89635352a00b0aa83e36
emit ./reader compiler.hepta compiler.json 1dd07535db39ecc5b9a01beb70e3eb3d4c018d7002535c64a00f702b07407e2d
emit ./reader wide.hepta wide.json db244c85d2291a423a050deb6ac6688b27a6b4079e848fe3b1d55e9d5e12719e
mkdir seed
for name in compiler wide; do
    check ./hia-verify-core "$name.json" 3
    check ./candidate "$name.json" 0
    emit ./base-wide "$name.hepta" "seed/$name"
    chmod 500 "seed/$name"
done
sha256sum seed/{compiler,wide}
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
    emit ./second/wide "base-$name.hepta" "second/base-$name"
    cmp "base-$name" "second/base-$name"
done
emit ./second/compiler borrowed.hepta second/borrowed
cmp borrowed second/borrowed
emit ./second/compiler selfhost.hepta second/B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
{ printf 'exports(ascii_digit,ascii_escape,ascii_ident_continue,ascii_name_continue,ascii_name_first,ascii_punct,ascii_space)\n'; cat components.hepta; } > exports.wire
pin exports.wire dfe499d37e495b432031d4910cd9ae386375b301db65e734c970cd8aafc908e5
{ printf 'bufread(count_lf)\n'; cat scan.hepta; } > borrowed.wire
{ printf 'bufpair(count_lf)\n'; cat scan.hepta; } > wrong.wire
{ printf 'bufread(count_lf)\n'; cat borrowed.wire; } > repeated.wire
for tool in borrowed second/compiler second/wide; do
    emit "./$tool" c_stb_div_floor-before.hepta "$tool-legacy.o" ec91bd2f4ec285d0309363a7f49022fe18af8e849015ff0623f7784707365460
    emit "./$tool" exports.wire "$tool-exports.o" 82dbe219e4cb423221b5cda07ae98613319e60626678532629382e8450c182c4
    emit "./$tool" borrowed.wire "$tool-borrowed.o" 5ec88516d1238eebb78ea7b07155858335130a4812ee2eab62ce5f5f4e10aafe
    for bad in scan.hepta components.hepta wrong.wire repeated.wire; do
        check "./$tool" "$bad" 2
    done
done
check ./base-compiler exports.wire 2
check ./base-compiler borrowed.wire 2
sha256sum compiler.hepta compiler.json wide.hepta wide.json second/*.o
sha256sum --check --strict --status input.sha256
