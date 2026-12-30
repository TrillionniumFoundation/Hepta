#!/bin/bash
# Frame all sixteen sources for a single native rebuild.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 1 ]] || exit 64
cd -- "$1"
word() {
    local i v=$1
    for ((i=0; i<8; i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
modules=(prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat
         render.flat render-flat.flat enum lower pack linker fp64 wide legacy)
total=8
for file in "${modules[@]}"; do
    [[ -f $file.hepta && ! -L $file.hepta ]] || exit 2
    n=$(stat -c %s -- "$file.hepta")
    ((n > 0 && n <= 1048576)) || exit 3
    total=$((total + n + 8))
done
((total <= 4194304)) || exit 3
printf HIABLD02
for file in "${modules[@]}"; do
    word "$(stat -c %s -- "$file.hepta")"
    cat -- "$file.hepta"
done
