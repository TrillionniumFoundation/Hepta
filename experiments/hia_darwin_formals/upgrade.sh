#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Upgrade a verified private Darwin HIA kit entirely on Apple Silicon.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
[[ $# == 5 && $(uname -s) == Darwin && $(uname -m) == arm64 ]] || {
    echo 'usage: upgrade.sh OLD_KIT FORMALS_PATCH SINGLE_SOURCE HEPTA_ROOT FRESH_DIR' >&2
    exit 64
}
for arg in "$@"; do [[ $arg == /* ]] || exit 64; done
here=$(cd "$(dirname "$0")" && pwd -P)
old=$1
delta=$2
single=$3
base=$4/examples/hia_bootstrap
arm=$4/experiments/hia_arm64_scalar_command
pin() {
    local sum
    sum=$(shasum -a 256 < "$1")
    [[ ${sum%% *} == "$2" ]] || { echo "identity mismatch: $1" >&2; exit 1; }
}
pin "$old/SHA256SUMS" d94578305a3b66cf999943364d23c1c6ffe428256924329544bda8cd5691bc44
(cd "$old" && shasum -a 256 --strict --quiet --check SHA256SUMS)
pin "$delta" ff7f44f190a4e08ec6b5880187c3fe0e344ce3af44e82cec2c9dc0e6f073e6a3
pin "$single" 1b87a13a978cbdea9855ef80beda34372999f23b239ad043190d1434f209771e
pin "$arm/entry.hepta.inc" 8cf1ba538f0f38c308535b883c28275b8cea26c5de6796e8226961c3e0aa3cda
pin "$arm/join.awk" f6aa7a3b5891d21d73888978546c9659a1b2291afc4469287852edbe55f5332b
pin "$arm/scalar.patch" d781fc37ee4bb11dc8cb105018e53625b2ba2a7a9b5f4b1b7722158cfadd7ab0
mkdir -m 700 "$5"
cd "$5"
export TMPDIR=$PWD CLANG_MODULE_CACHE_PATH=$PWD/cache
kit=$PWD/kit
mkdir -m 700 "$kit" "$kit/src" "$kit/targets" scalar
cp "$old"/src/*.hepta "$kit/src/"
cp "$old"/targets/*.hepta "$kit/targets/"
cp "$old"/{mac.cross,linux.cross,host.hepta.inc,cross.hepta.inc,frame.sh,stdio.c} "$kit/"
cp "$arm/portable.json" "$single" "$here/bridge.sh" "$kit/"
[[ $(basename "$single") == single.hepta.inc ]] || exit 64
(cd "$kit/src" && chmod u+w compiler.hepta && patch -s -F 0 compiler.hepta < "$delta")
pin "$kit/src/compiler.hepta" d97a6babfe70282c7f81f38e48fdcc27bac29551364af4b5068aa6c2d8b188ee
bash "$kit/frame.sh" HIAMAC01 "$kit/src" > "$kit/mac.self"
bash "$kit/frame.sh" HIAMAC02 "$kit/targets" | cmp - "$kit/mac.cross"
pin "$kit/mac.self" e222d9b37b3d2beb5d6e7de1a529bef34278e9419e367dcfef9450c1ea7b4d57
# The old Linux bundle starts with two 8-byte fields and the 260831-byte compiler.
{
    printf HIAARM01
    n=$(stat -f '%z' "$kit/src/compiler.hepta")
    for ((i=0; i<8; i++)); do
        printf '%b' "\\$(printf '%03o' "$((n & 255))")"
        n=$((n >> 8))
    done
    cat "$kit/src/compiler.hepta"
    tail -c +260848 "$old/linux.self"
} > "$kit/linux.self"
pin "$kit/linux.self" 936fbdd5658c42a1e654330f526a94bfd26a9e8e75573ed366d94b5e2012a82d
sed 's/37ed51795ff5ec9a0969f53f175f061c55ba00998ca8f71cf3e1267b86c8c19c/34d6ef84dc5f0ad254116e9599f3e7cb5664f71ebc84b7c55b247ad8f41fb84b/' \
    "$old/rebuild.sh" > "$kit/rebuild.sh"
mods=(core_admission.hepta arm64_scalar_packet.hepta arm64_scalar_lowering.hepta arm64_object_container.hepta)
(
    cd scalar
    for f in "${mods[@]}"; do
        cp "$base/$f" .
        chmod u+w "$f"
    done
    patch -s -F 0 -p1 < "$arm/scalar.patch"
    cat "$arm/entry.hepta.inc"
    awk -f "$arm/join.awk" "${mods[@]}"
) > "$kit/scalar.hepta.inc"
pin "$kit/scalar.hepta.inc" 24c48bdc35e8ce45f2cb523876dc2e693ed800171a27ee44a46b2c12c0239523
last=$old/hia
for gen in 1 2 3; do
    bash "$kit/rebuild.sh" "$last" "$kit/mac.self" "$kit/mac.cross" "$PWD/$gen"
    last=$PWD/$gen/hia
    pin "$last" 65236586cf0e937598d8bed0484c1f0e067e6b7428cccfdddf257bf4a35da5ec
    cmp "$gen/hia-cross" "$old/hia-cross"
done
cp 3/hia 3/hia-cross "$kit/"
bash "$kit/bridge.sh" "$PWD/3" "$PWD/extra"
cp extra/hia-object extra/hia-scalar "$kit/"
cd "$kit"
./hia < linux.self > "$TMPDIR/linux-image"
pin "$TMPDIR/linux-image" df794b047f0be7d62317cc089fb35f05d631e9025fdf7d3c921764edf1929217
./hia < linux.cross > "$TMPDIR/cross-image"
pin "$TMPDIR/cross-image" 7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3
shasum -a 256 hia hia-cross hia-object hia-scalar *.inc *.json *.c *.sh mac.* linux.* \
    src/*.hepta targets/*.hepta > SHA256SUMS
shasum -a 256 --strict --quiet --check SHA256SUMS
shasum -a 256 SHA256SUMS
