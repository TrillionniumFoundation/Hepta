#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Replay the HIA pass with only the final source copy writing output.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
    echo 'Usage on Linux x86-64: check_only.sh ADMIT_CLI_OUTPUT NEW_DIRECTORY' >&2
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

check "$boot/products.sha256" d83bc10c2e791fabb5860e42fdea450d96b81039c7bf92321b7e9b5db98b21ad
check "$boot/receipts.txt" 1231364bd208c4f9afe1cfa24a2dc2b37cfb6f1b67b1ae30c31d10b33a9df143
(cd "$boot" && sha256sum --check --strict --quiet products.sha256)
cp -- "$boot"/input/{selfhost,rgb_gray,run_pack,run_unpack,alternate,checked}.hepta input/
cp -- "$boot"/build/{red,rgb,type.bad,return.bad,cond.bad,arity.bad,address.bad,argument.bad,duplicate.bad,call.bad} build/
cp -- "$boot/build/admit.v1" input/previous.v1
cp -- "$here/check_only.diff" input/
check input/previous.v1 97641987772ad2e017e3a815afb29912b081940d0795b2f0a0b851ee1c483acb
check input/check_only.diff 3dc43cbeee4e406aec7caeeaa0df903b5ab1143a83d593c2c286347f88acac9f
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
END {
    if(hunks!=8) exit 60
    if ((FNR+1) in insert) printf "%s",insert[FNR+1]
}
' input/check_only.diff input/previous.v1 >build/admit.v1

check build/admit.v1 d5dab2d184a06fd30528531117e588387d70ea0c2ad9c5206f18ce5ad786ce9f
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
admit dce0dd29a128432552f0f17da80b35583a9df0ced962ed39c03df25ba9b33b32 581904 862e40f9e2f65d611ca2ac70314bc506471972dc3997f47c0a428e9f9ef64884
before 8209da211b6185bcaa9d7312ace87bd6dbb64a36c5ad9d47ab8695e8092103b3 582268 0acb7f1e6fc2f2eee2de8192efc0fd271c3677844afc50b505bb795bb5fd5ae1
after 32228a31a3a91de94ccae58426fd2a49e89939ba4e91439ab6ae5b3af35b9978 580928 c90e0e33d2ab730a42506fedafd7db4e9d00d3ecce3f02edc20048c5c0711c76
gray 32a9e17dec568800da5c20b42ccd899700e2a8ee621a34d110fe018c0f279c7a 1900 464e53a5e71a1a48c2e1b567245f1c5ae56e3c6f7d8b59f116020e0b68e48029
pack 890ef33ed73f475d7296b5db456f64dbce16624e8f6900bfeac0fa6bf5531da7 2192 180d273a1c0c39f34777b0a4202fd700c97940d39977cf3c15eacbd2c3ea9211
unpack 9ae57926e3f599c3ead058c52041ebc81466318e618324683ca217d1a4d3147b 2200 d079425b19e1aa783b0045012202f46723dc2110befd454a55087086d21ad4bd
alternate c32b9433a82bf5cc578accd2a62312e2946285fac048a646a19d1a5d045624ac 1900 87262e94e503281962981354b5bf83fed320fa87297334eb549b2d47e0846a87
IMAGES
seed=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
reverse=5f8a39332db45618e267a36dab9a9f80f41416a55e65443a8e5887e2de51c8de
native_gate=9393c6ca9449230d9a69d8380c561883fb1f3af38935b3220847177dc1bb5a32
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
    # Check each complete mapping against the executable, in place.
    # Retain the two observed identities and the full 24-byte record.
    local first second
    cmp -i 0:8192 -n "$text" "$log" "$exe"
    cmp -i "$((text+24)):8192" -n "$text" "$log" "$exe"
    first=$(head -c "$text" "$log" | sha256sum)
    second=$(tail -c "$text" "$log" | sha256sum)
    first=${first%% *}
    second=${second%% *}
    [[ $first == "${code[$role]}" && $first == "$second" ]]
    dd if="$log" iflag=skip_bytes skip="$text" bs=24 count=1 status=none >"$log.record"
    [[ $(wc -c <"$log.record") == 24 ]]
    read -r status elapsed same < <(od -An -tu8 -j "$text" -N 24 -w24 --endian=little "$log")
    (( elapsed > 0 && elapsed <= 20000000000 ))
    [[ "$same" == 0 || "$same" == 1 ]]
    if [[ "$want" == 75 ]]; then
        [[ $status == 4294967295 && ! -s "$out" ]]
    else
        [[ $status == "$(wc -c <"$out")" && "$status" != 0 ]]
    fi
    if [[ "$role" == before || "$role" == after ]]; then
        if [[ "$role" == before ]]; then [[ $same == 0 ]]; else [[ $same == 1 ]]; fi
        printf '%s %s %s\n' "$role" "$src" "$same" >>scratch.txt
    elif [[ "$role" == admit && "$want" == 75 ]]; then
        [[ $same == 1 ]]
    fi
    printf '%s %s %s %s %s %s %s\n' "$role" "$out" "$text" "$first" "$second" "$status" "$same" >>readbacks.txt
    rm -- "$log"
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
# Replay the previously observed request order, including refusals.
# Replace only the seven products that contain this gate or its source.
count=0
changed=0
while read -r cpu name src out rc pin; do
    case "$out" in
        x64/admit|x64/again) want=$native_gate ;;
        arm/admit|arm/again|arm/regated) want=${image[admit]} ;;
        accepted/gate|returned/gate.copy) want=$(digest build/admit.v1) ;;
        *) want=$pin ;;
    esac
    if [[ $pin != "$want" ]]; then ((++changed)); fi
    case "$cpu" in
        a64) run_arm "$name" "$src" "$out" "$want" "$rc" ;;
        x64)
            case "$name" in
                compiler) exe=$seed ;;
                reverse) exe=$reverse ;;
                admit) exe=$native_gate ;;
                *) exit 69 ;;
            esac
            run_host "$name" "$src" "$out" "$want" "$exe" "$rc" ;;
        *) exit 69 ;;
    esac
    if [[ $pin == "$want" ]]; then cmp "$out" "$boot/$out"; fi
    ((++count))
