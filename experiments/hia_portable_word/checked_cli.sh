#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Exact, source-only, private Linux replay. No arbitrary compiler or application.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
    echo 'Usage on Linux x86-64: checked_cli.sh HEPTA_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
qemu=$(command -v qemu-aarch64 || command -v qemu-aarch64-static)
emulator=$(env -i LC_ALL=C "$qemu" --version)
[[ $emulator == 'qemu-aarch64 version 10.2.1'* ]]
mkdir -m 700 -- "$2"
cd -P -- "$2"
mkdir input build arm x64 returned audit
cp -- "$root/experiments/hia_a64_awk/lower.awk" input/
cp -- "$root"/experiments/hia_a64_cli/{machine.awk,cli.hepta} input/
cp -- "$root"/examples/hia_bootstrap/{assembly_v2_frontend,selfhost}.hepta input/
cp -- "$here"/{word_indent,numbered_symbols,rgb_gray,run_pack,run_unpack}.hepta input/
cp -- "$here/checked_cli.diff" input/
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
sha256sum input/* >sources.sha256
check sources.sha256 5afeae3f92e21f6f281dd50aca813f88465211fe9c3f929b44586f4a55d071bf
declare -A image length code
while read -r role image_size pin text_size body; do
    image[$role]=$pin
    length[$role]=$text_size
    code[$role]=$body
done <<'IMAGES'
base 327680 eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f 272888 7d6a2d479ebab2b82b749d86b6f1df8a1e06b2757d795128e4ad31f25ad9e4fd
checked 327680 f7297cd68687f432b5a62e339fa725084631c5735e7e88d50882cb7417b76d43 275312 a04870d2740c66b30fe3090394a26b31d43177594075337e7916971a2d0ed182
normalizer 131072 9f1de5ff2a265b4a1df720724297b89ec9e7fe65de8336b74333d914beecef72 120864 4b522f8f92e27cb70335cdfb617eaa0ab0a233a52f94c0b7e0fdbfb546b08802
indenter 65536 9f48b84a290474eb239df2c3a47367882fca19ecbe7ca6a2633627cda7c237c2 3700 3d08097fd2096207a186197a1208f2e50eac05abd20ded55fd4fa739f7e07be3
cross 655360 2d70637c87315bc459fd4e535d180b27d8d42ea9b72f8cd978c2c55c3f0a66bb 582352 e3eacd46a78d51582c304bec62cc43c4629e357734114489e1d224ae2acc607b
symbols 65536 ba117d4ac5d5eb3b223144ff9c343cc140adc3e297d73c09943e026bca17e0b4 22440 7e2a6af911de3ce2f18acd79fe38d24a9af686a8764b24e2c5c8fa715fabb839
gray 65536 32a9e17dec568800da5c20b42ccd899700e2a8ee621a34d110fe018c0f279c7a 1900 464e53a5e71a1a48c2e1b567245f1c5ae56e3c6f7d8b59f116020e0b68e48029
pack 65536 890ef33ed73f475d7296b5db456f64dbce16624e8f6900bfeac0fa6bf5531da7 2192 180d273a1c0c39f34777b0a4202fd700c97940d39977cf3c15eacbd2c3ea9211
unpack 65536 9ae57926e3f599c3ead058c52041ebc81466318e618324683ca217d1a4d3147b 2200 d079425b19e1aa783b0045012202f46723dc2110befd454a55087086d21ad4bd
guard 65536 fba3ce776d90383d760220b4bf3a344b43756ea6b6d43e2b2c0ed940e10b4802 1900 ba081971dc5ff79e8ac6fab2ac774b94e98ee28e80fd869abbfb1d01ff1472b5
IMAGES

# Apply the four fixed hunks. Require exact context and both source digests.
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
END { if(hunks!=4) exit 60 }
' input/checked_cli.diff input/cli.hepta >build/checked.hepta
check build/checked.hepta bf9a36263df5f69a0dd2e392af052fdae1ba328e455e56c0e1e5166f3dc58771
for kind in base checked; do
    source_file=input/cli.hepta
    if [[ "$kind" == checked ]]; then source_file=build/checked.hepta; fi
    mawk -f input/lower.awk "$source_file" >"build/$kind.awk"
    if [[ "$kind" == base ]]; then
        check build/base.awk 0d6e25b3ca6ddbfa589b19f922e58710e5141eb0c9ccfea91b894664ee4e158f
    else
        check build/checked.awk 0926ab76bfe7705e0a3eed8b0ba7258293f808f69a5a30d6f702b03d2ef746bf
    fi
    timeout -k 2 120 mawk -v proof="build/$kind.steps" -f input/machine.awk \
        -f "build/$kind.awk" "$source_file" >"arm/$kind"
    check "arm/$kind" "${image[$kind]}"
done
check build/base.steps a60dd9f462aa2f1f0c276c073924feb11ad1b09c3b0e3c0faf961aa9d049923b
check build/checked.steps d67a6a625ac82831500ccb038ce42ce9624fe6959b03cb43e8a26a5d00192b2e

# In --audit mode only stderr carries the code and return observation.
# Stdout is always the actual product. A guard terminates before return.
arm() {
    local exe=$1 src=$2 out=$3 expected=$4 want=${5:-0}
    local entry=${exe##*/} kind=${6:-} tag=${out//\//-}
    local rc=0 text image_pin bytes log status elapsed same
    if [[ -z "$kind" ]]; then kind=$entry; fi
    text=${length[$kind]}
    image_pin=${image[$kind]}
    log=audit/$tag
    check "$exe" "$image_pin"
    chmod 500 "$exe"
    timeout -k 2 60 env -i LC_ALL=C "$qemu" "$exe" --audit <"$src" >"$out" 2>"$log" || rc=$?
    if [[ $rc != "$want" ]]; then
        printf '%s %s returned %s, expected %s\n' "$exe" "$src" "$rc" "$want" >&2
        exit 67
    fi
    check "$exe" "$image_pin"
    check "$out" "$expected"
    head -c "$text" "$log" >"$log.pre"
    check "$log.pre" "${code[$kind]}"
    cmp -n "$text" -i 0:8192 "$log.pre" "$exe"
    if [[ "$want" == 86 ]]; then
        cmp "$log.pre" "$log"
        status=trap
    else
        [[ $(wc -c <"$log") == $((2*text+24)) ]]
        tail -c "$text" "$log" >"$log.post"
        cmp "$log.pre" "$log.post"
        read -r status elapsed same < <(od -An -tu8 -j "$text" -N 24 -w24 --endian=little "$log")
        (( elapsed > 0 && elapsed <= 20000000000 ))
        [[ "$same" == 0 || "$same" == 1 ]]
        bytes=$(wc -c <"$out")
        if [[ "$want" == 75 ]]; then
            [[ "$status" == 4294967295 && "$bytes" == 0 ]]
        else
            [[ "$status" == "$bytes" && "$bytes" != 0 ]]
        fi
    fi
    printf 'a64 %s %s %s %s %s %s\n' "$entry" "$src" "$out" "$rc" "$status" "$expected" >>receipts.txt
}
host() {
    local exe=$1 src=$2 out=$3 expected=$4 pin=$5
    local tag=${out//\//-}
    check "$exe" "$pin"
    chmod 500 "$exe"
    timeout -k 2 60 env -i LC_ALL=C "$exe" <"$src" >"$out" 2>"audit/$tag"
    [[ ! -s "audit/$tag" ]]
    check "$exe" "$pin"
    check "$out" "$expected"
    printf 'x64 %s %s %s 0 %s %s\n' "${exe##*/}" "$src" "$out" "$(wc -c <"$out")" "$expected" >>receipts.txt
}

# Independent interpretation and generation from the old compiler must agree.
arm arm/base input/cli.hepta arm/restored "${image[base]}"
arm arm/base build/checked.hepta arm/k0 "${image[checked]}"
cmp arm/k0 arm/checked
for i in 1 2 3; do
    arm "arm/k$((i-1))" build/checked.hepta "arm/k$i" "${image[checked]}" 0 checked
    cmp arm/checked "arm/k$i"
done
arm arm/k3 input/cli.hepta arm/legacy "${image[base]}" 0 checked
cmp arm/base arm/legacy
arm arm/k3 input/assembly_v2_frontend.hepta arm/normalizer "${image[normalizer]}" 0 checked
arm arm/k3 input/word_indent.hepta arm/indenter "${image[indenter]}" 0 checked
arm arm/k3 input/selfhost.hepta arm/cross "${image[cross]}" 0 checked
arm arm/normalizer input/numbered_symbols.hepta build/symbols.compact 1e677a8f477ff58b49f46882ce69a2e48902847e61720c68b6abc7bc070d1e9a
arm arm/indenter build/symbols.compact build/symbols.v1 eb811993f565f84ac1a822268400f690aa79c879742b470dff189b981242e2db
arm arm/k3 build/symbols.v1 arm/symbols "${image[symbols]}" 0 checked
arm arm/symbols build/symbols.compact returned/self.compact 1e677a8f477ff58b49f46882ce69a2e48902847e61720c68b6abc7bc070d1e9a
cmp build/symbols.compact returned/self.compact

# The cross compiler runs on AArch64. Its x86-64 result emits the
# AArch64 compiler that produced it, including the raw CLI entry.
seed=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
reverse=5f8a39332db45618e267a36dab9a9f80f41416a55e65443a8e5887e2de51c8de
sed '1s/ selfhost$/ selfhost_exec/' input/selfhost.hepta >build/compiler.v1
sed '1s/ native64_cli$/ selfhost_exec/' build/checked.hepta >build/reverse.v1
check build/compiler.v1 e05dea693c85c7e6f5a9ebbb40019bd908893520e28c1cfddbc299ed87ff153e
check build/reverse.v1 f4cb71d9587e596426e4cc1e8d60efee14490b01a88279e0640cbf77bc93da56
arm arm/cross build/compiler.v1 x64/compiler "$seed"
arm arm/cross build/reverse.v1 x64/reverse "$reverse"
host x64/compiler build/compiler.v1 x64/again "$seed" "$seed"
host x64/compiler build/reverse.v1 x64/checked "$reverse" "$seed"
cmp x64/again x64/compiler
cmp x64/checked x64/reverse
host x64/reverse build/checked.hepta arm/returned "${image[checked]}" "$reverse"
host x64/reverse input/selfhost.hepta arm/returned-cross "${image[cross]}" "$reverse"
cmp arm/returned arm/k3
cmp arm/returned-cross arm/cross
arm arm/returned build/checked.hepta arm/regenerated "${image[checked]}" 0 checked
cmp arm/regenerated arm/checked

# Three ordinary typed applications, without a scalar adapter.
empty=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
while read -r role src named compact canonical native; do
    arm arm/normalizer "input/$src" "build/$role.named" "$named"
    arm arm/indenter "build/$role.named" "returned/$role.before" "$empty" 75
    arm arm/symbols "build/$role.named" "build/$role.compact" "$compact"
    arm arm/indenter "build/$role.compact" "build/$role.v1" "$canonical"
    arm arm/base "build/$role.v1" "returned/$role.legacy" "$empty" 75
    arm arm/k3 "build/$role.v1" "arm/$role" "${image[$role]}" 0 checked
    host x64/reverse "build/$role.v1" "arm/again-$role" "${image[$role]}" "$reverse"
    cmp "arm/$role" "arm/again-$role"
    arm arm/cross "build/$role.named" "x64/$role" "$native"
    host x64/compiler "build/$role.compact" "x64/again-$role" "$native" "$seed"
    cmp "x64/$role" "x64/again-$role"
done <<'PROGRAMS'
gray rgb_gray.hepta 7ca623d3e846c637d93ec815b4968774678fd43b8070f892e50bf27a4611a45e 21094a41efe90a640908fe02a6df8b09123c4887c8c8486c96af37331dcdf7df 1b91adeec0cbd94b6a5ee6c68cac092af07d93c20e40f9ecfe9155e3c976cfe6 ad6052f268e1ed63249703e70aa5bf0c3e014adc50e1f98bf03340b7c9a513c3
pack run_pack.hepta e3c9fae775e1d29195b6b5539589c3487dccc80767c0713ec05577817a14ff36 ed1e58ad6689c133e0e433067abddd55cb159bce6d0383a0a3c3a05afd83f4b6 8e43d0384bd94a1baca4b4cebd45d2556ab580595ac60e0257d3fe9be8aaea48 fd444d083158ea82916a75c749115dedca00a854fa111f50dc4afa5c43db7c2f
unpack run_unpack.hepta 50498600acdd19cb1eeb1a0e140673883db229acdc0362791f0322faccd432a6 063af228f6377ea570c67bb45130be0ede895a43d812e89c93b8c382032959d6 f00d9d6a407454d236dc8b7ab01139f91b4cef83cc3d08381ca128d9df57b820 e3be5a4046f14fd2d93218a7eab4833f23e3b21d09b18323c1860318af1938d6
PROGRAMS

# Exercise partial frames, zero counts, a real checked-cast trap,
# and a positive path after the expected guard exit.
printf '\0\0' >build/partial
: >build/empty
printf '\1X\0Y' >build/zero
arm arm/gray build/partial returned/partial "$empty" 75
arm arm/pack build/empty returned/empty "$empty" 75
arm arm/unpack build/zero returned/zero "$empty" 75
sed 's/{"value":77}$/{"value":177}/' build/gray.v1 >build/guard.v1
check build/guard.v1 3e898244e1f14e05ce12be8bc534eaf8f6130cf716df92d3caf735ba0d0d2091
arm arm/k3 build/guard.v1 arm/guard "${image[guard]}" 0 checked
printf '\377\377\377' >build/white
arm arm/guard build/white returned/trap "$empty" 86
{
    for ((i=0;i<257;i++)); do printf '\377\0\0'; done
    printf '\0\377\0\0\377\0\0\0\377\377\377\377'
    for ((i=0;i<255;i++)); do printf '\0\0\0'; done
} >build/rgb
check build/rgb 5067b92e82799971a252e151edce7c758e9cf23c71a0fdac1b185ae912c098f9
gray=42bdbd11c380837e9c6023175fa39573b8b2fae05404c69cc2c3791daf20e0b5
packed=ebb1a5dfa0a03e26e79401dde33236629c40b730c20590bf0b0a59d32d57e112
arm arm/gray build/rgb returned/gray "$gray"
arm arm/pack returned/gray returned/pack "$packed"
arm arm/unpack returned/pack returned/unpack "$gray"
cmp returned/gray returned/unpack
host x64/gray build/rgb returned/x-gray "$gray" ad6052f268e1ed63249703e70aa5bf0c3e014adc50e1f98bf03340b7c9a513c3
host x64/pack returned/x-gray returned/x-pack "$packed" fd444d083158ea82916a75c749115dedca00a854fa111f50dc4afa5c43db7c2f
host x64/unpack returned/x-pack returned/x-unpack "$gray" e3be5a4046f14fd2d93218a7eab4833f23e3b21d09b18323c1860318af1938d6
for role in gray pack unpack; do cmp "returned/$role" "returned/x-$role"; done

# Repeat the path with raw stdin/stdout and no diagnostic option.
plain() {
    local pin=$1 input=$2 path=$3 expected=$4
    check "arm/$pin" "${image[$pin]}"
    chmod 500 "arm/$pin"
    timeout -k 2 60 env -i LC_ALL=C "$qemu" "arm/$pin" <"$input" >"$path" 2>"audit/plain-$pin"
    [[ ! -s "audit/plain-$pin" ]]
    cmp "$expected" "$path"
    check "arm/$pin" "${image[$pin]}"
    printf 'plain %s %s %s 0 %s %s\n' "$pin" "$input" "$path" "$(wc -c <"$path")" "$(digest "$path")" >>receipts.txt
}
plain normalizer input/rgb_gray.hepta returned/plain.named build/gray.named
plain symbols returned/plain.named returned/plain.compact build/gray.compact
plain indenter returned/plain.compact returned/plain.v1 build/gray.v1
plain checked returned/plain.v1 returned/plain.elf arm/gray
plain gray build/rgb returned/plain.gray returned/gray
plain pack returned/plain.gray returned/plain.pack returned/pack
plain unpack returned/plain.pack returned/plain.unpack returned/unpack
sha256sum --check --strict --quiet sources.sha256
sha256sum build/* arm/* x64/* returned/* receipts.txt >products.sha256
sha256sum --check --strict --quiet products.sha256
check receipts.txt 74bc8af5e4032dbececca9d0d418b9bc1a6b22134f39883e549ce8d1eea030c1
check products.sha256 4e87e6c6642c496f9bbb885892e31ff4c8c823bb4f0c50c0fc19fca03fe5f74f
cat build/base.steps build/checked.steps
wc -l receipts.txt
sha256sum build/checked.awk arm/k3 x64/reverse products.sha256 receipts.txt
