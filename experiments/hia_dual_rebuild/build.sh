#!/bin/bash
# Linux x86-64. Only trusted HIA commands produce instructions and link the image.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 ]] || exit 64
D=$(cd -- "$(dirname -- "$0")" && pwd -P)
src=$(realpath -e -- "$1")
hia=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cd -- "$3"
check() {
    local got
    got=$(sha256sum <"$1")
    [[ ${got%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
word() {
    local i v=$1
    for ((i=0; i<8; i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
blob() {
    word "$(stat -c %s "$1")"
    cat "$1"
}
run() {
    timeout 120 prlimit --as=134217728 --core=0 --cpu=90 --stack=8388608 --fsize=8388608 \
        env -i PATH='' LC_ALL=C "$1"
}
check "$hia" 157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e
(cd "$src"; sha256sum --strict --quiet --check "$D/inputs.sha256")
mkdir objects
sed '1s/ dual_packer$/ selfhost_exec/' "$src/src/pack.hepta" | run "$hia" > pack
check pack 17af88c4a98fde7b0058d128392fac4d9986f6a3c2d35c12b59a37a614b34581
chmod 500 pack
run "$hia" < "$src/filter.hepta" > filter
check filter ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518
chmod 500 filter
run "$hia" < "$src/src/linker.hepta" > link.raw
{ printf HIAFLT01; blob link.raw; } | run ./filter > link
check link 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
chmod 500 link
names=(entry prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat
       render.flat render-flat.flat enum lower pack linker fp64 wide legacy prior cross)
for i in "${!names[@]}"; do
    name=${names[i]}
    if ((i)); then
        run "$hia" < "$src/src/$name.hepta" > "objects/$name.raw"
    fi
    {
        printf HIAXKL07
        word "$i"
        if ((i)); then cat "objects/$name.raw"; fi
    } | run ./pack > "objects/$name.o"
done
{
    printf HIALNK01
    word 19; word 9; word 0; printf hia_probe
    for name in "${names[@]}"; do blob "objects/$name.o"; done
} | run ./link > hia-dual
check hia-dual 3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f
chmod 500 hia-dual
sha256sum hia-dual
