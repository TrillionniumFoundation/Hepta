#!/bin/bash
# Independent construction witness. Product admission and publication are separate.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
[[ $# == 4 && $1 = /* && $2 = /* && $3 = /* && $4 = /* ]] || exit 2
src=$1/examples/hia_bootstrap
mkdir -m 700 -- "$4"
cd -- "$4"

check() {
    local hash
    hash=$(sha256sum < "$1")
    [[ ${hash%% *} == "$2" ]] || { echo "identity differs for $1" >&2; exit 1; }
}
native() {
    PATH='' /usr/bin/timeout 20 "$@"
}
expect_refusal() {
    local code=$1 rc=0
    shift
    native "$@" > refusal.stdout 2> refusal.stderr || rc=$?
    [[ $rc = "$code" && ! -s refusal.stdout && ! -s refusal.stderr ]]
}

cp -- "$2" compiler0
cp -- "$3" changed.hepta
seed=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
builder=66a21421954541ebb16582ea24b36e67fcd0942173c177d7216a0a970c540cf1
kit=1f30858f2246faa0b379277af6c64c1bd8c3c41498322f3237221dcec4bc43ac
check compiler0 "$seed"
check changed.hepta 558ac728cce3e3d076ceebe1b7417430bed0920c6804c546fdca16e2a625c912
check "$src/source_build_bootstrap.hepta" 5248baeffa2c739bfc630f56c4099d5b3c9858f7d54554e136af988a17b908fc
check "$src/selfhost.hepta" 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35
check "$src/source_build_policy.hepta" b34817be433bbefa521c8ca345f1660c50e9ababc38eba21021ec1d787f3c813
check "$src/source_build_packer.hepta" 6068463ef08e946eee926b8f2c57af48945dfeb2d28460f84c63b6ff55610de7
chmod 500 compiler0
native ./compiler0 < "$src/source_build_bootstrap.hepta" > frame
check frame c0a21b5083b9a9ee317d0e4a0a5e1b5a704aa423ecff920775b5cd2c14db0c38
chmod 500 frame
{ printf C; cat "$src/selfhost.hepta"; } | native ./frame | native ./compiler0 > compiler1
check compiler1 "$seed"
cmp compiler0 compiler1
chmod 500 compiler1
{ printf P; cat "$src/source_build_packer.hepta"; } | native ./frame | native ./compiler1 > packer
check packer 2ece81f1711f1c30c631e4ce25650ebe5cc94e086890237ebd8706e294428624
chmod 500 packer
for part in source_build_policy selfhost source_build_packer; do
    native ./compiler1 < "$src/$part.hepta" > "$part"
    { printf L; cat "$part"; } | native ./frame > "$part.image"
    { printf L; cat "$src/$part.hepta"; } | native ./frame > "$part.source"
done
check selfhost b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
{ printf F; cat source_build_policy.image selfhost.image source_build_packer.image; } | native ./frame > pack.frame
check pack.frame eed801ec41f81269d4c5cd0947bf8a28cb798ed60fc473707c055a2e179710a9
native ./packer < pack.frame > b0
check b0 "$builder"
chmod 500 b0
{ printf S; cat source_build_policy.source selfhost.source source_build_packer.source; } | native ./frame > input
check input f9098329da8898855d994213bc226bb97033cf9c1f875c2793805157a36f7729
prior=./b0
for n in 1 2 3; do
    native "$prior" build < input > "b$n.kit"
    check "b$n.kit" "$kit"
    native "$prior" pack < "b$n.kit" > "b$n"
    check "b$n" "$builder"
    cmp "$prior" "b$n"
    chmod 500 "b$n"
    prior=./b$n
done

# Same source except the reviewed 64-to-80 compiler wrapper allocation change.
{ printf L; cat changed.hepta; } | native ./frame > changed.source
{ printf S; cat source_build_policy.source changed.source source_build_packer.source; } | native ./frame > changed
for n in 1 2 3; do
    native "$prior" build < changed > "m$n.kit"
    native "$prior" pack < "m$n.kit" > "m$n"
    pin=e56d35886344c100a1603c9830d4e8ecf8815f9f5c8bfaaba8f0c7cb0a7d1575
    if [[ $n = 1 ]]; then pin=4ff66655c7002d72161ec65c3c0d9263581e76bc603fbf651ea4dc4b5edeee40; fi
    check "m$n" "$pin"
    chmod 500 "m$n"
    prior=./m$n
done
cmp m2 m3
cmp m2.kit m3.kit
expect_refusal 19 ./b3 pack < m2.kit
expect_refusal 19 ./m3 pack < b3.kit
{ printf S; cat selfhost.source source_build_policy.source source_build_packer.source; } | expect_refusal 2 ./frame
printf bad | expect_refusal 2 ./compiler1
printf 'NATIVE_SOURCE_BUILD_FROM_COMPILER_PASS\n'
