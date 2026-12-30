#!/bin/bash
# Rebuild from checked HIA sources. No example binary is executed.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
[[ $# == 3 || $# == 4 ]] || { echo 'usage: build.sh ROOT SEED NEW_DIR [LIFECYCLE_OBJECT]' >&2; exit 64; }
dir=$(dirname -- "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
if [[ $# == 4 ]]; then fixture=$(realpath -e -- "$4"); fi
mkdir -m 700 -- "$3"
cd -- "$3"

require_hash() {
    local got
    got=$(sha256sum < "$1")
    [[ ${got%% *} == "$2" ]] || { echo "identity mismatch in $1" >&2; exit 1; }
}
word() {
    local v=$1 i
    for ((i=0; i<8; i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
blob() {
    word "$(stat -c %s -- "$1")"
    cat -- "$1"
}
run() {
    timeout 15 prlimit --as=134217728 --core=0 --cpu=8 --stack=8388608 --fsize=2097152 \
        env -i PATH='' LC_ALL=C "$1"
}

cp -- "$seed" seed
cp -- "$dir/emit.hepta" "$dir/size.hepta" "$root/examples/hia_bootstrap/elf_static_linker.hepta" .
sed '1s/ native_filter_packer$/ selfhost_exec/' \
    "$root/examples/hia_bootstrap/native_filter_packer.hepta" > pack.hepta
require_hash seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
require_hash emit.hepta 2736edbffba8b1b4a92ecdc9217492e165cc447e585112ac28dbffdabbfb1494
require_hash size.hepta 3b54236e10b9fd5fda442a870fe8973e441c611f7b22f1d3531836a69123398d
require_hash elf_static_linker.hepta 39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f
require_hash pack.hepta 325257b818ed07388b10ce6c8832f3c4df4caa22df8f95778ccab83e4500a3c7
chmod 500 seed
run ./seed < size.hepta > size.o
run ./seed < emit.hepta > hia-alloc
run ./seed < elf_static_linker.hepta > link.raw
run ./seed < pack.hepta > packer
require_hash size.o a303460630f168e3e8b0262457864486f212f303e4644b8b90a8696c21b239e8
require_hash hia-alloc fde4b4df73f4481cce3b4e24d989503ded73da02469098cb31dbd8f656f83c31
require_hash link.raw 86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca
require_hash packer 058b877342228bed3e83196e96d1929f0b04ef5df61a477b25cf923a6eef4763
chmod 500 hia-alloc packer
{ printf HIAFLT01; blob link.raw; } | run ./packer > hia-link
{ printf HIAALC01; word 1; } | run ./hia-alloc > alloc.o
require_hash hia-link 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
require_hash alloc.o 6eed00d4fa4a41a37824d4d862dfaf37a43b2ccee60a81aa479f17a55add8463
chmod 500 hia-link

if [[ $# == 4 ]]; then
    cp -- "$fixture" lifecycle.o
    require_hash lifecycle.o cd1652a88d0821e35ae550b2304214f9f72eb66054e11f466ef6f65ba5e301b3
    {
        printf HIAALC01
        for value in 2 1 1 9 4 0 0 0 0; do word "$value"; done
        printf lifecycle
    } | run ./hia-alloc > probe.o
    require_hash probe.o fd36ef25f519d814d4862ba77bda8d84d21dcab789cd9c266709e3a6c545c4b4
    {
        printf HIALNK01
        word 4; word 9; word 0; printf hia_probe
        for obj in probe.o lifecycle.o alloc.o size.o; do blob "$obj"; done
    } | run ./hia-link > lifecycle.elf
    require_hash lifecycle.elf d1aef4d2f764edac0eef1b496a86d9a64c39b53e4f6542fad57e47c265a94819
fi
sha256sum alloc.o size.o hia-link hia-alloc
