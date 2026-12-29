#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Continue a successful cold_word.sh run. The only program inputs are fixed.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
    echo "Usage on Linux x86-64: cold_rows.sh HEPTA_ROOT COLD_WORD_OUTPUT NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
seed=$(cd -P -- "$2" && pwd)
qemu=$(command -v qemu-aarch64 || command -v qemu-aarch64-static)
emulator=$(env -i LC_ALL=C "$qemu" --version)
[[ "$emulator" == "qemu-aarch64 version 10.2.1"* ]]

verify_bytes() {
    local value
    [[ -f "$1" && ! -L "$1" ]]
    value=$(sha256sum <"$1")
    if [[ "${value%% *}" != "$2" ]]; then
        printf 'identity mismatch %s %s\n' "$1" "${value%% *}" >&2
        exit 65
    fi
}
verify_bytes "$seed/products.sha256" de0e350aeed55e4ff269ddacece80f773b808adfa24b4c4e40c391db8af81c39
(cd "$seed" && sha256sum --check --strict --quiet products.sha256)
mkdir -m 700 -- "$3"
cd -P -- "$3"
mkdir input arm x64 packets generated calls results requests replies
cp -- "$seed"/images/{c3,normalizer,indenter,frontend} arm/
cp -- "$root"/examples/hia_bootstrap/{selfhost,assembly_v2_frontend}.hepta input/
cp -- "$here"/{word_input,word_adapter,gray8,channel,invert,weighted}.hepta input/
verify_bytes input/selfhost.hepta 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35
verify_bytes input/assembly_v2_frontend.hepta ef9a3980d0025299bddd42739472308ac8fea8a5c4cc0a233432a376d0bb09ad
verify_bytes input/word_input.hepta 4c4425b60e20e8dad0fd0071dc378808310df4f8b61ae90319839e771f93eae0
verify_bytes input/word_adapter.hepta 36058ecdf23431ca5967819314751f84a94f00f19d947fefefb25b82792f032a
verify_bytes input/gray8.hepta e90042bde9ee139248f6617b0eb8d9a5a9a2eb9ed23a1f3929fd6897bfde7e04
# Only select the existing standalone entry. No body edits.
sed '1s/ selfhost$/ selfhost_exec/' input/selfhost.hepta >input/x-compiler.hepta
sed '1s/ assembly_v2_frontend$/ selfhost_exec/' input/assembly_v2_frontend.hepta >input/x-normalizer.hepta
verify_bytes input/x-compiler.hepta e05dea693c85c7e6f5a9ebbb40019bd908893520e28c1cfddbc299ed87ff153e
verify_bytes input/x-normalizer.hepta fcda694d62698c58fffe6a8bfb569c5cf06d8aea4e1268368a1aa9fd985f935d
sed 's/const 32640$/const 32639/' input/gray8.hepta >input/wrong_rounding.hepta
sed 's/const 65280$/const 0/' input/gray8.hepta >input/invalid.hepta

empty=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
compiler=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
normalizer=536ff972fee27596831d678fcd90d4426db32d55d837184224ad42e528ef80a7
frontend=29e5aef17994f6ff9a428fb5fbb9d22fe4a12e7fc3a041ec6ee9561e2ee1b19e
adapter=2d2b429ce60bd9ea025ca9225196fe3a32da081bee61d1b38942c5bebd37389b

