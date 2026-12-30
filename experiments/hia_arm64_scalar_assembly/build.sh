#!/usr/bin/env bash
# Rebuild the existing four-target command and the framed assembly frontend from one seed.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 2 && "$1" == /* && "$2" == /* ]] || exit 2
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cd -- "$here/../.." && pwd -P)
bash "$here/../hia_arm64_scalar_command/build.sh" "$1" "$2"
cd -- "$2"
cp -- "$root/examples/hia_bootstrap/assembly_core_frontend.hepta" .
cp -- "$here"/{frontend.patch,portable-v1.hepta,portable-v2.hepta} .
sha256sum --check --strict --quiet "$here/inputs.sha256"
cp -- assembly_core_frontend.hepta frontend.hepta
patch --silent --batch --fuzz=0 -p1 < frontend.patch
for compiler in seed wide bounded; do
    timeout 20 env -i PATH='' LC_ALL=C "$PWD/$compiler" < frontend.hepta \
        > "$compiler.front" 2> "logs/$compiler.front.stderr"
    [[ ! -s "logs/$compiler.front.stderr" ]]
done
cmp wide.front bounded.front
sha256sum --check --strict "$here/frontend.sha256"
cp -- seed.front assembly
chmod 500 assembly wide.front
sha256sum --check --strict "$here/commands.sha256"

for target in linux64 android macos13 ios16.0; do
    for version in v1 v2; do
        src="portable-$version.hepta"
        frame="$target.$version.frame"
        { printf '%s\n' "$target"; cat "$src"; } |
            timeout 20 env -i PATH='' LC_ALL=C "$PWD/assembly" > "$frame"
        { printf '%s\n' "$target"; cat "$src"; } |
            timeout 20 env -i PATH='' LC_ALL=C "$PWD/wide.front" > compare.frame
        cmp "$frame" compare.frame
        bash "$here/assemble.sh" "$PWD" "$target" < "$src" > "$target.$version.o"
        cmp "$target.$version.o" "$target.o"
    done
    cmp "$target.v1.frame" "$target.v2.frame"
done
sha256sum --check --strict "$here/frames.sha256"
