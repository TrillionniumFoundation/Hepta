#!/bin/bash
# Cold start from hia-complete. Rebuilds by hia-self need just one request.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 ]] || { echo "usage: build.sh HIA_COMPLETE PREPARED_INPUTS NEW_DIR" >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
seed=$(realpath -e -- "$1")
source_dir=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cd -- "$3"
mkdir src objects
check() {
    local got
    got=$(sha256sum < "$1")
    [[ ${got%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
run() {
    timeout 180 prlimit --as=134217728 --core=0 --cpu=70 --stack=8388608 --fsize=4194304 \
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

install -m 500 -- "$seed" initial
check initial 801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e
kernels=(prefix normalize shared frontend gate admit version render render-flat records tasks pack link)
sources=(prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat render.flat render-flat.flat enum lower pack linker)
for name in "${sources[@]}"; do
    if [[ $name == pack ]]; then
        install -m 400 "$here/pack.hepta" src/pack.hepta
    else
        install -m 400 "$source_dir/$name.hepta" "src/$name.hepta"
    fi
done
install -m 400 "$source_dir/filter.hepta" filter.hepta
sha256sum --check --strict --quiet "$here/sources.sha256"
for i in "${!kernels[@]}"; do
    run initial < "src/${sources[i]}.hepta" > "objects/${kernels[i]}.raw"
done
sed '1s/ rebuild_packer$/ selfhost_exec/' src/pack.hepta | run initial > pack
run initial < filter.hepta > filter
check pack d77b403ca45059fddd1c7478f35145d237c37ef50eaf326172256549450e0e82
check filter ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518
chmod 500 pack filter
{ printf HIAFLT01; blob objects/link.raw; } | run filter > link
check link 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
chmod 500 link
names=(start "${kernels[@]}")
for i in "${!names[@]}"; do
    {
        printf HIAXKL05
        word "$i"
        if ((i)); then cat "objects/${names[i]}.raw"; fi
    } | run pack > "objects/${names[i]}.o"
done
{
    printf HIALNK01
    word 14; word 9; word 0; printf hia_probe
    for name in "${names[@]}"; do blob "objects/$name.o"; done
} | run link > hia-self
check hia-self 5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe
chmod 500 hia-self
bash "$here/frame.sh" src > rebuild.bundle
check rebuild.bundle a1f9a63f5c1337327f9e0714f26edae8f623c3cb1cd378ea41a560dbf664fc15
prev=hia-self
for gen in g1 g2 g3; do
    run "$prev" < rebuild.bundle > "$gen"
    cmp hia-self "$gen"
    chmod 500 "$gen"
    prev="$gen"
    sha256sum "$gen"
done
