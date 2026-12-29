#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Only the pinned text inputs are accepted. Run entirely in a new private
# directory. No existing compiler, Python, host linker or device client.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 ]]; then
    echo "Usage: cold_word.sh HEPTA_ROOT NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
qemu=$(command -v qemu-aarch64 || command -v qemu-aarch64-static)
emulator=$(env -i LC_ALL=C "$qemu" --version)
[[ "$emulator" == "qemu-aarch64 version 10.2.1"* ]]
mkdir -m 700 -- "$2"
cd -P -- "$2"
mkdir input images requests replies outputs
cp -- "$root"/experiments/hia_a64_awk/{lower,machine}.awk input/
cp -- "$root/experiments/hia_a64_cold/cold.hepta" input/
cp -- "$root/examples/hia_bootstrap/assembly_v2_frontend.hepta" input/
cp -- "$here"/{word_indent,word_input,native_a64,gray8}.hepta input/
verify_bytes() {
    local value
    value=$(sha256sum -- "$1")
    if [[ "${value%% *}" != "$2" ]]; then
        printf 'identity mismatch %s %s\n' "$1" "${value%% *}" >&2
        exit 65
    fi
}
verify_bytes input/lower.awk ecd181601ae90e4338e1ebfdd83bba68fe274eee7e750db06217a5448e587f3e
verify_bytes input/machine.awk 8767ee9e9b4eeaa8c4b4c0821d23ef052dd0e6a85a5c160d70be19ed7ddfbdda
verify_bytes input/cold.hepta ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6
verify_bytes input/assembly_v2_frontend.hepta ef9a3980d0025299bddd42739472308ac8fea8a5c4cc0a233432a376d0bb09ad
verify_bytes input/word_indent.hepta eacf6e7bbe2e2ca627266ef36baf3de656d78fe742ab87d5582f6c094dc49aff
verify_bytes input/word_input.hepta 4c4425b60e20e8dad0fd0071dc378808310df4f8b61ae90319839e771f93eae0
verify_bytes input/native_a64.hepta edd45c688002f2f6a068016e462f616644a643aecd1ccc9af36cf0bef838c0c7
verify_bytes input/gray8.hepta e90042bde9ee139248f6617b0eb8d9a5a9a2eb9ed23a1f3929fd6897bfde7e04
sha256sum input/* >sources.sha256
mawk -f input/lower.awk input/cold.hepta >translated.awk
verify_bytes translated.awk 8635c9939c0e406167c6268f7cec7b05f95de61a5acd4c74ed7578cbdd7a42a1
timeout -k 2 120 mawk -v proof=steps -f input/machine.awk -f translated.awk input/cold.hepta >images/c0
verify_bytes steps cfeac3bb95c357fcfcfc5ac4f0ccbfc88e5e3b03082aa6a0d5fc8924eee1fdbb

# Each invocation has one binary observation request. Retain the request,
# complete reply, both mapped text readbacks and checked result on disk.
observe_fixed() {
    local engine=$1 src=$2 output=$3 size=$4 expected=$5
    local n text image body build=0 cap=1048576 area=1048576
    local status elapsed untouched request reply label count
    label=${output##*/}
    request=requests/$label
    reply=replies/$label
    case "$engine" in
        c[0-3])
            image=4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f
            text=272408
            body=168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5
            build=1 ;;
        normalizer)
            image=b3858aefb812a1d9e5a9a8908bc57a1c28594b0682a6c9b023dfa8451738b293
            text=120864
            body=4b522f8f92e27cb70335cdfb617eaa0ab0a233a52f94c0b7e0fdbfb546b08802 ;;
        indenter)
            image=b3dae14c20baa6380bff654549b29a0b445f67e30d6d3293700241cf0e5a4480
            text=3700
            body=3d08097fd2096207a186197a1208f2e50eac05abd20ded55fd4fa739f7e07be3 ;;
        frontend)
            image=361034f024472ff065f6afba2bd2b5c9837b7813a30d41d92a4aef82458aa8bf
            text=45272
            body=7d58be56c6b4a258ee5ecb3622800fee72a4161db386e79780c019f4f28a2253
            cap=8192
            area=4096 ;;
        emitter)
            image=28aa8205cac73a4f8f02c3e451e006a5e8cd0fb914df996d3a2aadffc160cdf8
            text=52356
            body=7cbe51b060c6291de53562c72be240d0f8597200506c40f979450db028fd0f31
            cap=8192
            area=4096 ;;
        *) exit 66 ;;
    esac
    verify_bytes "images/$engine" "$image"
    n=$(wc -c <"$src")
    mawk -v src="$n" -v build="$build" -v cap="$cap" -v area="$area" '
    function little(x,n) {
        while (n-- > 0) {
            printf "%c",x%256
            x = int(x/256)
        }
    }
    BEGIN {
        little(1,4)
        little(src+40*build,4)
        little(cap,4)
        little(area,4)
        little(0,8)
        if (build) {
            printf "HIA64CF1"
            little(0,24)
            little(src,8)
        }
    }' >"$request"
    cat "$src" >>"$request"
    if [[ "$src" == input/cold.hepta ]]; then
        verify_bytes "$request" 9d29e213ff081401f6d3385e92c5fea9fb977eabea36a96ee26fe58a3a4f3c85
    fi
    chmod 500 "images/$engine"
    timeout -k 2 60 env -i LC_ALL=C "$qemu" "images/$engine" <"$request" >"$reply"
    verify_bytes "images/$engine" "$image"
    head -c "$text" "$reply" >"$reply.before"
    tail -c "$text" "$reply" >"$reply.after"
    verify_bytes "$reply.before" "$body"
    cmp "$reply.before" "$reply.after"
    read -r status elapsed untouched < <(od -An -tu8 -j "$text" -N 24 -w24 --endian=little "$reply")
    [[ "$status" == "$size" ]]
    [[ "$untouched" == 0 || "$untouched" == 1 ]]
    (( elapsed > 0 && elapsed <= 20000000000 ))
    count=$size
    if [[ "$size" == 4294967295 ]]; then
        count=0
    fi
    [[ $(wc -c <"$reply") == $((2*text+24+count)) ]]
    dd if="$reply" iflag=skip_bytes,count_bytes skip=$((text+24)) count="$count" status=none >"$output"
    verify_bytes "$output" "$expected"
    printf '%s %s %s %s\n' "$engine" "$label" "$status" "$expected" >>receipts.txt
}

