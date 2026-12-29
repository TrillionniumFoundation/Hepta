#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Reconstruct the AArch64 compiler on Linux x86-64. No guest execution.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
    echo "Usage on Linux x86-64: reverse_cold.sh HEPTA_ROOT X64_SEED NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
[[ -f "$2" && ! -L "$2" ]]
mkdir -m 700 -- "$3"
mkdir -- "$3/x64"
cp -- "$2" "$3/x64/seed"
cd -P -- "$3"
mkdir input generated frames packets parts arm reject stderr
cp -- "$root/experiments/hia_a64_cold/cold.hepta" input/
cp -- "$root"/examples/hia_bootstrap/{selfhost,assembly_v2_frontend}.hepta input/
cp -- "$here"/{word_input,word_adapter,word_indent,native_a64,gray8,channel,invert,weighted}.hepta input/

digest() {
    local line
    line=$(sha256sum <"$1")
    printf '%s' "${line%% *}"
}
check() {
    local value
    [[ -f "$1" && ! -L "$1" ]]
    value=$(digest "$1")
    if [[ "$value" != "$2" ]]; then
        printf 'identity mismatch %s %s\n' "$1" "$value" >&2
        exit 65
    fi
}
sha256sum input/* >sources.sha256
check sources.sha256 7a1a21f92d39af3036892c9ee9dc88295b6eba2a812526e596459c1c407f286a
sed '1s/ selfhost$/ selfhost_exec/' input/selfhost.hepta >generated/x-compiler.hepta
sed '1s/ assembly_v2_frontend$/ selfhost_exec/' input/assembly_v2_frontend.hepta >generated/x-normalizer.hepta
sed '1s/ numbered_indent$/ selfhost_exec/' input/word_indent.hepta >generated/x-indenter.hepta
sed '1s/ native64_cold$/ selfhost_exec/' input/cold.hepta >generated/wide.hepta

# Only on the locked 224876-byte source. Drop the cursor+40 slot
# and, on the inner loop, the marker slot. Recompute the latter once
# on loop exit using the workspace and cursor already in the block.
# The inverse compiler itself takes unmodified cold.hepta as input.
sed '
1s/ native64_cold$/ selfhost_exec/
2174s/,v85,v87)/,v87)/
2183s/,v103,v128)/,v128)/
2184{
s/,v120:u64//
a\
  v1673:u64 = const() {"value":40}\
  v120:u64 = int.add.wrap(v108,v1673)
}
2191{
s/,v155,/,/
s/,v160,/,/
}
2192{
s/,v173:u64//
s/,v178:u64//
}
2194{
s/,v173,/,/g
s/,v178,/,/g
}
2195{
s/,v192:u64//
s/,v197:u64//
a\
  v1674:u64 = const() {"value":40}\
  v197:u64 = int.add.wrap(v185,v1674)
}
2207{
s/,v192,/,/
s/,v197,/,/
}
2208{
s/,v210:u64//
s/,v215:u64//
a\
  v1675:usize = int.cast(v203) {"mode":"wrap"}\
  v210:u64 = buffer.load.u64.le(v200,v1675)\
  v1676:u64 = const() {"value":40}\
  v215:u64 = int.add.wrap(v203,v1676)
}
2217{
s/,v258:u64//
s/,v263:u64//
}
2220{
s/,v258,/,/
s/,v263,/,/
}
' input/cold.hepta >generated/reverse.hepta
check generated/wide.hepta a6d5efebcb2ae596bb561d1f967a41828be14480fdcb99f06a590b1db5c685dd
check generated/reverse.hepta 9f14578bc54558f85dd5ed33072d5e7a42cd7dbd25703f65e1a821589b74b000

# All executable inputs are locked here, including intermediate
# compilers. No AArch64 product or arithmetic leaf is ever started.
native() {
    local engine=$1 src=$2 out=$3 want=${4:-0} rc=0 image err
    case "$engine" in
        seed|compiler) image=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60 ;;
        reverse) image=51baaaafde3d81b2821cc5ed652e8384fc615abdf6248690de6523f9b98bdfd4 ;;
        normalizer) image=536ff972fee27596831d678fcd90d4426db32d55d837184224ad42e528ef80a7 ;;
        indenter) image=738f011ce38a4b1dc816e27283823b79a208fde0feadf8e3d5626a2c1a68bc09 ;;
        frontend) image=29e5aef17994f6ff9a428fb5fbb9d22fe4a12e7fc3a041ec6ee9561e2ee1b19e ;;
        emitter) image=1e61adbbec98de9e919d3c3665ff2089ac19709047e5d0be7b27f72001bbff35 ;;
        adapter) image=2d2b429ce60bd9ea025ca9225196fe3a32da081bee61d1b38942c5bebd37389b ;;
        *) exit 66 ;;
    esac
    check "x64/$engine" "$image"
    err=stderr/${out//\//-}
    chmod 500 "x64/$engine"
    timeout -k 2 60 env -i LC_ALL=C "x64/$engine" <"$src" >"$out" 2>"$err" || rc=$?
    check "x64/$engine" "$image"
    if [[ "$rc" != "$want" || -s "$err" ]]; then
        printf 'unexpected result %s %s %s\n' "$engine" "$out" "$rc" >&2
        exit 67
    fi
    if [[ "$want" == 2 ]]; then
        [[ ! -s "$out" ]]
    else
        [[ -s "$out" ]]
    fi
    printf '%s %s %s %s\n' "$engine" "$out" "$rc" "$(digest "$out")" >>receipts.txt
}

# HIA64CF1, mode, two reserved zeros and source length, all u64 LE.
cross() {
    local src=$1 out=$2 mode=${3:-0} rc=${4:-0} frame
    frame=frames/${out//\//-}
    mawk -v mode="$mode" -v bytes="$(wc -c <"$src")" '
    function put(n,i) {
        for (i=0;i<8;i++) {
            printf "%c",n%256
            n=int(n/256)
        }
    }
    BEGIN { printf "HIA64CF1"; put(mode); put(0); put(0); put(bytes) }' >"$frame"
    cat "$src" >>"$frame"
    native reverse "$frame" "$out" "$rc"
}

native seed generated/x-compiler.hepta x64/compiler
cmp x64/seed x64/compiler
native compiler generated/wide.hepta reject/wide 2
native compiler generated/reverse.hepta x64/reverse
cross input/cold.hepta reject/mode 4 2
cross input/gray8.hepta reject/v2 0 2
cross input/cold.hepta arm/c3
check arm/c3 4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f
cross input/cold.hepta parts/cold.ssa 1
cross input/cold.hepta parts/cold.text 2
cross input/cold.hepta parts/cold.o 3
[[ $(wc -c <parts/cold.text) == 272408 ]]
cmp -i 0:8192 -n 272408 parts/cold.text arm/c3
cross input/selfhost.hepta arm/cross
check arm/cross 255bf46c353abf094175a6072e3abd12cc63a208cb1280294fa8eb871b9fb59b
cross input/assembly_v2_frontend.hepta arm/normalizer
cross input/word_indent.hepta arm/indenter
native compiler generated/x-normalizer.hepta x64/normalizer
native compiler generated/x-indenter.hepta x64/indenter

dual() {
    local src=$1 name=$2
    native normalizer "$src" "generated/$name.compact"
    native indenter "generated/$name.compact" "generated/$name.v1"
    native compiler "generated/$name.compact" "x64/$name"
    cross "generated/$name.v1" "arm/$name"
}
dual input/word_input.hepta frontend
dual input/native_a64.hepta emitter
dual input/word_adapter.hepta adapter
sed 's/const 32640$/const 32639/' input/gray8.hepta >generated/wrong_rounding.hepta
for name in gray8 channel invert weighted wrong_rounding; do
    src="input/$name.hepta"
    if [[ $name == wrong_rounding ]]; then
        src=generated/wrong_rounding.hepta
    fi
    native frontend "$src" "packets/$name"
    native emitter "packets/$name" "parts/$name.text"
    native adapter "packets/$name" "generated/$name.v2"
    dual "generated/$name.v2" "$name"
done

[[ $(wc -l <receipts.txt) == 61 ]]
sha256sum --check --strict --quiet sources.sha256
sha256sum arm/* frames/* generated/* input/* packets/* parts/* receipts.txt reject/* sources.sha256 x64/* >products.sha256
sha256sum --check --strict --quiet products.sha256
check receipts.txt 19cf22b32d3e6b62b94a41ee1fbd6cfcecaaba3b87062d81374ceb45f4da8b48
check products.sha256 d33cadfcdaf83526fc7fa51275c522868c94c8c8dd28204e5ec54d066f839e93
sha256sum x64/reverse arm/c3 arm/cross products.sha256 receipts.txt
