#!/bin/bash
# One exact JSON fixture through admission, emission, allocation and static link.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 ]] || { echo 'usage: example.sh ROOT BUILD NEW_DIR' >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
build=$(realpath -e -- "$2")
(cd "$build" && sha256sum --check --strict --quiet "$here/products.sha256")
mkdir -m 700 -- "$3"
cd -- "$3"
run() {
    timeout 30 prlimit --as=134217728 --core=0 --cpu=15 --stack=8388608 --fsize=2097152 \
        env -i PATH='' LC_ALL=C "$build/$1"
}
word() {
    local i v=$1
    for ((i=0;i<8;i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
blob() {
    word "$(stat -c %s -- "$1")"
    cat -- "$1"
}
cp "$root/examples/hia_program/capability_lifecycle.hepta" source.hepta
echo '73c4bbdefd23185f40b23b5fbb362e09a3c3b465c58ae9498fbe86626d6fd46d  source.hepta' | sha256sum -c --quiet
run front/admit4 < source.hepta > status
[[ ! -s status ]]
run front/version < source.hepta > promoted
cmp source.hepta promoted
run front/admit4 < promoted > status
[[ ! -s status ]]
run front/render-flat < promoted | run front/normalize > assembly
{
    printf 'HBE1\000\000\020\000exports(lifecycle)\n'
    cat assembly
} | run g3/emit > lifecycle.o
echo 'cd1652a88d0821e35ae550b2304214f9f72eb66054e11f466ef6f65ba5e301b3  lifecycle.o' | sha256sum -c --quiet
{
    printf HIAALC01
    for value in 2 1 1 9 4 0 0 0 0; do word "$value"; done
    printf lifecycle
} | run g3/hia-alloc > probe.o
echo 'fd36ef25f519d814d4862ba77bda8d84d21dcab789cd9c266709e3a6c545c4b4  probe.o' | sha256sum -c --quiet
{
    printf HIALNK01
    word 4; word 9; word 0; printf hia_probe
    for obj in probe.o lifecycle.o "$build/g3/alloc.o" "$build/g3/size.o"; do blob "$obj"; done
} | run g3/hia-link > lifecycle.elf
echo 'd1aef4d2f764edac0eef1b496a86d9a64c39b53e4f6542fad57e47c265a94819  lifecycle.elf' | sha256sum -c
