#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Build the three-MiB HIA caller and check the 62 pinned role sources.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
    echo 'Usage on Linux x86-64: wide_check.sh HEPTA_A3 CHECK_ONLY_OUTPUT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
boot=$(cd -P -- "$2" && pwd)
qemu=$(command -v qemu-aarch64 || command -v qemu-aarch64-static)
emulator=$(env -i LC_ALL=C "$qemu" --version)
[[ $emulator == 'qemu-aarch64 version 10.2.1'* ]]
mkdir -m 700 -- "$3"
cd -P -- "$3"
mkdir input arm x64 build slot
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

check "$boot/products.sha256" d6d84293b289992404bea44e6ba0a29c53335e6cbf1246d5d167e33aa55e3cbf
(cd "$boot" && sha256sum --check --strict --quiet products.sha256)
cp -- "$boot"/arm/{k3,cross} arm/
cp -- "$boot"/x64/{compiler,reverse} x64/
cp -- "$boot/arm/admit" arm/narrow
cp -- "$boot/input/checked.hepta" input/
cp -- "$root"/experiments/hia_wide_direct/{shim,wide,bounded,selector}.hepta input/
cp -- "$root/experiments/hia_wide_direct/native.list" input/
cp -- "$root/experiments/hia_a64_cli/subjects.json" input/
cp -- "$here"/{wide_admit,wide_runner}.diff input/
check input/native.list f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0
check input/subjects.json c2232286905ebf91795d99512c2557f3ccd3565f2f1c19b036bc7c822940c60c
check input/shim.hepta 07f3e90b90fbf65431038b109bf10eb24a9bee8a7e40a1a5ad1cbdbf20fab115
check input/wide.hepta 824353e704e0958f0202f07780858cfcf25e6f2e10d76a104cc44681658b9ace
check input/bounded.hepta e2283720b88f52068e0b82ca4741f6efff5f346848fc4fabadc523b1f2a9b569
check input/selector.hepta 31c073f9dbf2cfeca72b3468debeb08fceedfc7a5851e5184e305255675929b8
check input/checked.hepta bf9a36263df5f69a0dd2e392af052fdae1ba328e455e56c0e1e5166f3dc58771
check input/wide_admit.diff fb46f9d60e99781241236050d56d107d5931cdb39c70ef3717b3a1560deafa4e
check input/wide_runner.diff 713e1dfad6aec1537cb900f03bfc663c0aa29bf9c0502899ef556d3467201a8c
apply_hia() {
    mawk -v count="$1" '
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
    if(hunks!=count) exit 60
    if ((FNR+1) in insert) printf "%s",insert[FNR+1]
}
' "$2" "$3" >"$4"
}
apply_hia 4 input/wide_runner.diff input/checked.hepta build/runner.hepta
apply_hia 9 input/wide_admit.diff input/bounded.hepta build/wide_admit.v1
sed '1s/ native64_cli$/ selfhost_exec/' build/runner.hepta >build/runner-x.v1
check build/runner.hepta bc5ebbf3ce37f2e64579f572b6f447d062e27a6e9f738208dbd76775582e1b02
check build/runner-x.v1 d7f80f533e38a7205c06d28da8fcd253517d3c7dad62b25887b93d830b4a0fd0
check build/wide_admit.v1 bb2a7b61f6eebaee6adc770f70acd675e8a851c31787aa29d2b260e6a234c905

# Keep the complete image identity separate from its executable text.
declare -A pins sizes code
while read -r role pin length body; do
    pins[$role]=$pin
    sizes[$role]=$length
    code[$role]=$body
