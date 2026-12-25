#!/bin/bash
# Offline test-only app. The one-use signing key stays inside a temporary directory.
set -euo pipefail
umask 077
test "$#" = 3
tools=$(realpath "$1")/build-tools/36.1.0
apk=$(realpath "$2")
dest=$(realpath -m "$3")
test ! -e "$dest"
echo "67a91e1d4962cdd730f5d15390285c5805417b0c55f47c34f462510c93395da9  $apk" | sha256sum --check --status
where=$(mktemp -d)
trap 'rm -rf -- "$where"' EXIT
cd "$where"
"$tools/zipalign" -c -P 16 4 "$apk"
HIA_TEMP_PASS=$(python3 -I -c 'import secrets; print(secrets.token_hex(32))')
export HIA_TEMP_PASS
keytool -genkeypair -alias test -keystore once.p12 -storetype PKCS12 -storepass:env HIA_TEMP_PASS \
    -keyalg RSA -keysize 3072 -validity 365 -dname 'CN=HIA Local Test Only'
"$tools/apksigner" sign --ks once.p12 --ks-pass env:HIA_TEMP_PASS --v1-signing-enabled false \
    --v2-signing-enabled true --v3-signing-enabled true --v4-signing-enabled false --out test.apk "$apk"
unset HIA_TEMP_PASS
rm -- once.p12
"$tools/apksigner" verify --verbose --min-sdk-version 24 test.apk | tee verification
for v in 2 3; do grep -q "^Verified using v$v .*: true$" verification; done
"$tools/zipalign" -c -P 16 4 test.apk
"$tools/aapt" dump badging test.apk > badging
grep -E "^native-code: 'arm64-v8a' 'x86_64' *$" badging
grep -q "^launchable-activity: name='org.trillionnium.hia.audit.scalar.ScalarCheck'" badging
if grep -q 'uses-permission' badging; then exit 1; fi
"$tools/aapt" dump xmltree test.apk AndroidManifest.xml > tree
grep -E 'android:testOnly\(.*0xffffffff$' tree
grep -E 'android:extractNativeLibs\(.*0x0$' tree
grep -E 'android:allowBackup\(.*0x0$' tree
sha256sum test.apk
cp --no-clobber test.apk "$dest"
cmp test.apk "$dest"
