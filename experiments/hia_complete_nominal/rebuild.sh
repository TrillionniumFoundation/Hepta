#!/bin/bash
# Rebuild directly from an installed hia-complete and the 15 prepared HIA inputs.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 ]] || { echo 'usage: rebuild.sh HIA_COMPLETE SOURCES NEW_DIR' >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
seed=$(realpath -e -- "$1")
src=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cd -- "$3"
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

install -m 500 -- "$seed" initial
check initial 801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e
while read -r hash base; do
    [[ $base =~ ^[a-z.-]+\.hepta$ ]] || exit 3
    install -m 400 -- "$src/$base" "$base"
    check "$base" "$hash"
done <"$here/sources.sha256"
kernels=(prefix normalize shared frontend gate admit version render render-flat records tasks)
prev=initial
for d in g1 g2 g3; do
    mkdir "$d"
    for name in "${kernels[@]:1:8}"; do
        run "$prev" < "$name.flat.hepta" > "$d/$name.raw"
    done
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
    cmp initial "$d/hia-complete"
    echo "$d reproduced all 28 products and matched the initial hia-complete"
    prev="$d/hia-complete"
done
run "$prev" < shared.hepta > recovered-emit
check recovered-emit e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77
tail -c +543 recovered-emit | cmp - g3/shared.raw
echo 'Verified all three generations from the single hia-complete seed.'