done <<'IMAGES'
arm/k3 f7297cd68687f432b5a62e339fa725084631c5735e7e88d50882cb7417b76d43 275312 a04870d2740c66b30fe3090394a26b31d43177594075337e7916971a2d0ed182
arm/cross 2d70637c87315bc459fd4e535d180b27d8d42ea9b72f8cd978c2c55c3f0a66bb 582352 e3eacd46a78d51582c304bec62cc43c4629e357734114489e1d224ae2acc607b
arm/narrow dce0dd29a128432552f0f17da80b35583a9df0ced962ed39c03df25ba9b33b32 581904 862e40f9e2f65d611ca2ac70314bc506471972dc3997f47c0a428e9f9ef64884
arm/runner 17ad39189b8f865557e6d261f5d019834f4826c282d27137efc387a25c7fea03 275312 9db140ae645ef5583a9a4d409abccd604994ab5ec0566dc4b3a45bbde3b90e03
arm/wide 0f4fc3a3b27124699449d4cb4790beb4918943819ddfef40ece65067ca14907b 582400 1371e63cdac7301018912f65bf6cb3a61c4e1bdc4f45a0ef023f3dd4339cb5f6
arm/bounded 1adbfcf20fb6a2a9c69bcf8ff2649c6ad3cf322ae14b99d192ea54eae8e8d58f 593044 f3c43543055c5ed48a09a7eec20deda11585c9d9ed1d2a77ff2f49e3d61b235b
arm/admit 7edf5c9773d3da4ceac934861a83a3b0e128309e4c21ce4017ddf7e34f1f58d6 592596 aef48313e965d210ba04585f7da13326d91098ed78b707a1a99cfdbfbf02a942
arm/shim 543b5009e2a5f4d6d09d436785401a3f82045c28c1443f7e5fb12311fedd1536 582352 f426f80a30e1a884a30e560c6f72922759683397697f48eded9f9d1d69be037e
arm/selector f04c8a2be1f8ca20063ad87df9bb7c1ab5ced102ccd6853dd7955b60973418b7 16580 143ac405911bd30dcd19b0e76d5e80ccf9466a3a16756dd7d422d69a174d48e3
x64/compiler 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
x64/reverse 5f8a39332db45618e267a36dab9a9f80f41416a55e65443a8e5887e2de51c8de
x64/shim 25a653359c875911ae311ac1d58ea08ba1acf3ffda9e1b0663b0d0aef17e44d6
x64/wide 9febe86a9f15b947bffd0a7a0a758b2e9c748c0fe2a20f20a48b48cca33f5b18
x64/bounded f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501
x64/runner 8846c251f05f2ef2f3638c8146b4532e79a9d3d42af519fcd07148fa242d71e3
x64/selector bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815
x64/admit d664a31f77fb57d3f503abcd6be0f8a0be57733108ace99c21889f306006a42e
IMAGES
empty=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855

