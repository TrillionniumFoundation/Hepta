#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
here=$(realpath -e -- "$(dirname "$0")")
test $# -eq 6
root=$(realpath -e -- "$1")
runtime=$(realpath -e -- "$2")
hia=$(realpath -e -- "$3")
reg=$(realpath -e -- "$4")
cpu=$5
mkdir -m 700 "$6"
cd "$6"
python3 -IB "$here/compare.py" --root "$root" --runtime "$runtime" --hia "$hia" --reg "$reg"
objcopy --redefine-sym flow_saturate=hia_select 1.o select.o
objcopy --redefine-sym flow_saturate=hia_register 2.o register.o
D="$runtime/experiments/hia_flow_policy"
rustc --version
g++ --version | head -n1
rustc --edition=2021 --crate-type=lib --emit=obj -C opt-level=3 -C target-cpu=native -C panic=abort "$D/rust.rs" -o rust.o
g++ -std=c++17 -O3 -march=native -c "$D/cpp.cc" -o cpp.o
g++ -std=c++17 -O3 -march=native -c driver.cc -o bench.o
g++ -Wl,-z,noexecstack bench.o 0.o select.o cpp.o rust.o register.o -o profile
python3 -IB "$here/compare.py" --verify
taskset -c "$cpu" ./profile > samples.csv
python3 -IB "$here/stats.py" < samples.csv > stats.json
cat stats.json
