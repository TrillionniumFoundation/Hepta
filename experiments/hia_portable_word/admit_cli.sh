#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Require exact approved HIA source echoes before building the application.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
    echo 'Usage on Linux x86-64: admit_cli.sh CHECKED_CLI_OUTPUT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
boot=$(cd -P -- "$1" && pwd)
qemu=$(command -v qemu-aarch64 || command -v qemu-aarch64-static)
emulator=$(env -i LC_ALL=C "$qemu" --version)
[[ $emulator == 'qemu-aarch64 version 10.2.1'* ]]
mkdir -m 700 -- "$2"
cd -P -- "$2"
mkdir input arm x64 build accepted returned audit
digest() {
    local value
    value=$(sha256sum <"$1")
    printf '%s' "${value%% *}"
}
check() {
    [[ -f "$1" && ! -L "$1" ]]
    if [[ $(digest "$1") != "$2" ]]; then
        printf 'identity mismatch %s %s\n' "$1" "$(digest "$1")" >&2
        exit 65
    fi
}

check "$boot/sources.sha256" 5afeae3f92e21f6f281dd50aca813f88465211fe9c3f929b44586f4a55d071bf
check "$boot/products.sha256" 4e87e6c6642c496f9bbb885892e31ff4c8c823bb4f0c50c0fc19fca03fe5f74f
(cd "$boot" && sha256sum --check --strict --quiet sources.sha256 products.sha256)
cp -- "$boot"/input/{selfhost,rgb_gray,run_pack,run_unpack}.hepta input/
cp -- "$boot/build/checked.hepta" input/
cp -- "$here/admit_cli.diff" input/
check input/selfhost.hepta 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35
check input/admit_cli.diff 4d0d19c91e43e174a31e76a5ed6f980f928aebf534dc8f120dadcf650bb3aba7
check input/checked.hepta bf9a36263df5f69a0dd2e392af052fdae1ba328e455e56c0e1e5166f3dc58771
mawk '
NR==FNR {
    if (FNR<=2) next
    if ($1=="@@") {
        split(substr($2,2),span,",")
        line=span[1]+0
        ++hunks
        next
    }
    mark=substr($0,1,1)
    if (mark=="+") insert[line]=insert[line] substr($0,2) "\n"
    else {
        if (mark!=" " && mark!="-") exit 60
        original[line]=substr($0,2)
        if (mark=="-") drop[line]=1
        ++line
    }
    next
}
{
    if (FNR in original && original[FNR]!=$0) exit 60
    if (FNR in insert) printf "%s",insert[FNR]
    if (!(FNR in drop)) print
}
END { if(hunks!=2) exit 60 }
' input/admit_cli.diff input/selfhost.hepta >build/admit.v1

check build/admit.v1 97641987772ad2e017e3a815afb29912b081940d0795b2f0a0b851ee1c483acb
cp -- "$boot"/arm/{k3,cross,normalizer,symbols,indenter} arm/
cp -- "$boot"/x64/{compiler,reverse} x64/
declare -A image length code
while read -r role pin text_size body; do
    image[$role]=$pin
    length[$role]=$text_size
    code[$role]=$body
done <<'IMAGES'
k3 f7297cd68687f432b5a62e339fa725084631c5735e7e88d50882cb7417b76d43 275312 a04870d2740c66b30fe3090394a26b31d43177594075337e7916971a2d0ed182
cross 2d70637c87315bc459fd4e535d180b27d8d42ea9b72f8cd978c2c55c3f0a66bb 582352 e3eacd46a78d51582c304bec62cc43c4629e357734114489e1d224ae2acc607b
normalizer 9f1de5ff2a265b4a1df720724297b89ec9e7fe65de8336b74333d914beecef72 120864 4b522f8f92e27cb70335cdfb617eaa0ab0a233a52f94c0b7e0fdbfb546b08802
symbols ba117d4ac5d5eb3b223144ff9c343cc140adc3e297d73c09943e026bca17e0b4 22440 7e2a6af911de3ce2f18acd79fe38d24a9af686a8764b24e2c5c8fa715fabb839
indenter 9f48b84a290474eb239df2c3a47367882fca19ecbe7ca6a2633627cda7c237c2 3700 3d08097fd2096207a186197a1208f2e50eac05abd20ded55fd4fa739f7e07be3
admit 356262b5fb0a34e369771350aee1681987035871c30fbab52653a046abd0db4d 583244 fae562e8f5534bc298d6d8f82b3c43a6a1be8e06f377f728b869a88189d51201
gray 32a9e17dec568800da5c20b42ccd899700e2a8ee621a34d110fe018c0f279c7a 1900 464e53a5e71a1a48c2e1b567245f1c5ae56e3c6f7d8b59f116020e0b68e48029
pack 890ef33ed73f475d7296b5db456f64dbce16624e8f6900bfeac0fa6bf5531da7 2192 180d273a1c0c39f34777b0a4202fd700c97940d39977cf3c15eacbd2c3ea9211
unpack 9ae57926e3f599c3ead058c52041ebc81466318e618324683ca217d1a4d3147b 2200 d079425b19e1aa783b0045012202f46723dc2110befd454a55087086d21ad4bd
alternate c32b9433a82bf5cc578accd2a62312e2946285fac048a646a19d1a5d045624ac 1900 87262e94e503281962981354b5bf83fed320fa87297334eb549b2d47e0846a87
IMAGES
seed=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
reverse=5f8a39332db45618e267a36dab9a9f80f41416a55e65443a8e5887e2de51c8de
native_gate=384e4110672cc48d4a94b178523f964d61208278b05acf79387b3ac6bc3bb738
empty=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855