# Same private A64 observation protocol as cold_word.sh, including both
# reads of the mapped text and a complete refusal-output check.
observe_a64() {
    local engine=$1 src=$2 output=$3 size=$4 expected=$5
    local n text image body build=0 cap=1048576 area=1048576
    local status elapsed untouched request reply label count
    label=arm-${output//\//-}
    request=requests/$label
    reply=replies/$label
    case "$engine" in
        c3)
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
        cross)
            image=255bf46c353abf094175a6072e3abd12cc63a208cb1280294fa8eb871b9fb59b
            text=582352
            body=e3eacd46a78d51582c304bec62cc43c4629e357734114489e1d224ae2acc607b ;;
        adapter)
            image=b317ee4d5acedca67968b7677764809ee0bd3d595f83cc48830ff4d678e50faf
            text=68488
            body=c5d29025bbc208819354932af26de93fb80245e493805e3cb84ff96913ab28b4
            cap=32768
            area=4096 ;;
        gray8|channel|invert|weighted|wrong_rounding)
            [[ "$engine" == "$name" ]]
            image=$arm_id
            text=$arm_text
            body=$arm_body
            cap=8192
            area=8 ;;
        *) exit 66 ;;
    esac
    verify_bytes "arm/$engine" "$image"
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
    chmod 500 "arm/$engine"
    timeout -k 2 60 env -i LC_ALL=C "$qemu" "arm/$engine" <"$request" >"$reply"
    verify_bytes "arm/$engine" "$image"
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
        [[ "$untouched" == 1 ]]
        count=0
    fi
    [[ $(wc -c <"$reply") == $((2*text+24+count)) ]]
    dd if="$reply" iflag=skip_bytes,count_bytes skip=$((text+24)) count="$count" status=none >"$output"
    verify_bytes "$output" "$expected"
    printf 'a64 %s %s %s %s\n' "$engine" "$output" "$status" "$expected" >>receipts.txt
}

# x86-64 native HIA selfhost_exec stdin/stdout. Only the locked
# executables below and the current fixed leaf are invocable.
observe_x64() {
    local engine=$1 src=$2 output=$3 size=$4 expected=$5
    local image rc=0 wanted=0 count=$size label
    label=x-${output//\//-}
    case "$engine" in
        x0|x1|x2) image=$compiler ;;
        normalizer) image=$normalizer ;;
        frontend) image=$frontend ;;
        adapter) image=$adapter ;;
        gray8|channel|invert|weighted|wrong_rounding)
            [[ "$engine" == "$name" ]]
            image=$x_id ;;
        *) exit 66 ;;
    esac
    if [[ "$size" == 4294967295 ]]; then
        wanted=2
        count=0
    fi
    verify_bytes "x64/$engine" "$image"
    chmod 500 "x64/$engine"
    timeout -k 2 60 env -i LC_ALL=C "x64/$engine" <"$src" >"$output" 2>"replies/$label.stderr" || rc=$?
    verify_bytes "x64/$engine" "$image"
    [[ "$rc" == "$wanted" && ! -s "replies/$label.stderr" && $(wc -c <"$output") == "$count" ]]
    verify_bytes "$output" "$expected"
    printf 'x64 %s %s %s %s\n' "$engine" "$output" "$rc" "$expected" >>receipts.txt
}

# This bootstraps the earlier x64 seed from the pure-text c3 product.
observe_a64 c3 input/selfhost.hepta arm/cross 655360 255bf46c353abf094175a6072e3abd12cc63a208cb1280294fa8eb871b9fb59b
observe_a64 cross input/x-compiler.hepta x64/x0 628650 "$compiler"
observe_x64 x0 input/x-compiler.hepta x64/x1 628650 "$compiler"
observe_x64 x1 input/x-compiler.hepta x64/x2 628650 "$compiler"
cmp x64/x0 x64/x1
cmp x64/x1 x64/x2
observe_x64 x2 input/x-normalizer.hepta x64/normalizer 136580 "$normalizer"
observe_x64 normalizer input/word_input.hepta generated/frontend.x 45194 06327c1592c78f4470235e61c16c0f4f1159165fb4bc2329873ebdc856247bdc
cmp generated/frontend.x "$seed/outputs/frontend.compact"
observe_x64 x2 generated/frontend.x x64/frontend 45994 "$frontend"
observe_x64 normalizer input/word_adapter.hepta generated/adapter.x 56511 d11c4caf43b4af3e9b88e5bdc435bfda5e5eea48cf79c9e97a293633e416a7eb
observe_x64 x2 generated/adapter.x x64/adapter 70520 "$adapter"
observe_a64 normalizer input/word_adapter.hepta generated/adapter.a 56511 d11c4caf43b4af3e9b88e5bdc435bfda5e5eea48cf79c9e97a293633e416a7eb
cmp generated/adapter.a generated/adapter.x
observe_a64 indenter generated/adapter.a generated/adapter.v1 59151 4b0916170edf0671db23bc17faf793e96c4744ec6983a6d468f5f6d0edb38b52
observe_a64 c3 generated/adapter.v1 arm/adapter 131072 b317ee4d5acedca67968b7677764809ee0bd3d595f83cc48830ff4d678e50faf

