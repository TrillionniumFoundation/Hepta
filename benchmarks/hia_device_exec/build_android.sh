#!/bin/bash
# Android NDK is used for the JNI adapter and final shared-object link only.
set -euo pipefail
umask 077
export LC_ALL=C
test "$#" = 3
sdk=$(realpath "$1")
input=$(realpath "$2")
dest=$(realpath -m "$3")
source_dir=$(dirname "$(realpath "$0")")
echo "32ad41b177bc69f0af9c615d0672d1c3e6716c55fabe0a54117f7fa5fd4eedd2  $input" | sha256sum --check --status
cc="$sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/linux-x86_64/bin/clang"
api="$sdk/platforms/android-35/android.jar"
d8="$sdk/build-tools/36.1.0/d8"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
cd "$scratch"
unzip -q "$input" bridge.c exports.map 'f*.o' classes.jar classes.dex arm.so
"$cc" --version | head -1
"$cc" --target=x86_64-linux-android24 -O2 -Werror -Wl,-z,max-page-size=16384 \
    -fPIC -shared -Wl,-z,relro,-z,now,-z,noexecstack,--no-undefined,--build-id=none \
    -Wl,--version-script=exports.map bridge.c f*.o -o x86.so
javac -version
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$api" -classpath classes.jar -g:none -d . "$source_dir/HiaPort.java"
"$d8" --min-api 24 --lib "$api" --classpath classes.jar --output helper.zip HiaPort.class
sha256sum x86.so helper.zip classes.dex arm.so
python3 -I -B - "$dest" <<'PY'
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from pathlib import Path
import sys
with ZipFile(sys.argv[1], 'x') as z:
    for name in ('x86.so','helper.zip','classes.dex','arm.so'):
        z.writestr(ZipInfo(name), Path(name).read_bytes(), compress_type=ZIP_DEFLATED)
PY
sha256sum "$dest"
