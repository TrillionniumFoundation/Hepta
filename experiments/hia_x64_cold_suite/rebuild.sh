#!/bin/bash
# One trusted executable plus HIA source. No earlier installation on PATH.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 ]] || exit 64
here=$(dirname "$(realpath -e -- "$0")")
sources=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
mkdir -m 700 -- "$out"
cd -- "$out"
pin=e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77
check() { echo "$2  $1" | sha256sum --check --strict --quiet; }
(cd "$sources" && sha256sum --check --strict --quiet "$here/sources.sha256")
install -m 500 "$seed" initial
check initial "$pin"
compile() {
    timeout 90 env -i PATH='' LC_ALL=C "./$1" < "$sources/$2.hepta" > "$3"
    chmod 500 "$3"
}
previous=initial
for stage in g1 g2 g3; do
    mkdir "$stage"
    compile "$previous" shared "$stage/emit"
    check "$stage/emit" "$pin"
    compile "$stage/emit" small restricted
    check restricted adc1228c6ee25b1bc62ebce5da4004f8d4cdc792087ee399961190a38de44676
    compile "$stage/emit" gate4 admission_builder
    check admission_builder 71a5b3c75ba28914c7df7173b359585d48f5f99439255a449e8a7ded464f7e9c
    for cmd in normalize frontend gate admit render; do
        compile restricted "$cmd" "$stage/$cmd"
    done
    compile admission_builder admit "$stage/admit4"
    compile "$stage/emit" version "$stage/version"
    compile "$stage/emit" render-flat "$stage/render-flat"
    install -m 400 "$sources"/support/{commands.sha256,extra.sha256} "$stage"/
    install -m 500 "$sources"/support/{hia-x64,hia-json-core} "$stage"/
    (cd "$stage" && sha256sum --check --strict --quiet "$here/products.sha256")
    cmp "$previous" "$stage/emit"
    if [[ "$stage" != g1 ]]; then diff -qr g1 "$stage"; fi
    rm -f -- restricted admission_builder
    previous=$stage/emit
    echo "$stage verified 9 HIA executables and 4 support files"
done
rm -f -- initial
(cd g3 && ./hia-x64 exec-wide < "$sources/shared.hepta" | cmp - emit)
echo "Verified all three generations and reassembled emit through the installed v2 frontend."
