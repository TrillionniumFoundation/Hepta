#!/bin/bash
# Private source build. No writes to system directories or PATH.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 && "$1" == /* && "$2" == /* ]] || exit 64
here=$(dirname -- "$(realpath -e -- "$0")")
root=$(realpath -e -- "$here/../..")
seed=$(realpath -e -- "$1")
work=$(realpath -m -- "$2")
[[ "$work/" != "$root/"* && ! -e "$2" && ! -L "$2" ]] || exit 64
mkdir -- "$work"
cd -- "$work"
bash "$here/../hia_m3_agent/standalone.sh" "$root" "$seed" "$work/x64"
bash "$here/../hia_arm64_scalar_assembly/build.sh" "$seed" "$work/arm"
mkdir pending
install -m 500 -- "$here/hia-assemble" x64/private/g3/elf arm/assembly arm/command pending/
for target in x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu aarch64-linux-android arm64-apple-macos13 arm64-apple-ios16.0; do
    pending/hia-assemble "$target" < "$here/example.hepta" > "$target.o"
done
sha256sum --strict -c "$here/smoke.sha256"
mv -T pending bin