# The source parser accepts the bad divisor, both HIA row adapters
# independently reject the bare IR and produce no program.
verify_bytes input/invalid.hepta 13401c73fd76d334e7dfedc03c6305c5998c2cc410a6cededee178df8a3f4e29
observe_a64 frontend input/invalid.hepta packets/invalid.a 464 0229be0032c0dc7c116a196cf3755ac4c77c0bcfc49f8b91f6b15f7544ea8d12
observe_x64 frontend input/invalid.hepta packets/invalid.x 464 0229be0032c0dc7c116a196cf3755ac4c77c0bcfc49f8b91f6b15f7544ea8d12
cmp packets/invalid.a packets/invalid.x
observe_a64 adapter packets/invalid.a generated/invalid.a 4294967295 "$empty"
observe_x64 adapter packets/invalid.x generated/invalid.x 4294967295 "$empty"

# Use low and high 32-bit halves so mawk never rounds large u64 inputs.
make_rows() {
    mawk -v test="$1" '
    function half(x, i) {
        for (i=0; i<4; ++i) {
            printf "%c",x%256
            x = int(x/256)
        }
    }
    function word(lo,hi) { half(lo); half(hi) }
    BEGIN {
        top = 4294967295
        if (test == "gray8") {
            word(0,0)
            for (i=0;i<255;++i)
                for (d=-1;d<=1;++d) word(i*65280+32640+d,0)
            word(16646400,0); word(16646401,0); word(top,0)
        } else if (test == "channel") {
            for (i=0;i<256;++i) word(2868969471+i*65536,0)
        } else if (test == "invert") {
            a[1]=1; a[2]=top; a[4]=top; ah[3]=33554432; ah[4]=top
            b[1]=1; b[2]=1437226410; b[3]=top; bh[3]=top
            c[1]=2309737967; ch[1]=19088743; c[2]=top; ch[2]=top
            for (i=0;i<5;++i) for (j=0;j<4;++j) for (k=0;k<3;++k) {
                word(a[i]+0,ah[i]+0); word(b[j]+0,bh[j]+0); word(c[k]+0,ch[k]+0)
            }
        } else if (test == "weighted") {
            for (i=0;i<256;++i) {
                word(i,0); word(17,0); word(255-i,0)
                word(201,0); word((7*i)%256,0); word(251,0)
            }
        } else if (test == "wrong_rounding") {
            word(32640,0)
        } else exit 67
    }'
}

while read -r name src_id; do
    read -r wire_bytes wire_id result_bytes result_id
    read -r packet_bytes packet_id row_bytes row_id
    read -r compact_bytes compact_id canonical_bytes canonical_id
    read -r x_bytes x_id arm_bytes arm_id arm_text arm_body
    verify_bytes "input/$name.hepta" "$src_id"
    make_rows "$name" >"calls/$name"
    [[ $(wc -c <"calls/$name") == "$wire_bytes" ]]
    verify_bytes "calls/$name" "$wire_id"
    observe_x64 frontend "input/$name.hepta" "packets/$name.x" "$packet_bytes" "$packet_id"
    observe_a64 frontend "input/$name.hepta" "packets/$name.a" "$packet_bytes" "$packet_id"
    cmp "packets/$name.x" "packets/$name.a"
    observe_x64 adapter "packets/$name.x" "generated/$name.x.v2" "$row_bytes" "$row_id"
    observe_a64 adapter "packets/$name.a" "generated/$name.a.v2" "$row_bytes" "$row_id"
    cmp "generated/$name.x.v2" "generated/$name.a.v2"
    observe_x64 normalizer "generated/$name.x.v2" "generated/$name.x" "$compact_bytes" "$compact_id"
    observe_a64 normalizer "generated/$name.a.v2" "generated/$name.a" "$compact_bytes" "$compact_id"
    cmp "generated/$name.x" "generated/$name.a"
    observe_a64 indenter "generated/$name.a" "generated/$name.v1" "$canonical_bytes" "$canonical_id"
    observe_x64 x2 "generated/$name.x" "x64/$name" "$x_bytes" "$x_id"
    observe_a64 c3 "generated/$name.v1" "arm/$name" "$arm_bytes" "$arm_id"
    { cat "calls/$name"; printf '!'; } >"calls/$name.invalid"
    observe_x64 "$name" "calls/$name.invalid" "results/$name.bad.x" 4294967295 "$empty"
    observe_a64 "$name" "calls/$name.invalid" "results/$name.bad.a" 4294967295 "$empty"
    observe_x64 "$name" "calls/$name" "results/$name.x" "$result_bytes" "$result_id"
    observe_a64 "$name" "calls/$name" "results/$name.a" "$result_bytes" "$result_id"
    cmp "results/$name.x" "results/$name.a"
