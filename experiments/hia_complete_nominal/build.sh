#!/bin/bash
# HIA assembles, wraps, links and then assembles itself. Shell handles files.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 6 ]] || { echo 'usage: build.sh ROOT PREPARED_SOURCES TEXT_EXPERIMENT ENUM_EXPERIMENT EMIT NEW_DIR' >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
sources=$(realpath -e -- "$2")
text=$(realpath -e -- "$3")
enums=$(realpath -e -- "$4")
seed=$(realpath -e -- "$5")
mkdir -m 700 -- "$6"
cd -- "$6"
check() {
    local got
    got=$(sha256sum < "$1")
    [[ ${got%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
run() {
    timeout 60 prlimit --as=134217728 --core=0 --cpu=30 --stack=8388608 --fsize=4194304 \
        env -i PATH='' LC_ALL=C "./$1"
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
wrap() {
    local kind=$1 name=$2
    {
        printf HIAXKL04
        word "$kind"
        if [[ "$kind" != 0 ]]; then cat "$d/$name.raw"; fi
    } | run "$d/pack" > "$d/$name.o"
}

mkdir reference
install -m 500 -- "$seed" reference/emit
check reference/emit e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77
cp "$sources/shared.hepta" shared.hepta
cp "$text/prefix.hepta" "$here/pack.hepta" "$here/lower.hepta" .
cp "$enums/lower.hepta" enum.hepta
cp "$root/examples/hia_bootstrap/elf_static_linker.hepta" linker.hepta
sed '1s/ native_filter_packer$/ selfhost_exec/' \
    "$root/examples/hia_bootstrap/native_filter_packer.hepta" > filter.hepta
kernels=(prefix normalize shared frontend gate admit version render render-flat records tasks)
for name in "${kernels[@]:1:8}"; do
    sed '1s/ selfhost_exec$/ pipeline_native/' "$sources/$name.hepta" > "$name.flat.hepta"
done
sha256sum --check --strict --quiet "$here/sources.sha256"
prev=reference/emit
for d in g1 g2 g3; do
    mkdir "$d"
    for name in "${kernels[@]:1:8}"; do
        run "$prev" < "$name.flat.hepta" > "$d/$name.raw"
    done
    tail -c +543 reference/emit | cmp - "$d/shared.raw"
    run "$prev" < enum.hepta > "$d/records.raw"
    run "$prev" < lower.hepta > "$d/tasks.raw"
    run "$prev" < prefix.hepta > "$d/prefix.raw"
    run "$prev" < pack.hepta > "$d/pack"
    run "$prev" < linker.hepta > "$d/link.raw"
    run "$prev" < filter.hepta > "$d/filter"
    check "$d/filter" ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518
    check "$d/pack" 34a4149810da8bb7bbf346667848a6a34ee23f52915f822f28c704108e57647c
    chmod 500 "$d/pack" "$d/filter"
    { printf HIAFLT01; blob "$d/link.raw"; } | run "$d/filter" > "$d/hia-link"
    check "$d/hia-link" 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
    chmod 500 "$d/hia-link"
    wrap 0 start
    for i in "${!kernels[@]}"; do
        wrap "$((i+1))" "${kernels[i]}"
    done
    {
        printf HIALNK01
        word 12; word 9; word 0; printf hia_probe
        for name in start "${kernels[@]}"; do blob "$d/$name.o"; done
    } | run "$d/hia-link" > "$d/hia-complete"
    (cd "$d" && sha256sum --check --strict --quiet "$here/products.sha256")
    chmod 500 "$d/hia-complete"
    if [[ "$d" != g1 ]]; then diff -qr g1 "$d"; fi
    prev="$d/hia-complete"
done
run "$prev" < shared.hepta | cmp - reference/emit
echo "Verified three generations. Standalone command: $PWD/g3/hia-complete"
