# One ARM64 command through Apple SDKs and the Android NDK

Eleven unmodified Core v8 programs go through the [four-target HIA
command](../hia_arm64_scalar_command/README.md). For each program the
command receives a target header and the same Core bytes. The SDK inputs
also include one C caller with 868 checks for the eleven functions.
The compilers compile the caller and link the objects. HIA already
supplied the complete instruction bytes for each function.

| Platform | Toolchain | Linked HIA functions checked | Native calls here |
| --- | --- | ---: | ---: |
| macOS 13 minimum | macOS SDK 27.3 | 11 | 868 |
| iOS 16 minimum | iPhoneOS SDK 27.3 | 11 | 0 |
| Android API 26 minimum | NDK 28.2.13676358 | 11 | 0 |

[Apple observation](sdk.json) · [Android observation](ndk.json)

The first Linux preparation used the [four separate HIA commands](../hia_ios_scalar_native/README.md)
for iOS, with the hosted emitters for macOS and Android. The single HIA
command then produced both complete SDK input streams byte for byte.
[prepare.py](prepare.py) uses the latter, rechecks every object against
the appropriate hosted scalar emitter and verifies the shared instruction
bytes. The Linux and Android integer leaf objects agree. Selecting Linux
does not qualify Android delivery. The two SDK runners accept the exact
decompressed inputs identified in the observations.

The Apple runner reads the build platform, minimum version, SDK,
symbol addresses and linked text section. It compares each full function
body at its linked address. The macOS executable ran locally on Apple Silicon.
The iOS executable was linked unsigned and never launched.
The NDK runner independently reads the final ELF64 position independent
executable, the Android interpreter path and each function's section and
executable segment mapping. There was no phone installation, signing
request, app launch, JNI test or mobile runtime measurement in this run.

## Reproduce

Build the private command on Linux x86-64 as described in the linked
experiment. Set NATIVE to its absolute output directory. Keep generated
inputs in a private directory. Use these scripts only with the fixed,
trusted test inputs.

~~~sh
set -eu
umask 077
D=experiments/hia_mobile_sdk_scalar
OUT=$(mktemp -d)
python3 -IB "$D/prepare.py" "$NATIVE" apple > "$OUT/apple.txt"
python3 -IB "$D/prepare.py" "$NATIVE" android > "$OUT/android.txt"
~~~

On an Apple Silicon machine with Xcode and the NDK installed, set OUT
to the transferred input directory and NDK to the absolute NDK directory.
Run from the repository root. Different SDK releases can change the
linked image. Each run must check the actual bytes again.

~~~sh
D=experiments/hia_mobile_sdk_scalar
python3 -IB "$D/apple.py" < "$OUT/apple.txt"
python3 -IB "$D/android.py" \
  "$NDK/toolchains/llvm/prebuilt/darwin-x86_64/bin/aarch64-linux-android26-clang" \
  < "$OUT/android.txt"
~~~