image=4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f
verify_bytes images/c0 "$image"
for gen in 1 2 3; do
    observe_fixed "c$((gen-1))" input/cold.hepta "images/c$gen" 327680 "$image"
    cmp images/c0 "images/c$gen"
done

# Each compiler input is text. The two word tools start with their exact
# v2 author sources. Feed both actual HIA translations into the compiler.
observe_fixed c3 input/assembly_v2_frontend.hepta images/normalizer 131072 b3858aefb812a1d9e5a9a8908bc57a1c28594b0682a6c9b023dfa8451738b293
observe_fixed c3 input/word_indent.hepta images/indenter 65536 b3dae14c20baa6380bff654549b29a0b445f67e30d6d3293700241cf0e5a4480
observe_fixed normalizer input/word_input.hepta outputs/frontend.compact 45194 06327c1592c78f4470235e61c16c0f4f1159165fb4bc2329873ebdc856247bdc
observe_fixed indenter outputs/frontend.compact outputs/frontend.v1 47494 3350b7e261299c016e6c86d18f63beec1afaf22e82384667b94736b001d6a173
observe_fixed normalizer input/native_a64.hepta outputs/emitter.compact 56426 628381e0de438e6c9d989a6f00038873bfb6e444f154cc3b7958b6ed01d52403
observe_fixed indenter outputs/emitter.compact outputs/emitter.v1 59374 af03d59d0d1714b25c71fd08b9341f4eb4bbb3cb46a5bc3e878832dad1842cd5
observe_fixed c3 outputs/frontend.v1 images/frontend 65536 361034f024472ff065f6afba2bd2b5c9837b7813a30d41d92a4aef82458aa8bf
observe_fixed c3 outputs/emitter.v1 images/emitter 65536 28aa8205cac73a4f8f02c3e451e006a5e8cd0fb914df996d3a2aadffc160cdf8

