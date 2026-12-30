#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
export LC_ALL=C
[[ $# == 2 ]] || { echo 'usage: bash build.sh HIA_AGENT_SCAN NEW_DIR' >&2; exit 64; }
here=$(dirname -- "$(realpath -e -- "$0")")
pair=$(realpath -e -- "$1")
[[ $(uname -sm) == 'Linux x86_64' ]]
for feature in avx512f avx512bw popcnt; do
    grep -qw "$feature" /proc/cpuinfo || { echo "unsupported CPU: $feature" >&2; exit 69; }
done
[[ $(rustc --version) == 'rustc 1.95.0 '* && $(g++ -dumpversion) == 14 ]]
(cd -- "$pair" && sha256sum --quiet --strict --check "$here/inputs.sha256")
mkdir -- "$2"
cd -- "$2"
link=(-nostdlib -shared -Wl,-z,defs,-z,noexecstack,-z,now)
rust=(--edition=2021 --crate-type=lib -Dwarnings -C opt-level=3 -C panic=abort
      -C target-cpu=native -C relocation-model=pic --emit=obj)
for n in 1 2 4; do
    g++ -std=c++17 -Wall -Wextra -Werror -O3 -march=native -fPIC -DWORDS="$n" \
        -c "$here/both.cpp" -o "cpp$n.o"
    # Preserve the explicit main loop widths. Retain LLVM defaults as additional controls.
    rustc "${rust[@]}" --cfg "words=\"$n\"" -C llvm-args=-unroll-count=1 "$here/both.rs" -o "rust$n.o"
    rustc "${rust[@]}" --cfg "words=\"$n\"" "$here/both.rs" -o "rust_auto$n.o"
    for name in "cpp$n" "rust$n" "rust_auto$n"; do
        gcc "${link[@]}" -o "$name.so" "$name.o"
    done
done
gcc -std=c11 -Wall -Wextra -Werror -O3 -fPIC "${link[@]}" -o batch.so "$pair/batch.c"
sha256sum *.so > libraries.sha256
