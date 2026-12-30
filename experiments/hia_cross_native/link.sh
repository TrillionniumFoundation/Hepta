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
(cd "$src"; sha256sum --check --strict --quiet "$D/source.sha256")
mkdir objects
run "$hia" < "$src/pack.hepta" > pack
run "$hia" < "$src/filter.hepta" > filter
run "$hia" < "$src/link.hepta" > link.raw
check pack d5b494d8312ccf4a4d033a532a142f7930e10c02e094e172a2052e9e0d2795ff
check filter ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518
chmod 500 pack filter
{ printf HIAFLT01; blob link.raw; } | run ./filter > link
check link 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
chmod 500 link
names=(entry route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf)
for i in "${!names[@]}"; do
    name=${names[i]}
    if ((i)); then
        run "$hia" < "$src/$name.hepta" > "objects/$name.raw"
    fi
    {
        printf HIACRS01
        word "$i"
        if ((i)); then cat "objects/$name.raw"; fi
    } | run ./pack > "objects/$name.o"
done
{
    printf HIALNK01
    word 15; word 9; word 0; printf hia_probe
    for name in "${names[@]}"; do blob "objects/$name.o"; done
} | run ./link > hia-cross
check hia-cross eef7cacf109ed28c0cb2f40854965f80f48e3950d2d1dba363c830c89bc8191a
chmod 500 hia-cross
sha256sum hia-cross
