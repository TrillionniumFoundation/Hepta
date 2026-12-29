#!/bin/bash
set -euo pipefail
sdk=$1
ndk="$sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/darwin-x86_64/bin"
cc="$ndk/aarch64-linux-android26-clang"
d8="$sdk/build-tools/34.0.0/d8"
"$cc" --version | head -1
javac --version
"$d8" --version
flags=(-std=c11 -O2 -Wall -Wextra -Werror -Wl,-z,relro,-z,now,-z,noexecstack,-z,max-page-size=16384)
"$cc" "${flags[@]}" -fPIC -shared -Wl,-Bsymbolic -Wl,--no-undefined scalar.c hia_portable_*.o -o libhiascalar.so
"$cc" "${flags[@]}" -fPIE -pie reopen.c -ldl -o reopen
javac --release 8 -g:none -classpath "$sdk/platforms/android-34/android.jar" HiaScalar.java
"$d8" --lib "$sdk/platforms/android-34/android.jar" --min-api 26 --output . HiaScalar.class
"$ndk/llvm-readelf" -W -l reopen | grep 'Requesting program interpreter: /system/bin/linker64'
"$ndk/llvm-readelf" -W -d libhiascalar.so | grep -F 'Shared library: [libc.so]'
shasum -a 256 libhiascalar.so reopen classes.dex
