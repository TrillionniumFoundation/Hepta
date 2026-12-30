#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
if [[ $# != 3 ]]; then
    echo 'usage: link.sh TARGETS_DIR ARM64_STAGE3 FRESH_OUTPUT' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd -P)
source "$here/runtime.sh"
src=$(realpath -e "$1")
seed=$(realpath -e "$2")
check "$seed" 5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed
check "$here/join.hepta.inc" 595c1b5dd841ca6ff309df6419e836a6d4fbba2025390784bd64b4a9b5c3dd4a
mkdir -- "$3"
cd "$3"
(cd "$src" && sha256sum --check --strict --quiet "$here/targets.sha256")
patch --batch --silent --fuzz=0 -o route-arm "$src/route.hepta" < "$here/route.patch"
check route-arm 9575bc4c3c0e9385ebd72738b7769880640ff86f7b5a000af20e08120c9fe351
invoke "$seed" < "$here/join.hepta.inc" > join
check join f3ca98efbdc8e385856f44539407d9dcdf958c9db657f65147b7cbd2b6b8724a
chmod 500 join
word() {
    local i v=$1
    for ((i=0; i<8; i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
names=(route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback)
: > sizes
for name in "${names[@]}"; do
    input=$src/$name.hepta
    if [[ $name == route ]]; then input=route-arm; fi
    invoke "$seed" < "$input" > "$name.elf"
    invoke "$PWD/join" < "$name.elf" > "$name.text"
    word "$(stat -c %s "$name.text")" >> sizes
done
invoke "$PWD/join" < sizes > prefix
cat prefix "${names[@]/%/.text}" > hia-cross
size=$(stat -c %s hia-cross)
truncate -s "$(((size + 65535) / 65536 * 65536))" hia-cross
check hia-cross 7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3
chmod 500 hia-cross
sha256sum hia-cross
