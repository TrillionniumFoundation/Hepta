#!/bin/bash
# Reproduce a direct build and a private release, then use its rollback selection.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
seed=$2
work=$(realpath -m -- "$3")
[[ "$work/" != "$root/"* ]] || exit 2
mkdir -m 700 -- "$work"
cd "$root"
here=experiments/hia_seed_backend
release=experiments/hia_seed_release
sha256sum -c --strict --quiet "$release/dependencies.sha256"
bash "$here/from_seed.sh" "$root" "$seed" "$work/first" > "$work/first.log"
bash "$release/cold.sh" "$root" "$work/first/candidates/compiler" "$work/release" > "$work/release.log"
grep -qx HIA_SEED_TO_DIRECT_RELEASE_PASS "$work/release.log"
flat=3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d
store="$work/release/releases"
selected="$store/$flat"
verify() {
    cmp "$work/release/tools/hia-select" "$selected/hia-select"
    timeout 20 "$selected/hia-select" verify "$store" 3 "$flat" < "$work/release/flat.pack" |
        cmp - "$work/release/verified-3.json"
    cmp "$selected/hia-compiler" "$work/first/candidates/compiler"
}
verify
bash "$here/from_seed.sh" "$root" "$selected/hia-compiler" "$work/second" > "$work/second.log"
verify
cmp "$work/first.log" "$work/second.log"
diff -qr "$work/first/products" "$work/second/products"
diff -qr "$work/first/candidates/roles" "$work/second/candidates/roles"
echo HIA_BACKEND_ROLLBACK_REBUILD_PASS
