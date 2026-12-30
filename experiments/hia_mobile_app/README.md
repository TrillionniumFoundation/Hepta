# Offline HIA mobile app and receipt comparison

`mix.hepta` is the only HIA source in this example. It is the same editable v2/Core v9 mutable program exercised as `mix_bytes` by `hia_portable_sdk_corpus` and `hia_portable_runtime`. The offline kit translates it once for five targets. The mobile packages link its original ARM64 objects. Java and Objective-C provide platform entry points. C handles the borrowed ABI, isolated test buffers, independent local checks and JSON formatting.

The ARM64 function SHA-256 `ae24afb44749ff269372e15b0c9ad31042d7cc502488c10e7bfb9b03525dd83a` matches the earlier native Mac, Linux ARM64 and Android NDK corpus object. The app fixtures also use that function directly. Each receipt declares the source and common ARM64 fingerprint. The x86-64 controls execute the kit's x86-64 build of the same source.

## What was exercised

| Path | Observation |
| --- | --- |
| Android arm64-v8a | Unsigned APK, min API 24, target 34, SDK build tools 34.0.0 and NDK r28b. Checked the binary manifest, launcher, DEX static native signature, ELF symbol, dependency flags, 16 KiB load alignment and HIA bytes inside the APK. No requested permissions. |
| iPhone arm64 | Unsigned `.app` archive built against iPhoneOS SDK 27.3, minimum iOS 16. Checked Info.plist, executable mode, UIKit linkage, app and HIA symbols, platform ID 2 and HIA bytes. |
| macOS arm64 | Native execution of the C app checks with the macOS HIA object. |
| Linux x86-64 | Native C test plus real OpenJDK calls through the same `AppKernel.java` and `bridge.c` used in Android. |
| Linux QEMU AArch64 | Freestanding Linux caller with the exact same ELF object as Android. This caller only uses write and exit. The separate `hia_portable_runtime` experiment covers static bionic execution of the original corpus. |

The Mac JDK was x86-64 and could not load an arm64 dylib. The JVM bridge was therefore exercised on Linux x86-64. Four challenges ran through each of the four executable controls. Each performed 36 successful checks, including ABI rejection cases. Their default-code receipts are included. Test runs also rejected seven malformed Java arguments and three malformed codes on each command-line control. Two independent mobile package builds had identical digests. The four host receipts matched. Fourteen damaged receipts were rejected on readback.

**Both phone packages are unsigned development artifacts.** Neither package was installed, launched or signed for distribution. No device or simulator receipt was collected. Display, startup, touch, clipboard behavior and package installation need separate platform testing. The example has no device discovery, network transport or background service.

## Local operation and receipts

When run in an authorized development build, each app performs an offline check at startup. Press **Run local check** after entering a new 16-character lowercase hexadecimal code. Press **Copy last receipt** to copy the displayed JSON. Transfer it manually and save it as one plain text file per target. The app reads the entered code only. Its test buffers are generated locally.

Each challenge selects data bytes, mask and seed. Seven cases cover empty buffers, both size orderings, 8-bit wrap, 32-bit wrap and inputs up to 256 bytes. For each index in their common prefix, `out[i] = (out[i] + (input[i] XOR low8(mask))) mod 256`. The result is the seed plus the sum of updated bytes modulo 2^32. Each case records eight hexadecimal digits for the result and the complete writable buffer including unchanged suffix bytes. The C check verifies read-only data and both guard regions. Two extra calls require ABI error 2 for null nonempty input and error 4 for overlapping nonempty buffers. Python recomputes all seven results and both error values.

From the experiment directory, compare the real host control receipts offline.

```sh
python3 -IB collect.py --challenge 0123456789abcdef \
    linux-x64.json linux-jni.json macos-arm64.json qemu-arm64.json
```

To compare receipts supplied from development devices, issue one code, enter it on each app and use that same code in the second command after saving the JSON. The collector fails when a required target is absent.

```sh
CODE=$(python3 -IB collect.py --new)
printf '%s\n' "$CODE"
python3 -IB collect.py --challenge "$CODE" --require android-arm64 --require ios-arm64 \
    android-receipt.json ios-receipt.json
```

`collect.py` needs only Python's standard library. The code helps prevent accidental mixing of runs. All calculations and identifiers are public. A receipt may be fabricated and proves neither device identity nor execution. The result always reports `device_authenticated=false`.

## Rebuild

Keep the sibling `hia_portable_sdk_corpus` directory next to this experiment for the independent ELF and Mach-O readers. Set `KIT` to the trusted portable archive identified by `prepare.py`. Commands below run from this experiment directory with fresh output names. On Linux x86-64 with Python 3.12+, Clang, lld, OpenJDK 17+ and qemu-aarch64, build the packet and local controls.

```sh
python3.12 -IB prepare.py --source mix.hepta --kit "$KIT" --packet program.json
python3.12 -IB linux.py --packet program.json --out controls > current-linux.json
```

For a reviewed source edit, keep the `mix_bytes(readbuf, mutbuf, u32, u32) -> u32` interface and profile. The preparation command reports the new source, ARM64 text and packet digests. Review the source and generated metadata before changing the three identity constants in `collect.py`. Both host build scripts check these constants before linking or executing. If changing semantics, also update the independent reference calculations in `probe.c` and `collect.py`. The frozen receipts and package hashes describe the checked-in program only. No input from a device is compiled.

On Apple Silicon use Xcode, Android SDK platform 34, build tools 34.0.0, NDK r28b and JDK 17. Copy `program.json` and both experiment source directories to that host. Set `SDK`, `NDK` and `JDK` to their existing roots. This step uses the installed tools directly and requires no Gradle downloads.

```sh
python3 -IB build.py --packet program.json --sdk "$SDK" --ndk "$NDK" --jdk "$JDK" \
    --out packages > current-mobile.json
```

The outputs are `HeptaCheck-unsigned.apk`, `HeptaCheck-unsigned.app.zip` and `macos-arm64.json`. Return the packages directory to the local workspace for a pinned artifact check.

```sh
python3 -IB audit.py --packet program.json --packages packages --controls controls > current-audit.json
cmp current-audit.json audit.json
```

`mobile.json` and `linux.json` record the observed build and execution identities. `audit.py` requires the exact unsigned package hashes in `mobile.json`. The archives are kept outside source control. Different toolchains can produce different package or image hashes even with the same HIA function.
