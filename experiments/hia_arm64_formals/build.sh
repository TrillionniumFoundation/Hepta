#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Rebuild from the authenticated Linux AArch64 regions kit.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
umask 077
[[ $# == 2 ]] || exit 64
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
old=$(realpath -e -- "$1")
runner=()
case $(uname -m) in
    aarch64) ;;
    x86_64) runner=(qemu-aarch64) ;;
    *) exit 64 ;;
esac
[[ $(uname -s) == Linux ]]
mkdir -m 700 -- "$2"
cd -- "$2"
check() { printf '%s  %s\n' "$2" "$1" | sha256sum -c --quiet --strict -; }
check "$old/SHA256SUMS" cf6d48fc0207e372b68a19491e513e3612ee862aadf5d6f118ceaea806c924ca
(cd "$old" && sha256sum --check --quiet --strict SHA256SUMS)
check "$here/formals.patch" ff7f44f190a4e08ec6b5880187c3fe0e344ce3af44e82cec2c9dc0e6f073e6a3
cp -R -- "$old"/{src,targets} .
cp -- "$old"/{frame.sh,USAGE.md,cross.bundle} .
patch --silent --batch --fuzz=0 -o new.hepta src/compiler.hepta < "$here/formals.patch"
check new.hepta d97a6babfe70282c7f81f38e48fdcc27bac29551364af4b5068aa6c2d8b188ee
mv -- new.hepta src/compiler.hepta
bash frame.sh HIAARM01 src > self.bundle
check self.bundle 936fbdd5658c42a1e654330f526a94bfd26a9e8e75573ed366d94b5e2012a82d
bash frame.sh HIACRA01 targets | cmp - cross.bundle
last="$old/hia"
for stage in one two hia; do
    "${runner[@]}" "$last" < self.bundle > "$stage"
    check "$stage" df794b047f0be7d62317cc089fb35f05d631e9025fdf7d3c921764edf1929217
    chmod 500 "$stage"
    last="./$stage"
done
cmp one two
cmp two hia
rm -- one two
"${runner[@]}" ./hia < "$old/self.bundle" | cmp - "$old/hia"
"${runner[@]}" ./hia < cross.bundle > hia-cross
cmp hia-cross "$old/hia-cross"
chmod 500 hia-cross
sha256sum hia hia-cross self.bundle cross.bundle frame.sh USAGE.md src/*.hepta targets/*.hepta > SHA256SUMS
sha256sum --check --quiet --strict SHA256SUMS
sha256sum SHA256SUMS
