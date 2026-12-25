#!/bin/bash
# Run on macOS with the Apple SDKs. The input is the exact generated object directory.
set -euo pipefail
umask 077
src=$(cd "$1" && pwd -P)
pin=$2
mkdir -m700 "$3"
dest=$(cd "$3" && pwd -P)
export ZERO_AR_DATE=1
export COPYFILE_DISABLE=1
export CLANG_MODULE_CACHE_PATH="$dest/modules"
xcodebuild -version > "$dest/toolchain.txt"
cd "$src"
echo "$pin  index.json" | shasum -a 256 -c -
/usr/bin/python3 - <<'PY'
from pathlib import Path
from hashlib import sha256
import json
files = {p.as_posix(): sha256(p.read_bytes()).hexdigest() for p in Path(".").rglob("*") if p.is_file() and p.name != "index.json"}
if files != json.load(open("index.json"))["files"]:
    raise ValueError("object set has changed")
PY
for name in device simulator;do
    if [ "$name" = device ]; then sdk=iphoneos; triple=arm64-apple-ios16.0; else sdk=iphonesimulator; triple=arm64-apple-ios16.0-simulator; fi
    mkdir "$dest/$name"
    a="$dest/$name/libHIAScalars.a"
    xcrun --sdk "$sdk" --show-sdk-version >> "$dest/toolchain.txt"
    xcrun --sdk "$sdk" libtool -static -D -o "$a" "$src/$name"/*.o
    xcrun --sdk "$sdk" clang -target "$triple" -isysroot "$(xcrun --sdk "$sdk" --show-sdk-path)" \
        -Wall -Werror -Os -fno-builtin -fno-stack-protector -I "$src/include" -Wl,-no_uuid \
        "$src/vectors.c" "$a" -o "$dest/$name/vectors"
    xcrun vtool -show-build "$dest/$name/vectors" > "$dest/$name/platform.txt"
    grep -E 'platform |minos |sdk ' "$dest/$name/platform.txt"
    xcrun nm -gU "$dest/$name/vectors" | grep -c ' _hia_portable_' | grep -x 11
    shasum -a 256 "$a" "$dest/$name/vectors"
done
xcodebuild -create-xcframework -library "$dest/device/libHIAScalars.a" -headers "$src/include" \
    -library "$dest/simulator/libHIAScalars.a" -headers "$src/include" \
    -output "$dest/HIAScalars.xcframework"
cd "$dest"
zip -qrX HIAScalars.xcframework.zip HIAScalars.xcframework
shasum -a 256 HIAScalars.xcframework.zip
for name in device simulator;do
    gzip -nc "$name/vectors" > "$name.bin.gz"
    shasum -a 256 "$name.bin.gz"
done
wc -c HIAScalars.xcframework.zip *.bin.gz
cat toolchain.txt
