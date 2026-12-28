#!/bin/bash
# Private single-seed build, install, activate, read back and repackage.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
here=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
[[ "$out/" != "$root/"* && "$out/" != "$here/"* ]] || exit 2
mkdir -m 700 -- "$out"
cd "$out"
bash "$root/experiments/hia_direct_controller/combined.sh" "$root" "$seed" "$out/base"
bash "$root/experiments/hia_direct_store/build.sh" "$root" "$out/base" "$out/engine"
bash "$here/build.sh" "$root" "$out/engine" "$out/companions"
pkg=d5d1189a24cec04503e75072472a9c4c9ab6c1f6fc0323f23572994c24b5f59f
service="$out/base/service/releases/3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d"
pack="$out/base/control/native/store/hia-directory-package-build"
mkdir -m 700 stage store
install -m 500 engine/hia-agent-store companions/hia-agent-{batch-commit,store-init} \
    companions/hia-sqlite-agent-cost-sequence stage/
install -m 400 engine/modules/module-{0..3}.bin stage/
timeout 20 "$pack" "$out/stage" >package 2>digest
printf '%s\n' "$pkg" | cmp - digest
echo "$pkg  package" | sha256sum --quiet -c -
[[ $(stat -c %s package) == 6006711 ]]
store="$out/store"
current="$store/$pkg"
reject() {
    local expected=$1 status=0
    shift
    timeout 20 "$@" >reply 2>error || status=$?
    [[ $expected == "$status" && ! -s reply ]]
}
reject 11 "$service/hia-release" install "$store" "$pkg" <base/service/flat.pack
[[ ! -e $current ]]
timeout 20 "$service/hia-release" install "$store" "$pkg" <package >installed.json
timeout 20 "$service/hia-select" activate "$store" 0 - "$pkg" <package >activated.json
timeout 20 "$service/hia-select" verify "$store" 1 "$pkg" <package >verified.json
reject 19 "$service/hia-select" activate "$store" 0 - "$pkg" <package
timeout 20 "$service/hia-select" verify "$store" 1 "$pkg" <package | cmp - verified.json
[[ $(find "$current" -mindepth 1 -maxdepth 1 | wc -l) == 8 ]]
for f in stage/*; do
    copy="$current/${f##*/}"
    [[ -f $copy && ! -L $copy && $(stat -c '%a.%h' "$copy") == "$(stat -c '%a' "$f").1" ]]
    cmp "$f" "$copy"
done
timeout 20 "$pack" "$current" >again 2>confirmation
cmp package again
cmp digest confirmation
sha256sum package installed.json activated.json verified.json
echo HIA_SEED_STORE_INSTALL_PASS
