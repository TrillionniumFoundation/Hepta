#!/bin/bash
set -euo pipefail
umask 077
sdk="$HOME/Library/Android/sdk"
bt="$sdk/build-tools/34.0.0"
android="$sdk/platforms/android-34/android.jar"
cc="$sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/darwin-x86_64/bin/aarch64-linux-android26-clang"
test -f "$android"
test -x "$cc"
mkdir -p classes archive/lib/arm64-v8a
id=$(python3 -c 'import secrets; print(secrets.token_hex(10))')
sed "s/run_ID/run$id/g" AndroidManifest.xml > compiled.xml
printf 'org.hepta.qualification.run%s\n' "$id" > package
"$cc" -fPIC -shared -O2 -Wall -Wextra -Werror -Wl,--no-undefined,-z,max-page-size=16384,-z,relro,-z,now \
    -Iobjects probe.c objects/neon128.o objects/varied.o -o archive/lib/arm64-v8a/libhia_probe.so
javac -source 8 -target 8 -bootclasspath "$android" -d classes Probe.java
"$bt/d8" --min-api 26 --lib "$android" --output archive classes/org/hepta/qualification/*.class
"$bt/aapt2" link -I "$android" --manifest compiled.xml --min-sdk-version 26 --target-sdk-version 34 \
    --version-name 1 --version-code 1 -o unsigned.apk
(cd archive; zip -q ../unsigned.apk classes.dex lib/arm64-v8a/libhia_probe.so)
"$bt/zipalign" 4 unsigned.apk aligned.apk
export HIA_APK_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_hex(24))')
trap 'rm -f test-signing.p12; unset HIA_APK_PASSWORD' EXIT
keytool -genkeypair -alias trial -storetype PKCS12 -keystore test-signing.p12 -storepass:env HIA_APK_PASSWORD \
    -keypass:env HIA_APK_PASSWORD -dname "CN=HIA local acceptance" -keyalg RSA -keysize 2048 -validity 2 -noprompt
"$bt/apksigner" sign --ks test-signing.p12 --ks-pass env:HIA_APK_PASSWORD --out trial.apk aligned.apk
"$bt/apksigner" verify --verbose trial.apk
"$bt/aapt2" dump permissions trial.apk > permissions
if grep -q 'uses-permission' permissions; then exit 1; fi
shasum -a 256 trial.apk archive/lib/arm64-v8a/libhia_probe.so archive/classes.dex
wc -c trial.apk
