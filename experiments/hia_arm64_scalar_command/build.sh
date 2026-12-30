#!/usr/bin/env bash
# Use a single trusted G3 seed. Keep all products in a private work directory.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 2 && "$1" == /* && "$2" == /* ]] || {
    echo 'Expected an absolute G3 compiler path and an absolute new output directory' >&2
    exit 1
}
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]]
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cd -- "$here/../.." && pwd -P)
work=$(realpath -m -- "$2")
[[ "$work" != "$root" && "$work" != "$root/"* && ! -e "$2" && ! -L "$2" ]]
mkdir -- "$work"
cd -- "$work"
mkdir src logs
cp -- "$1" seed
cp -- "$here"/{entry.hepta.inc,join.awk,scalar.patch,portable.json} .
cp -- "$here/../hia_wide_direct"/{shim,wide,bounded}.hepta .
names=(core_admission arm64_scalar_packet arm64_scalar_lowering arm64_object_container)
for stage in "${names[@]}"; do
    cp -- "$root/examples/hia_bootstrap/$stage.hepta" src/
done
sha256sum --check --quiet "$here/inputs.sha256"
cp -r -- src device
patch --silent --batch --fuzz=0 -p1 -d device < scalar.patch
{
    cat entry.hepta.inc
    awk -f join.awk device/{core_admission,arm64_scalar_packet,arm64_scalar_lowering,arm64_object_container}.hepta
} > merged.hepta
sha256sum --check --quiet "$here/sources.sha256"

emit() {
    timeout 20 env -i PATH='' LC_ALL=C "$work/$1" < "$2" > "$3" 2> "logs/$3.stderr"
    [[ ! -s "logs/$3.stderr" ]]
    awk -v product="$3" '$2 == product' "$here/products.sha256" | sha256sum --quiet --check -
}
chmod 500 seed
emit seed shim.hepta shim
chmod 500 shim
emit shim wide.hepta wide
chmod 500 wide
emit wide bounded.hepta bounded
chmod 500 bounded
emit wide merged.hepta command
emit bounded merged.hepta replay
cmp command replay
chmod 500 command
for target in linux64 android macos13 ios16.0; do
    { printf '%s\n' "$target"; cat portable.json; } > "$target.request"
    emit command "$target.request" "$target.o"
done
cmp linux64.o android.o
sha256sum --check "$here/products.sha256"
