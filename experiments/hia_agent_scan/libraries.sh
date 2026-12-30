#!/bin/bash
# Inputs must already match the installed manifest. Compile local controls.
set -euo pipefail
export LC_ALL=C
umask 077
here=$(dirname "$(realpath -e -- "$0")")
[[ $# == 1 ]]
cd -- "$1"
sha256sum --strict -c "$here/inputs.sha256"
g++ -std=c++17 -O3 -march=native -fPIC -c "$here/both.cpp" -o cpp.o
rustc --edition=2021 --crate-type=lib -C opt-level=3 -C panic=abort -C target-cpu=native -C relocation-model=pic --emit=obj "$here/both.rs" -o rust.o
for name in scan scan_word scan_batch p1 p2 p4 p8 cpp rust; do
    gcc -nostdlib -shared -Wl,-z,defs,-z,noexecstack,-z,now -o "$name.so" "$name.o"
done
gcc -std=c11 -Wall -Wextra -Werror -O3 -fPIC -nostdlib -shared -Wl,-z,defs,-z,noexecstack,-z,now -o batch.so "$here/batch.c"
