#!/bin/bash
# Three generations, one compiler input. Executables are built from HIA source.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 5 ]] || { echo 'usage: build.sh ROOT SOURCES ALLOCATOR EMIT NEW_DIR' >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
src=$(realpath -e -- "$2")
allocator=$(realpath -e -- "$3")
compiler=$(realpath -e -- "$4")
mkdir -m 700 -- "$5"
cd -- "$5"
check() {
    local got
    got=$(sha256sum < "$1")
    [[ ${got%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
run() {
    timeout 60 prlimit --as=134217728 --core=0 --cpu=30 --stack=8388608 --fsize=2097152 \
        env -i PATH='' LC_ALL=C "./$1"
}
build() {
    run "$1" < "$2.hepta" > "$3"
    check "$3" "$4"
    chmod 500 "$3"
}
word() {
    local i v=$1
    for ((i=0;i<8;i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
install -m 500 "$compiler" initial
pin=e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77
check initial "$pin"
cp -- "$src"/{shared,small,normalize,gate4,admit,version,render,render-flat}.hepta .
cp -- "$allocator"/{emit,size}.hepta "$root/examples/hia_bootstrap/elf_static_linker.hepta" .
sed '1s/ native_filter_packer$/ selfhost_exec/' \
    "$root/examples/hia_bootstrap/native_filter_packer.hepta" > pack.hepta
patch --batch --fuzz=0 -s -o borrowed.hepta emit.hepta < "$here/borrowed.patch"
sha256sum --check --strict --quiet "$here/sources.sha256"
previous=initial
for d in g1 g2 g3; do
    mkdir "$d"
    build "$previous" shared "$d/emit" "$pin"
    cmp "$previous" "$d/emit"
    build "$d/emit" small "$d/restricted" adc1228c6ee25b1bc62ebce5da4004f8d4cdc792087ee399961190a38de44676
    build "$d/emit" emit "$d/hia-alloc" 3a9ec7f2207d52741af3c463020f53c5e9f4edf9d14d9f1568b5f7630aa8bc00
    build "$d/emit" borrowed "$d/hia-borrowed" 34586bd3fae773d8d34f07384692745b40832f967373d8b92f6b24738c61b4bd
    build "$d/emit" size "$d/size.o" a303460630f168e3e8b0262457864486f212f303e4644b8b90a8696c21b239e8
    build "$d/emit" elf_static_linker "$d/link.raw" 86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca
    build "$d/emit" pack "$d/packer" ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518
    { printf HIAALC01; word 1; } | run "$d/hia-alloc" > "$d/alloc.o"
    check "$d/alloc.o" 6eed00d4fa4a41a37824d4d862dfaf37a43b2ccee60a81aa479f17a55add8463
    { printf HIAFLT01; word "$(stat -c %s -- "$d/link.raw")"; cat "$d/link.raw"; } | run "$d/packer" > "$d/hia-link"
    check "$d/hia-link" 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
    chmod 500 "$d/hia-link"
    chmod 400 "$d/size.o" "$d/link.raw"
    if [[ "$d" != g1 ]]; then diff -qr g1 "$d"; fi
    previous="$d/emit"
done

# Rebuild the previous compact layout from HIA source for a bytewise control.
mkdir compact
build g3/restricted emit compact/hia-alloc fde4b4df73f4481cce3b4e24d989503ded73da02469098cb31dbd8f656f83c31
build g3/restricted pack compact/packer 058b877342228bed3e83196e96d1929f0b04ef5df61a477b25cf923a6eef4763
for name in hia-alloc packer; do
    delta=$(cmp -l "compact/$name" "g3/$name" || [[ $? == 1 ]])
    [[ $(printf '%s\n' "$delta" | awk '{print $1,$2,$3}') == $'245 60 120\n388 20 60' ]]
done
{ printf HIAALC01; word 1; } | run compact/hia-alloc | cmp - g3/alloc.o
{ printf HIAFLT01; word "$(stat -c %s -- g3/link.raw)"; cat g3/link.raw; } | run compact/packer | cmp - g3/hia-link
run g3/restricted < size.hepta | cmp - g3/size.o
run g3/restricted < elf_static_linker.hepta | cmp - g3/link.raw

# HIA frontends used to regenerate all test objects before linking.
mkdir front
build g3/emit gate4 front/admission_builder 71a5b3c75ba28914c7df7173b359585d48f5f99439255a449e8a7ded464f7e9c
build front/admission_builder admit front/admit4 12e40872a12922d424c49e6a928018755adfc6d9e60c1e68c8e0702a7f8b4869
build g3/restricted normalize front/normalize 536ff972fee27596831d678fcd90d4426db32d55d837184224ad42e528ef80a7
build g3/restricted render front/render ade4a5e88ee3fa37b27240601526c632d2a3f7b0c7ae91183c80fc22c52be319
build g3/emit render-flat front/render-flat 32694d991dc147858e5d513b059e32ac4d5023bd9bc294f30cffce3a69d8e46f
build g3/emit version front/version 11f5f48335a5e9c99dbccd80e909dddd7eb1c412a0680bee94fa44e18b830e3e
sha256sum g3/* front/* compact/* > products.sha256
rm -- initial
echo 'Three matching native generations and both startup profiles checked.'
