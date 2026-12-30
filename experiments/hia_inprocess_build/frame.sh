#!/bin/bash
# Frame an ordered HIA source bundle. This tool does not compile any input.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 1 ]] || { echo 'usage: frame.sh SOURCE_DIR' >&2; exit 64; }
cd -- "$1"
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


sources=(prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat render.flat render-flat.flat enum lower pack linker)
total=8
for f in "${sources[@]}"; do
    [[ -f $f.hepta && ! -L $f.hepta ]] || exit 2
    n=$(stat -c %s -- "$f.hepta")
    ((n > 0 && n <= 1048576)) || exit 3
    total=$((total+8+n))
done
((total <= 4194304)) || exit 3
printf HIABLD01
for f in "${sources[@]}"; do blob "$f.hepta"; done
