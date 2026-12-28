#!/bin/bash
set -euo pipefail
umask 077
test "$#" -eq 2
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
src=$1
work=$2
[[ $src == /* && $work == /* ]]
mkdir -m 700 "$work"
cd "$work"
sdk=$(xcrun --sdk iphoneos --show-sdk-path)
xcrun --sdk iphoneos clang -target arm64-apple-ios16.0 -isysroot "$sdk" -fobjc-arc -O2 \
    -Wall -Wextra -Werror -Wno-deprecated-declarations -I "$src" -fmodules-cache-path="$work/cache" \
    -framework UIKit -framework Foundation -Wl,-no_adhoc_codesign \
    "$here/probe.m" "$src/neon128.o" "$src/varied.o" -o Probe
xcrun vtool -show-build Probe
xcrun nm -gU Probe | grep ' _count_' | wc -l
shasum -a 256 Probe
wc -c Probe
