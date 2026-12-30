#!/bin/bash
# HIA assembles, wraps, links and then assembles itself. Shell handles files.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 4 ]] || { echo 'usage: build.sh ROOT SHARED_SOURCE EMIT NEW_DIR' >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
shared=$(realpath -e -- "$2")
seed=$(realpath -e -- "$3")
mkdir -m 700 -- "$4"
cd -- "$4"
check() {
    local got
    got=$(sha256sum < "$1")
    [[ ${got%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
run() {
    timeout 60 prlimit --as=134217728 --core=0 --cpu=30 --stack=8388608 --fsize=2097152 \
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
        printf HIAXKL01
        word "$kind"
        if [[ "$kind" != 0 ]]; then cat "$d/$name.raw"; fi
    } | run "$d/pack" > "$d/$name.o"
}

mkdir reference
install -m 500 -- "$seed" reference/emit
check reference/emit e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77
cp "$shared" shared.hepta
cp "$here/prefix.hepta" "$here/pack.hepta" .
cp "$root/examples/hia_bootstrap/elf_static_linker.hepta" linker.hepta
sed '1s/ native_filter_packer$/ selfhost_exec/' \
    "$root/examples/hia_bootstrap/native_filter_packer.hepta" > filter.hepta
sed '1s/ assembly_v2_frontend$/ selfhost_exec/' \
    "$root/examples/hia_bootstrap/assembly_v2_frontend.hepta" > normalize.hepta
for name in shared normalize; do
    sed '1s/ selfhost_exec$/ pipeline_native/' "$name.hepta" > "$name.flat.hepta"
done
sha256sum --check --strict --quiet "$here/sources.sha256"
run reference/emit < normalize.hepta > reference/normalize
check reference/normalize 0d7f79182d48a6a4946c130f40c2fe47643c652445356103763bcc154b8fbf87
chmod 500 reference/normalize

prev=reference/emit
for d in g1 g2 g3; do
    mkdir "$d"
    run "$prev" < normalize.flat.hepta > "$d/normalize.raw"
    run "$prev" < shared.flat.hepta > "$d/shared.raw"
    tail -c +543 reference/normalize | cmp - "$d/normalize.raw"
    tail -c +543 reference/emit | cmp - "$d/shared.raw"
    run "$prev" < prefix.hepta > "$d/prefix.raw"
    run "$prev" < pack.hepta > "$d/pack"
    run "$prev" < linker.hepta > "$d/link.raw"
    run "$prev" < filter.hepta > "$d/filter"
    check "$d/filter" ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518
    check "$d/pack" b54cabadd8ba72c0aea1fb1d060b7af571f93f4c48bf4db4f50f34e50cfc9335
    chmod 500 "$d/pack" "$d/filter"
    { printf HIAFLT01; blob "$d/link.raw"; } | run "$d/filter" > "$d/hia-link"
    check "$d/hia-link" 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
    chmod 500 "$d/hia-link"
    wrap 0 start
    wrap 1 prefix
    wrap 2 normalize
    wrap 3 shared
    {
        printf HIALNK01
        word 4; word 9; word 0; printf hia_probe
        for name in start prefix normalize shared; do blob "$d/$name.o"; done
    } | run "$d/hia-link" > "$d/hia-assemble"
    (cd "$d" && sha256sum --check --strict --quiet "$here/products.sha256")
    chmod 500 "$d/hia-assemble"
    if [[ "$d" != g1 ]]; then diff -qr g1 "$d"; fi
    prev="$d/hia-assemble"
done
run "$prev" < shared.hepta | cmp - reference/emit
echo "Verified three generations. Standalone command: $PWD/g3/hia-assemble"