# Check the exact bytes of the running images and guest code readbacks.
run_arm() {
    local role=$1 src=$2 out=$3 expected=$4 want=${5:-0}
    local exe=arm/$role log=audit/${out//\//-} text=${length[$role]}
    local rc=0 status elapsed same
    check "$exe" "${image[$role]}"
    chmod 500 "$exe"
    timeout -k 2 60 env -i LC_ALL=C "$qemu" "$exe" --audit <"$src" >"$out" 2>"$log" || rc=$?
    if [[ $rc != "$want" ]]; then
        printf '%s %s returned %s, expected %s\n' "$exe" "$src" "$rc" "$want" >&2
        exit 67
    fi
    check "$exe" "${image[$role]}"
    check "$out" "$expected"
    [[ $(wc -c <"$log") == $((2*text+24)) ]]
    head -c "$text" "$log" >"$log.pre"
    tail -c "$text" "$log" >"$log.post"
    check "$log.pre" "${code[$role]}"
    cmp "$log.pre" "$log.post"
    cmp -i 0:8192 -n "$text" "$log.pre" "$exe"
    read -r status elapsed same < <(od -An -tu8 -j "$text" -N 24 -w24 --endian=little "$log")
    (( elapsed > 0 && elapsed <= 20000000000 ))
    [[ "$same" == 0 || "$same" == 1 ]]
    if [[ "$want" == 75 ]]; then
        [[ $status == 4294967295 && ! -s "$out" ]]
    else
        [[ $status == "$(wc -c <"$out")" && "$status" != 0 ]]
    fi
    printf 'a64 %s %s %s %s %s\n' "$role" "$src" "$out" "$rc" "$expected" >>receipts.txt
}
run_host() {
    local role=$1 src=$2 out=$3 expected=$4 pin=$5 want=${6:-0}
    local exe=x64/$role log=audit/${out//\//-} rc=0
    check "$exe" "$pin"
    chmod 500 "$exe"
    timeout -k 2 60 env -i LC_ALL=C "$exe" <"$src" >"$out" 2>"$log" || rc=$?
    [[ $rc == "$want" && ! -s "$log" ]]
    check "$exe" "$pin"
    check "$out" "$expected"
    printf 'x64 %s %s %s %s %s\n' "$role" "$src" "$out" "$rc" "$expected" >>receipts.txt
}
run_arm cross build/admit.v1 x64/admit "$native_gate"
run_host compiler build/admit.v1 x64/again "$native_gate" "$seed"
run_arm k3 build/admit.v1 arm/admit "${image[admit]}"
run_host reverse build/admit.v1 arm/again "${image[admit]}" "$reverse"
cmp x64/admit x64/again
cmp arm/admit arm/again
admit() {
    local src=$1 label=$2 pin=$3
    check "$src" "$pin"
    run_arm admit "$src" "accepted/$label" "$pin"
    run_host admit "$src" "returned/$label.copy" "$pin" "$native_gate"
    cmp "$src" "accepted/$label"
    cmp "$src" "returned/$label.copy"
}
admit build/admit.v1 gate 97641987772ad2e017e3a815afb29912b081940d0795b2f0a0b851ee1c483acb
admit input/checked.hepta compiler bf9a36263df5f69a0dd2e392af052fdae1ba328e455e56c0e1e5166f3dc58771
run_arm k3 accepted/gate arm/regated "${image[admit]}"
run_arm k3 accepted/compiler arm/rebuilt "${image[k3]}"
cmp arm/admit arm/regated
cmp arm/k3 arm/rebuilt
sed 's/const 77$/const 76/' input/rgb_gray.hepta >input/alternate.hepta

# Use the returned bytes of both HIA checks, including after numbering.
# Run the original x86-64 backend on both forms as an independent binding.
while read -r role file original named numbered canonical xpin; do
    check "input/$file" "$original"
    run_arm normalizer "input/$file" "build/$role.raw" "$named"
    admit "build/$role.raw" "$role.named" "$named"
    run_arm symbols "accepted/$role.named" "build/$role.compact" "$numbered"
    run_arm indenter "build/$role.compact" "build/$role.v1" "$canonical"
    admit "build/$role.v1" "$role.checked" "$canonical"
    run_arm cross "accepted/$role.named" "x64/$role" "$xpin"
    run_arm cross "accepted/$role.checked" "x64/$role.renamed" "$xpin"
    cmp "x64/$role" "x64/$role.renamed"
    run_arm k3 "accepted/$role.checked" "arm/$role" "${image[$role]}"
    run_host reverse "accepted/$role.checked" "arm/$role.again" "${image[$role]}" "$reverse"
    cmp "arm/$role" "arm/$role.again"
    if [[ $role != alternate ]]; then
        cmp "$boot/arm/$role" "arm/$role"
        cmp "$boot/x64/$role" "x64/$role"
    fi
done <<'APP'
gray rgb_gray.hepta a7a48d8872b0c9925058719d6309b3354ac308dab485b5242027168554b3fd7e 7ca623d3e846c637d93ec815b4968774678fd43b8070f892e50bf27a4611a45e 21094a41efe90a640908fe02a6df8b09123c4887c8c8486c96af37331dcdf7df 1b91adeec0cbd94b6a5ee6c68cac092af07d93c20e40f9ecfe9155e3c976cfe6 ad6052f268e1ed63249703e70aa5bf0c3e014adc50e1f98bf03340b7c9a513c3
pack run_pack.hepta 19a4cffd8f8b82359cdceb5a691dcb7bd74cfa0e629ca2a74121a3e7fe06e185 e3c9fae775e1d29195b6b5539589c3487dccc80767c0713ec05577817a14ff36 ed1e58ad6689c133e0e433067abddd55cb159bce6d0383a0a3c3a05afd83f4b6 8e43d0384bd94a1baca4b4cebd45d2556ab580595ac60e0257d3fe9be8aaea48 fd444d083158ea82916a75c749115dedca00a854fa111f50dc4afa5c43db7c2f
unpack run_unpack.hepta 7e5ed5dbbea5698a60973334ef97ef26c1f7b4487cba1df284829aacc11a62c6 50498600acdd19cb1eeb1a0e140673883db229acdc0362791f0322faccd432a6 063af228f6377ea570c67bb45130be0ede895a43d812e89c93b8c382032959d6 f00d9d6a407454d236dc8b7ab01139f91b4cef83cc3d08381ca128d9df57b820 e3be5a4046f14fd2d93218a7eab4833f23e3b21d09b18323c1860318af1938d6
alternate alternate.hepta 043edbb106e068698ae4f05733053a20934923dd0acda840f8f5a7543ec24902 f974acef84c5a22d157e960cace4ad4b10c00709886e459ac720fcf3b79988c0 924a49963177c2cc302f4fc7e41bdd42a698ba6673cca9dada97d5e379bca292 4f47d9b75fba4d5341bf1e4964a468b1f8b9cc947467142eb074e22624f609a7 39667e3233bd2eb277c0dae48d2ecdfcd6341c6e15c2952b689c7ac559a2b506
APP

# The alternate is well typed. Both admission passes return it unchanged.
# It must fail the original identity checks on both architectures.
different() {
    if cmp -s "$1" "$2"; then exit 68; else [[ $? == 1 ]]; fi
}
for file in accepted/{gray.named,gray.checked} arm/gray x64/gray; do
    different "$file" "${file/gray/alternate}"
done
printf '\377\0\0' >build/red
run_arm gray build/red returned/original 08f271887ce94707da822d5263bae19d5519cb3614e0daedc4c7ce5dab7473f1
run_arm alternate build/red returned/alternate 72dfcfb0c470ac255cde83fb8fe38de8a128188e03ea5ba5b2a93adbea1062fa
different returned/original returned/alternate

# Type, operand, symbol and call controls. For six cases the independent
# name pass still resolves all names. Repeat the refusal after numbering.
refusal() {
    local src=$1 label=$2
    run_arm admit "$src" "returned/$label.a" "$empty" 75
    run_host admit "$src" "returned/$label.x" "$empty" "$native_gate" 2
}
declare -A negative bad_raw
negative[type]=1a03c67b4f4928ec3443d9acb14f00bb3aecad1bff11216e1247f5e3a5cf29f0
bad_raw[type]=da61f979a6326b71d98f7e064d4c9dd013f8b96af1be4454af80dcea21cee666
negative[return]=c059094fa87308ed37018b68831de97ba9a4b38793040563906b403c94067e6f
bad_raw[return]=28784c001c68cc39f398f32b716eac7b6bf118d1223219c0200e1f20cb33eca3
negative[cond]=a57915ed0db13553d5b1b4532537927cf91a18ef3d8a960a9350d585bd953ef3
bad_raw[cond]=aacbf451f39aca72010bab63c032534e1af1f7627377be16cf92b23d70cc06aa
negative[arity]=1d8d5f87dcfe7c92883487aabae2cc984fce8c3d69277f348afa44e86476dd56
bad_raw[arity]=3677e803d3598ed249ef39c8fa2c9adb26c1946412653b87f6879bc18a103458
negative[address]=cb2351c51bdb7b0a019af974f0ebbf25047671deea4716c14b2c1d9ec0ebe845
bad_raw[address]=872dbc512a32b3c5d8c1a97f0e2f4cf08c056c6680c9db62d7ff313f240246fa
negative[argument]=a2d2e7e5ff61397ca4ec27e43eef8c655713e210bf6a128203a48edd1ecf9caa
bad_raw[argument]=3a3447dde19cb780d7c2ce6ab9a6c98aef8c0ea17bd3e8ea7b62986dc3aada2d
while IFS='|' read -r name expression; do
    sed "$expression" accepted/gray.named >"build/$name.bad"
    different "build/$name.bad" accepted/gray.named
    refusal "build/$name.bad" "$name"
    if [[ "$name" == duplicate || "$name" == call ]]; then
        run_arm symbols "build/$name.bad" "returned/$name.unknown" "$empty" 75
    else
        run_arm symbols "build/$name.bad" "build/$name.num" "${negative[$name]}"
        run_arm indenter "build/$name.num" "build/$name.v1" "${bad_raw[$name]}"
        refusal "build/$name.v1" "$name.second"
    fi
done <<'BAD'
type|s~bytes:u64 = int.cast~bytes:u8 = int.cast~
return|s~ret(byte)~ret(gray)~
cond|s~branch valid~branch count~
arity|s~call(rgb,offset)~call(rgb)~
address|s~buffer.store(dst,at,gray)~buffer.store(dst,gray,gray)~
argument|s~call(red,green,blue)~call(red,green,one)~
duplicate|s~rg:u32 =~r:u32 =~
call|s~"function":"sample"~"function":"missing"~
BAD
admit build/gray.v1 recovery 1b91adeec0cbd94b6a5ee6c68cac092af07d93c20e40f9ecfe9155e3c976cfe6
run_arm k3 accepted/recovery arm/recovered "${image[gray]}"
cmp arm/recovered arm/gray
cp -- "$boot/build/rgb" build/rgb
check build/rgb 5067b92e82799971a252e151edce7c758e9cf23c71a0fdac1b185ae912c098f9
run_arm gray build/rgb returned/gray 42bdbd11c380837e9c6023175fa39573b8b2fae05404c69cc2c3791daf20e0b5
run_arm pack returned/gray returned/pack ebb1a5dfa0a03e26e79401dde33236629c40b730c20590bf0b0a59d32d57e112
run_arm unpack returned/pack returned/unpack 42bdbd11c380837e9c6023175fa39573b8b2fae05404c69cc2c3791daf20e0b5
cmp returned/gray returned/unpack
cmp "$boot/returned/gray" returned/gray
cmp "$boot/returned/pack" returned/pack
sha256sum input/* build/* arm/* x64/* accepted/* returned/* receipts.txt >products.sha256
sha256sum --check --strict --quiet products.sha256
wc -l receipts.txt
sha256sum arm/admit x64/admit products.sha256 receipts.txt
