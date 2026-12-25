#!/bin/bash
# Run in a fresh ART process. No package installation, system settings or GUI required.
set -euo pipefail
umask 077
test "$#" = 3
apk=$(realpath "$1")
helper=$(realpath "$2")
[[ $3 =~ ^[0-9a-f]{64}$ ]]
echo "$3  $apk" | sha256sum --check --status
echo "7e4d802257daa01e10aa27ef463b7d9a84045d39a1d8c0059eb37e5a3b8de123  $helper" | sha256sum --check --status
test "$(adb devices | awk 'NR>1 && $2=="device" {n++} END {print n}')" = 1
abi=$(adb shell getprop ro.product.cpu.abi | tr -d '\r')
api=$(adb shell getprop ro.build.version.sdk | tr -d '\r')
[[ $api =~ ^[0-9]+$ ]] && test "$api" -ge 24 || exit 1
case "$abi" in
    x86_64) arch=x86_64; lib=ac406bdb59e33d7a8357b966cc728350c00d70e5fc92375a5d4f4a705e02669f ;;
    arm64-v8a) arch=aarch64; lib=937a9a40ba93dc74d92fe9840012bc361b6882de737250299651c53748d2ee6f ;;
    *) echo 'Primary ABI must be x86_64 or arm64-v8a' >&2; exit 2 ;;
esac
test "$(unzip -p "$apk" "lib/$abi/libhia_scalars.so" | sha256sum | cut -c1-64)" = "$lib"
test "$(unzip -p "$apk" classes.dex | sha256sum | cut -c1-64)" = 4bb89a997057f9620cf491be7cfa0020fa7417253f2072915030c078aad8e547
offset=$(python3 -IB - "$apk" "$abi" "$lib" <<'PY'
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import struct
import sys
raw = Path(sys.argv[1]).read_bytes()
name = "lib/" + sys.argv[2] + "/libhia_scalars.so"
with ZipFile(sys.argv[1]) as z:
    if z.namelist().count(name) != 1:
        raise ValueError("member")
    item = z.getinfo(name)
    position = item.header_offset + 30 + sum(struct.unpack_from("<HH",raw,item.header_offset+26))
    if (item.compress_type != 0 or position % 16384 or
            sha256(raw[position:position+item.file_size]).hexdigest() != sys.argv[3]):
        raise ValueError("signed ELF position")
    print(position)
PY
)
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
cd "$temp"
cp "$apk" dual.apk
cp "$helper" helper.zip
printf '%s  dual.apk\n%s  helper.zip\n' "$3" 7e4d802257daa01e10aa27ef463b7d9a84045d39a1d8c0059eb37e5a3b8de123 > hashes
sha256sum --check --status hashes
p=/data/local/tmp/hia-scalar-$$-$RANDOM
adb shell mkdir "$p"
cleanup() {
    rm -rf -- "$temp"
    adb shell "cd $p && rm -f dual.apk helper.zip && cd / && rmdir $p"
}
trap cleanup EXIT
adb push dual.apk helper.zip "$p/" >/dev/null
adb shell "cd $p && chmod 444 dual.apk helper.zip && sha256sum dual.apk helper.zip" | tr -d '\r' | cmp - hashes
echo "primary_abi=$abi sdk=$api image=$lib"
for i in 1 2; do
    adb shell "cd $p && CLASSPATH=$p/dual.apk:$p/helper.zip timeout 55 app_process64 -Xcheck:jni -Djava.library.path=$p/dual.apk!/lib/$abi /system/bin HiaPort $p/dual.apk $offset" \
        > "run$i" 2>"err$i" || { head -c 880 "run$i"; head -c 880 "err$i" >&2; exit 1; }
    cat "run$i"
    grep -Exq "HIA_ART 868 868 $api (4096|16384|65536) $arch Dalvik RX $offset" "run$i"
    test ! -s "err$i" || { head -c 380 "err$i" >&2; exit 1; }
done
cmp run1 run2
adb shell "cd $p && sha256sum dual.apk helper.zip" | tr -d '\r' | cmp - hashes
echo "ART readback OK"