done <<'WORDS'
gray8 e90042bde9ee139248f6617b0eb8d9a5a9a2eb9ed23a1f3929fd6897bfde7e04
6152 3f93c39e989606139143b90e0f72e7e6cdfde5f9467fac940133c96c60b74797 6152 83af1a3952fa22f16a82d6a943d139e895b49d029905430f732862879a7c2eb4
464 a51d36ac696a7ef7e4765dc146ab9ef8481fe3d36b8c54a7796b81dd5ede5913 2606 e8650c4824ff3fa3c2e095894120524eab9f378e599b66bd7cb3f9d78756c3e1
2499 405c7edf4976f2195a8301feff54bb483ff44abc878d8328a64ca5b574129d83 2615 8c7e693bcd6045fb1c2b44227ecef1c62c858ed2e024efec156eb269736f7c3b
3274 d5d6415e45d5e643d454413ca76c82083fb031f37e7e1e4c1687c7526718f6c6 65536 5986aac4d6af99783d8e29ae2b8629a686da44b15d17e6d5095aa9c562643eba 2540 84501fb46c9f19ba99554c1305d77702a909158e5780283de6ed1bb218e05388
channel 704c3697ca4ced309f0133cd932222006cfc77fd4d77293298330a3e5b033819
2048 0dfa8a3be1b3082e518b00b46835760537fd3561dc9d82d670b61abc6c2c6728 2048 bbd330b12e8159e117376ef24fa106413bc9fc18032a0d43e95c5dae5e47953f
320 e794d42d780176cd3f8f6b89d7e8337b9fecbc642611a79ba6e55f67a4e7c1dd 2380 3997731e670cce8dc394fcecdb5adf175be3eb1dc656bfa044f1194493e7a025
2273 fbd8efabc9dfa1f9e0ad4ad59db1c6cb0b14c598c957872f0faf907155ad94df 2377 1456fecb9e117e9865f581fe3b13c95539304b1a50b567853f2ed9151bf634fe
3157 3bf64a18eefa29856a6e9ae510a8c977e38ff6dbeccddaaed425036ba036705a 65536 758b5eea8bf679d7057f14085b234029697d0e2a265e03ab2c769fe83c2000ba 2424 dcf1378706af9aff61147d1a2f36fbaa68d6a07077ed2825daa288a38859768d
invert 4f2dd3452b86a5a9c8a650f092a94a05a490d66a35cfaa18355e129b8fe20593
1440 ea51c4e83b0e4fc32bad831c5333784c891659aaf533e696be8d987467377d36 480 0d612e504e73498a175efdf27b0e10a3adc8b514269aa7de49066462cee81372
464 7abdc4fba609f9f0d41d2e27ac97fcfcbde7ba8336a92e38576b0c5ec8dcff86 2696 45f26b3c361e5983a03440e5891abb3191493ff3374d01835a34f733ecccc65a
2595 ad6ae3dc58649a2106cfeafdc5a4d40dd06f9e006695b65447a2b97a5721fc84 2717 0dba65cc4bf769acb7f16c1c7bba92d087ca195ea7ad69640f1b750d3f5addf7
3356 e674d24e24899d0abab7dbd6a5c5c949f26767088efe6e7837312eeee3137932 65536 656e1e31e7a2bfeb55e5860dcf40b5f49cb166101d7b034a2db2ec9fcf71abb7 2684 8ab27ad04ae869847a22db6ee5e0876c30527a83f0baa2665fe34bfb2d8ba821
weighted e2a3e1df085b3d37b764681f1486a49c7b8d6d7ff81fd70c8704aae8be7ea208
12288 9be561bb50aacb7eb39093817c92123da9b28647221bf0c5905ba9467b8f8b39 2048 806b810e2fd64230540a45bdced4c7bf01c372f6a023bd2c77f7e203ee65a2ff
560 20a0dcb7e4e6f5913991fa9b74e90ac026f66d383727bf86091f4788f93ed408 3277 55bb6ce5c82509399caa7d07a5b716b7a73e5882f63af0d897316efbec2072e5
3156 08c3171e3a0f05a80243bb5b0f74049310eb06f31a505f34dbbfe60a75839bea 3310 45edec93216573735d5286f3e1e43aa6e804e167419d4e210054c06cdece1093
3756 80facc4c34ec2ff3979bdb84cde1de72a061e99e403a07234b31257604b11425 65536 96d338be58e2891233becb7ea33113e9e792704b61086ddf5272c355d5819441 3084 d8b2e2cdbf61927ca1d34014ca072f1b75e1d50c567aff42c39647be5571e577
wrong_rounding 031c081485c3cdb029afc3a82aff7230dfc7ea36ac749de7a8addb9551b04d1c
8 26a0efc05dc4eb415b86d8063652100a6ceb74ff62579a971b4f9ee0d7536cc3 8 af5570f5a1810b7af78caf4bc70a660f0df51e42baf91d4de5b2328de0e83dfc
464 f815f2b538eabab7f1c3f54b889b939f0565db1f48e778f4351b709bc1486a93 2606 da27013f90b845fd144413f70e5bdd6e138c2c50a5169b1d39c1c8b7f5169a65
2499 1ae6a019d81391c6191a7763d99de69c35673b0b1b572c4b6b63f04dc0a31aed 2615 b506d11e3a06b64163d02372c33b0dd290933a71a85f30224bc9689d082e2dca
3274 2149267cd4db64bf17a81b89d00a49ea32327ee6206cb30c90991e8af092c934 65536 c4ecfef6489b1623155c93b7911dd1925186b1596c7107857525d7067777717a 2540 b2903e083e800196a5971d4a3ee3a7707f3a4c2e540f04a63735ecfba69efd45
WORDS

