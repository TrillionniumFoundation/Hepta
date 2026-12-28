#!/bin/bash
# Build all three runtime companions from HIA source.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
previous=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
here=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
[[ "$out/" != "$root/"* && "$out/" != "$previous/"* && "$out/" != "$here/"* ]] || exit 2
mkdir -m 700 -- "$out"
cd "$out"
mkdir -m 700 sources flat commands
check() {
    local h
    h=$(sha256sum < "$1")
    [[ ${h%% *} == "$2" ]] || { echo "mismatch $1" >&2; exit 1; }
}
run() {
    timeout 20 "$1" 2>diagnostic
    [[ ! -s diagnostic ]]
}
cp "$previous"/{seed,direct,transport} .
cp "$here"/{inputs.sha256,units.list,companion.hepta,adapter_filter.hepta,link_filter.hepta,packer_filter.hepta} .
sha256sum --quiet -c - <<'PINS'
763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60  seed
f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501  direct
2d7328d87ab7aedc4d8c915d5f716dc9fe882df295a8cc781595206ad2e9cb88  transport
c3be9b48c4b0e1bfdfd79e6395a92252d74e0be3fab1daa6dc1fae8c5da1ad6b  inputs.sha256
5b1b18ac6dd18b63981c8b9c5ebca8c40c6537680de06cbb5e7a1461baa82c8d  units.list
59bdd22ed8833bb89b7b440b8ea98267cc59849f9c6f7011dd4a3fdfca6f7c80  adapter_filter.hepta
17b3af329e85e365efcd546cf1431b46f5bf0056f5d6672c2d5041540a6c5727  companion.hepta
fe5210b6db3a3e16687f22bdadfd1795e78ee43955112033eea521dceee121a4  link_filter.hepta
b82620c02d11ad0d4a490f0753dcdf69302abf2fe286d67672e219b65db0a1ac  packer_filter.hepta
PINS
while read -r pin name; do
    cp "$root/$name" sources/
    check "sources/${name##*/}" "$pin"
done <inputs.sha256
for tool in companion adapter_filter packer_filter link_filter; do
    run ./direct <"$tool.hepta" >"$tool"
done
sha256sum --quiet -c - <<'PINS'
b3e970f553853a976fc26e36bb987d3fc4bcbcd8e0f75295a21b957c87c7d5af  companion
f14d00b4f33090bb0bc9418b519d5b577f4327673ff32f972466e6a44835ddab  adapter_filter
67dc480c72fe6241912e7d3a0add0dcf8b61fb9014183eb63ce8eef8603b2f2e  link_filter
42d9a6fe09d299b0867d535bbc02eb95829568eb80da02657c18f5bfa123813c  packer_filter
PINS
chmod 500 companion *_filter
while read -r k f n h; do
    run ./seed <"sources/${f##*/}" >"flat/$k"
    check "flat/$k" "$h"
    [[ $(stat -c %s "flat/$k") == "$n" ]]
done <units.list
wrap() {
    run ./transport <"flat/$1" >transport.bin
    run "./$2_filter" <transport.bin >"commands/$1"
    check "commands/$1" "$3"
    chmod 500 "commands/$1"
}
wrap init packer 54172dae9dfa1f3bd797fbdeaaf13a3e78404f5b2207d117c1ec7ef50fc58bc5
wrap batch packer 8ea2cc5e981bb704a5c31c9086156c7d95ce1764e39e3ae3235464ad8f469cf6
wrap adapters adapter f01d3e8f5afde1098ac772921da95c4fa702b095096f4e9823579e0f18eea4d9
wrap embed packer 637863ab8a426cd91421ece7a979b90e2b30b6d6d5e168ad4a4e885046d3b4e1
wrap link link 5e3e4ca1cef66d53d4319e5ebe317d040cb9580841e662aafe08f8325fac5c5a
{ printf I; cat flat/namespace; } | run ./companion >init.in
check init.in e653ac40b2ef22c184cae7a5e1b517a7866059bcf38e0ff0a0506616416d8e2e
run ./commands/init <init.in >hia-agent-store-init
check hia-agent-store-init 091475d6bb521c69541a10438f45fe17a28c58a36c6f3046c439516e6d0bd6e2
{ printf B; cat flat/writer flat/stager flat/producer; } | run ./companion >batch.in
check batch.in aa8c1802a4f3524cf2b8068061c43c46e1b57f8fcc6b8976feecafa425018c26
run ./commands/batch <batch.in >hia-agent-batch-commit
check hia-agent-batch-commit 8fe2d7cf27c24d8b304e29ea5a3b761812b895afd0628c9a743eb29fdb5f7985
for idx in 0 1; do
    printf %s "$idx" | run ./companion >role
    run ./commands/adapters <role >"adapter$idx"
done
check adapter0 a396e2e8cf81af51646274e3f8377176bfd06ffa11bc0ea3e3c419db41bdbf8e
check adapter1 29645858e0cf64b4d001c1ca78c63241b00dd1ec66be265b09003b1a46376bc1
{ printf S; cat adapter0; } | run ./companion >start.o
{ printf T; cat adapter1; } | run ./companion >input.o
check start.o 5de417f5a462d05c140659c57d2c8dbe35b5a3fbc3207b9c6b09ba92cbea0be6
check input.o 85482cac9fae7fa13209cdcfb1d24f0399850f002b0ffc039b8e271907351b94
{ printf E; cat flat/cost; } | run ./companion >embed.in
check embed.in 08000d88adb2b9364e3f615050239ee582c590d4fbc4784102831cabe735cc52
run ./commands/embed <embed.in >component.o
check component.o 2bb7d10bef6667c81ab07bb7277f4d68cb9dc379b08432c9df4de6d1253514cb
{ printf L; cat start.o input.o component.o; } | run ./companion >link.in
check link.in dbb8267b7fe12d35f69a372e359115e9e5ad0672909d230d8f467031ca13113c
run ./commands/link <link.in >hia-sqlite-agent-cost-sequence
check hia-sqlite-agent-cost-sequence 38e25a6d686369a2330914699bd232fa6042712d6257ff956e77ba8126037927
chmod 500 hia-agent-store-init hia-agent-batch-commit hia-sqlite-agent-cost-sequence
sha256sum *.in *.o hia-*
echo HIA_STORE_COMPANIONS_PASS