# Raw text, five object targets and a one-member COFF library.
while read -r mode packet_size packet_pin result_size result_pin; do
    {
        if [[ "$mode" != 0 ]]; then
            printf '%s\n' "$mode"
        fi
        cat input/gray8.hepta
    } >"outputs/source.$mode"
    observe_fixed frontend "outputs/source.$mode" "outputs/packet.$mode" "$packet_size" "$packet_pin"
    observe_fixed emitter "outputs/packet.$mode" "outputs/product.$mode" "$result_size" "$result_pin"
done <<'EXPECTED'
0 464 a51d36ac696a7ef7e4765dc146ab9ef8481fe3d36b8c54a7796b81dd5ede5913 208 c9cc88ed47f6451d4b916e54192f0f3984bcbb64a6499912bef8377ee38baadb
1 485 71a94bf1e6f151ac5dee34d7526531d0c5a25c65876504b3b0561626d146062d 888 4e1a226fb382fda605611ba006ede135a25b588b8974033800d80bf975deeebf
2 485 0cd480f428c6479afa4de331a846bf0eb7c7aa85db81085794464f642d148b83 552 4f70aa62a1ca4953b5385230717f9ff9fb19163a98f46fd5ab46eefe1d1566f6
3 485 a9249f751746f3afb3496139a2d499b632a5388c82f8ea12b21302e110b62f9e 552 e29be07b89055e1ea5cd8d10b89fe0da30faaf0bec107ce42ec70eaa5c6a4293
4 485 2990091530dc48c365d5fdf146776f24faa2ae721840aeb8ff8d008e5c627915 552 bf128247ce793e0c7b0ba758ccc71990ef33582a98a6bdcb565cbd7bec5c4d21
5 485 ba5e79022527cc0220dd6487a4a703223872811ba24d4cf349abb2a8052f72c6 290 1dcafbe60467018326df80b24e71ce9b7a097a200ab262e61e85b3368f33d582
6 485 e0a9a9ac6e47cb5d859368ab724a68c5a6ab76066c5f18a2358f52ce32b2c4fc 512 2add4735be24fbee3d16fc1d208faffcb09838c7af20a399fbfb56740f229fb1
EXPECTED

# Distinguish parser refusal from an actual well-formed packet with zero
# divisor, rejected only in the emitter. Neither rejection may leak a body.
empty=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
printf 'broken\n' >outputs/broken
observe_fixed frontend outputs/broken outputs/parser-refusal 4294967295 "$empty"
{
    printf '1\n'
    sed 's/const 65280$/const 0/' input/gray8.hepta
} >outputs/zero
verify_bytes outputs/zero a826824b440f3bd7679eb6218b6a75f48a3ec838940156ed49afe1a635e24813
observe_fixed frontend outputs/zero outputs/zero-packet 485 27f3f9916a949024d00ba1c23dff896bb442a1577b4f5d363407d4079f33845e
observe_fixed emitter outputs/zero-packet outputs/emitter-refusal 4294967295 "$empty"
observe_fixed frontend input/gray8.hepta outputs/again-packet 464 a51d36ac696a7ef7e4765dc146ab9ef8481fe3d36b8c54a7796b81dd5ede5913
observe_fixed emitter outputs/again-packet outputs/again-product 208 c9cc88ed47f6451d4b916e54192f0f3984bcbb64a6499912bef8377ee38baadb
cmp outputs/packet.0 outputs/again-packet
cmp outputs/product.0 outputs/again-product
[[ $(wc -l <receipts.txt) == 30 ]]
sha256sum --check --strict --quiet sources.sha256
sha256sum images/* outputs/* requests/* steps translated.awk receipts.txt >products.sha256
sha256sum --check --strict --quiet products.sha256
cat steps
sha256sum products.sha256 receipts.txt