# The positive set contains 769 + 256 + 60 + 256 rows. The changed
# source has its own 32640 witness: the positive case there returns 1.
cat results/{gray8,channel,invert,weighted}.x >results/positive.x
cat results/{gray8,channel,invert,weighted}.a >results/positive.a
cmp results/positive.x results/positive.a
verify_bytes results/positive.x f8890cfcf31b390f8775efb674d14d23143228687867872798b8e429227fa47c
[[ $(wc -c <results/positive.x) == 10728 ]]
[[ $(od -An -tu8 -j 16 -N 8 --endian=little calls/gray8) -eq 32640 ]]
[[ $(od -An -tu8 -j 16 -N 8 --endian=little results/gray8.x) -eq 1 ]]
[[ $(od -An -tu8 -N 8 --endian=little results/wrong_rounding.a) -eq 0 ]]
[[ $(wc -l <receipts.txt) == 81 ]]
sha256sum input/* arm/* x64/* packets/* generated/* calls/* results/* requests/* receipts.txt >products.sha256
sha256sum --check --strict --quiet products.sha256
verify_bytes receipts.txt 7385d8794ea0e8a0487c27f823e08cc5981631f8c7a1972a4cd0b3981ada0d74
verify_bytes products.sha256 a05177022ec8ea1d8fddea3ad082284733ea5e02d88019c553a455b49a133fef
sha256sum x64/x2 results/positive.x products.sha256 receipts.txt