done <"$boot/receipts.txt"
[[ $count == 104 && $changed == 7 && $(wc -l <receipts.txt) == 104 ]]
cmp build/admit.v1 accepted/gate
cmp build/admit.v1 returned/gate.copy
cmp arm/admit arm/again
cmp arm/admit arm/regated
cmp x64/admit x64/again

# Paired observation immediately before the source echo. The same edit
# returns refusal at b65, allowing the raw caller to observe all 1 MiB
# of output scratch while retaining zero published bytes.
probe() {
    local label=$1 source=$2 pin=$3
    sed '312,337c\  v560:u32 = const() {"value":4294967295}\n  ret(v560)' "$source" >"build/$label.probe"
    check "build/$label.probe" "$pin"
    run_arm k3 "build/$label.probe" "arm/$label" "${image[$label]}"
    run_host reverse "build/$label.probe" "arm/$label.again" "${image[$label]}" "$reverse"
    cmp "arm/$label" "arm/$label.again"
    for key in compiler gate gray.named gray.checked pack.checked unpack.checked alternate.checked; do
        run_arm "$label" "accepted/$key" "returned/$label.$key" "$empty" 75
    done
}
probe before input/previous.v1 ba2d49335c831a21099dc3f89599c74a4f10dcf07673f3a02090ed022b8e2492
probe after build/admit.v1 71eee7f37cc75188c19ac7e055ef2e889b3911914fcb8c305d7de62716ab5fd8
[[ $(wc -l <scratch.txt) == 14 && $(wc -l <receipts.txt) == 122 ]]
sha256sum input/* build/* arm/* x64/* accepted/* returned/* receipts.txt scratch.txt readbacks.txt >products.sha256
sha256sum --check --strict --quiet products.sha256
wc -l receipts.txt
sha256sum arm/admit x64/admit products.sha256 receipts.txt scratch.txt readbacks.txt
