#!/bin/bash
set -euo pipefail
umask 077
src=$(cd "$(dirname "$0")" && pwd -P)
sdk="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
bt="$sdk/build-tools/34.0.0"
android="$sdk/platforms/android-34/android.jar"
cc="$sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/darwin-x86_64/bin/aarch64-linux-android26-clang"
test -f "$android"
test -x "$cc"
test ! -e test-signing.p12
test ! -e trial.apk
mkdir archive classes
mkdir -p archive/lib/arm64-v8a
python3 -IB "$src/pack.py" "$1" "$2"
id=$(python3 -IB -c 'import secrets; print(secrets.token_hex(10))')
sed "s/run_ID/run$id/g" "$src/AndroidManifest.xml" > compiled.xml
printf 'org.hepta.partition.run%s\n' "$id" > package
"$cc" -std=c11 -fPIC -shared -O2 -Wall -Wextra -Werror \
    -Wl,--no-undefined,-Bsymbolic,-z,max-page-size=16384,-z,relro,-z,now,-z,noexecstack \
    -DHIA_BYTES=78156 -DHIA_OFFSET=77420 "$src/jni.c" "$1/planner.o" \
    -o archive/lib/arm64-v8a/libhia_partition.so
javac -source 8 -target 8 -bootclasspath "$android" -d classes "$src/Check.java"
"$bt/d8" --min-api 26 --lib "$android" --output archive classes/org/hepta/partition/*.class
"$bt/aapt2" link -I "$android" --manifest compiled.xml --min-sdk-version 26 --target-sdk-version 34 \
    --version-name 1 --version-code 1 -o unsigned.apk
(cd archive; zip -q -9 ../unsigned.apk classes.dex lib/arm64-v8a/libhia_partition.so assets/*.bin)
"$bt/zipalign" 4 unsigned.apk aligned.apk
export HIA_APK_PASSWORD=$(python3 -IB -c 'import secrets; print(secrets.token_hex(24))')
trap 'rm -f test-signing.p12; unset HIA_APK_PASSWORD' EXIT
keytool -genkeypair -alias trial -storetype PKCS12 -keystore test-signing.p12 -storepass:env HIA_APK_PASSWORD \
    -keypass:env HIA_APK_PASSWORD -dname "CN=HIA local acceptance" -keyalg RSA -keysize 2048 -validity 2 -noprompt
"$bt/apksigner" sign --ks test-signing.p12 --ks-pass env:HIA_APK_PASSWORD --out trial.apk \
    --v1-signing-enabled false --v4-signing-enabled false aligned.apk
rm -f test-signing.p12
unset HIA_APK_PASSWORD
trap - EXIT
"$bt/apksigner" verify --verbose trial.apk > signatures
"$bt/aapt2" dump permissions trial.apk > permissions
python3 -IB "$src/pack.py" "$1"