# Run only pinned tool images. Leave every generated role file as data.
subject=bootstrap
task=build
run() {
    local exe=$1 src=$2 out=$3 expected=$4 want=${5:-0}
    local bytes prefix suffix rc=0 status=- elapsed same=- length=0
    local log=slot/capture
    check "$exe" "${pins[$exe]}"
    chmod 500 "$exe"
    if [[ $exe == arm/* ]]; then
        timeout -k 2 60 env -i LC_ALL=C "$qemu" "$exe" --audit <"$src" >|"$out" 2>|"$log" || rc=$?
    else
        timeout -k 2 60 env -i LC_ALL=C "$exe" <"$src" >|"$out" 2>|"$log" || rc=$?
    fi
    if [[ $rc != "$want" ]]; then
        printf '%s %s %s returned %s, expected %s\n' "$subject" "$task" "$exe" "$rc" "$want" >&2
        exit 67
    fi
    check "$exe" "${pins[$exe]}"
    check "$out" "$expected"
    bytes=$(wc -c <"$out")
    if [[ $exe == arm/* ]]; then
        length=${sizes[$exe]}
        [[ $(wc -c <"$log") == $((2*length+24)) ]]
        cmp -i 0:8192 -n "$length" "$log" "$exe"
        cmp -i "$((length+24)):8192" -n "$length" "$log" "$exe"
        read -r status elapsed same < <(od -An -tu8 -j "$length" -N 24 -w24 --endian=little "$log")
        (( elapsed > 0 && elapsed <= 20000000000 ))
        [[ $same == 0 || $same == 1 ]]
        if [[ $rc == 0 ]]; then
            [[ $status == "$bytes" && "$status" != 0 ]]
        else
            [[ $rc == 75 && $bytes == 0 && $same == 1 ]]
            [[ $status == 4294967295 || $status == 4294967294 ]]
        fi
        prefix=$(head -c "$length" "$log" | sha256sum)
        suffix=$(tail -c "$length" "$log" | sha256sum)
        [[ ${prefix%% *} == "${code[$exe]}" && $prefix == "$suffix" ]]
        printf '%s %s %s %s %s %s\n' "$subject" "$task" "$exe" "$length" "${prefix%% *}" "${suffix%% *}" >>readbacks.txt
    else
        [[ ! -s "$log" ]]
    fi
    printf '%s %s %s %s %s %s %s %s %s\n' "$subject" "$task" "$exe" "$(digest "$src")" "$rc" "$status" "$same" "$bytes" "$expected" >>receipts.txt
}
pair() {
    local src=$1 image=$2 left=$3 right=$4
    task=$image
    run "$left" "$src" "$image" "${pins[$image]}"
    run "$right" "$src" slot/comparison "${pins[$image]}"
    cmp "$image" slot/comparison
}
pair build/runner.hepta arm/runner arm/k3 x64/reverse
pair build/runner-x.v1 x64/runner arm/cross x64/compiler
for name in selector shim; do
    pair "input/$name.hepta" "arm/$name" arm/k3 x64/reverse
    pair "input/$name.hepta" "x64/$name" arm/cross x64/compiler
done
pair input/wide.hepta arm/wide arm/runner x64/runner
pair input/wide.hepta x64/wide arm/shim x64/shim
pair input/bounded.hepta arm/bounded arm/runner x64/runner
pair input/bounded.hepta x64/bounded arm/wide x64/wide
pair build/wide_admit.v1 arm/admit arm/runner x64/runner
pair build/wide_admit.v1 x64/admit arm/bounded x64/bounded

# Gate the new assembly and require both images to reproduce from it.
task=regenerate
run arm/admit build/wide_admit.v1 build/accepted "$(digest build/wide_admit.v1)"
cmp build/wide_admit.v1 build/accepted
run arm/runner build/accepted slot/comparison "${pins[arm/admit]}"
cmp arm/admit slot/comparison
run arm/bounded build/accepted slot/comparison "${pins[x64/admit]}"
cmp x64/admit slot/comparison
run arm/bounded input/bounded.hepta slot/comparison "${pins[x64/bounded]}"
cmp x64/bounded slot/comparison
run arm/wide input/wide.hepta slot/comparison "${pins[x64/wide]}"
cmp x64/wide slot/comparison

# This is an extractor for the pinned one-line inventory only.
mawk -F'"' 'BEGIN {RS="]"} $2 ~ /^role-/ {
    if (length($4)!=64 || length($10)!=64) exit 60
    print substr($2,6), $4, $10
    ++n
} END {if (n!=62) exit 60}' input/subjects.json >build/arm.list
declare -A sources products
while read -r name source image; do
    sources[$name]=$source
    products[$name]=$image
done <build/arm.list

count=0
metered=0
unchanged=0
while read -r subject profile source flat object; do
    [[ $subject =~ ^[a-z0-9_]+$ && ${sources[$subject]} == "$source" ]]
    file="$root/examples/hia_bootstrap/$subject.hepta"
    check "$file" "$source"
    task=original
    if [[ $profile == HBR1 || $subject == agent_response_schema ]]; then
        run arm/narrow "$file" slot/refusal "$empty" 75
    else
        run arm/narrow "$file" slot/narrow "$source"
        cmp "$file" slot/narrow
        ((++unchanged))
    fi
    case "$profile" in
        ordinary) fm=f om=o tag= ;;
        HBR1)
            # Both untagged requests must still fail.
            run arm/admit "$file" slot/refusal "$empty" 75
            run x64/admit "$file" slot/refusal "$empty" 2
            fm=F om=O tag=HBR1
            ((++metered)) ;;
        *) exit 69 ;;
    esac
    arm_pin=unavailable
    for task in "$fm" "$om"; do
        { printf '%s' "$task"; cat "$file"; } >|slot/input
        # Independent byte check for the selector. The actual request
        # passed forward always comes from the AArch64 HIA tool.
        if [[ $task == "$fm" ]]; then
            { printf '%s' "$tag"; cat "$file"; } >|slot/wanted
            target=$flat
        else
            { printf '%s' "$tag"; sed '1s/ [^ ]*$/ selfhost_elf/' "$file"; } >|slot/wanted
            target=$object
        fi
        requested=$(digest slot/wanted)
        run arm/selector slot/input slot/request "$requested"
        run x64/selector slot/input slot/comparison "$requested"
        cmp slot/wanted slot/request
        cmp slot/request slot/comparison
        run arm/admit slot/request slot/accepted "$requested"
        run x64/admit slot/request slot/comparison "$requested"
        cmp slot/request slot/accepted
        cmp slot/accepted slot/comparison
        run arm/bounded slot/accepted slot/product "$target"
        run x64/bounded slot/accepted slot/comparison "$target"
        cmp slot/product slot/comparison
        if [[ $task == f ]]; then
            # Preserve the ordinary profile. HBR1 is specific to the
            # metered x86-64 calling convention and must retain its tag.
            arm_pin=${products[$subject]}
            run arm/k3 slot/accepted slot/application "$arm_pin"
        fi
    done
    printf '%s %s %s %s %s %s\n' "$subject" "$profile" "$source" "$flat" "$object" "$arm_pin" >>corpus.txt
    ((++count))
done <input/native.list
[[ $count == 62 && $unchanged == 58 && $metered == 3 ]]
subject=bootstrap
task=recovery
run arm/admit input/checked.hepta slot/accepted "$(digest input/checked.hepta)"
cmp input/checked.hepta slot/accepted
run arm/k3 slot/accepted slot/product "${pins[arm/k3]}"
cmp arm/k3 slot/product
[[ $(wc -l <receipts.txt) == 902 && $(wc -l <readbacks.txt) == 515 ]]
check corpus.txt fc377661ef829020d9382c14c7fd495004d66954a46bac7279d35bfd76143138
sha256sum input/* build/* arm/* x64/* receipts.txt readbacks.txt corpus.txt >products.sha256
sha256sum --check --strict --quiet products.sha256
wc -l receipts.txt readbacks.txt corpus.txt
sha256sum arm/runner arm/admit x64/admit receipts.txt readbacks.txt corpus.txt products.sha256
