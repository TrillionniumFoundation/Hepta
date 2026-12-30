#!/usr/bin/env bash
# Build outside the checkout, with no package selection or installation.
set -euo pipefail
umask 077
export LC_ALL=C
[[ $# == 2 && "$1" == /* && "$2" == /* ]] || {
    echo 'Expected an absolute G3 directory and an absolute new output directory' >&2
    exit 1
}
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]]
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cd -- "$here/../.." && pwd -P)
work=$(realpath -m -- "$2")
[[ "$work" != "$root" && "$work" != "$root/"* && ! -e "$2" && ! -L "$2" ]]
mkdir -- "$work"
cd -- "$work"
mkdir seed src device bin compare
cp -- "$1/compiler" "$1/exec" seed/
cp -- "$here/ios.patch" "$here/portable.json" .
names=(core_admission arm64_scalar_packet arm64_scalar_lowering arm64_object_container)
for stage in "${names[@]}"; do
    cp -- "$root/examples/hia_bootstrap/$stage.hepta" src/
done
sha256sum --check --quiet "$here/inputs.sha256"
cp -- src/*.hepta device/
patch --silent --batch --fuzz=0 -p1 -d device < ios.patch
sha256sum --check --quiet "$here/sources.sha256"
chmod 500 seed/compiler seed/exec
for stage in "${names[@]}"; do
    timeout 30 env -i PATH='' LC_ALL=C "$work/seed/compiler" \
        < "device/$stage.hepta" > "bin/$stage" 2> "compare/$stage.compiler.stderr"
    timeout 30 env -i PATH='' LC_ALL=C "$work/seed/exec" assemble \
        < "device/$stage.hepta" > "compare/$stage" 2> "compare/$stage.exec.stderr"
    [[ ! -s "compare/$stage.compiler.stderr" && ! -s "compare/$stage.exec.stderr" ]]
    cmp "bin/$stage" "compare/$stage"
done
sha256sum --check "$here/products.sha256"
chmod 500 bin/*

# Exercise the complete route without a Python driver. Preserve stage boundaries.
run_stage() {
    timeout 10 env -i PATH='' LC_ALL=C "$work/bin/$1" < "$2" > "$3" 2> "compare/$1.stderr"
    [[ ! -s "compare/$1.stderr" ]]
}
run_stage core_admission portable.json admitted
[[ ! -s admitted ]]
run_stage arm64_scalar_packet portable.json scalar.packet
run_stage arm64_scalar_lowering scalar.packet object.packet
run_stage arm64_object_container object.packet portable.o
sha256sum --check "$here/sample.sha256"
