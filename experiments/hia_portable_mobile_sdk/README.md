# Portable HIA calls linked against mobile toolchains

The [offline portable kit](../hia_portable_kit/README.md) generated
the four example functions from their original HIA text. The test used
the kit's unmodified C caller and headers with an installed Android NDK
and the Apple iOS Simulator SDK. Both builds used ARM64. All four
function bodies remained identical across Android ELF, iOS device
Mach-O and iOS Simulator Mach-O objects. The final libraries preserved
those bodies at the expected symbols.

| Build | Toolchain | Verified result |
|---|---|---|
| Android archive | NDK r28b, arm64-v8a, API 24 | 6,754 bytes, caller plus four exact objects |
| Android shared library | NDK Clang 19.0.0 and LLD | 7,520 bytes, API 24 note and 16 KiB load alignment |
| iOS Simulator dynamic library | Apple Clang 21.0.0 and Simulator SDK 27.3 | 16,696 bytes, platform 7, minimum 16.0, unsigned |

These are SDK compile and link results. The test ran no Android or
iOS code, started no emulator or service, and installed no software.
No mobile app, APK, JNI binding, device signing or deployment was
tested. The [separate Apple replay](../hia_portable_apple/README.md)
covers macOS execution and an iOS device SDK link.

## Android

[verify.py](verify.py) targets `aarch64-linux-android24` and requires
`__ANDROID_API__ == 24` at compilation. The installed directory name
suggested a different NDK release from its contents. We report the
`source.properties` revision 28.1.13356709, consistent with the
linked image's Android note r28b, build 13356709. The NDK sysroot
contains the API 24 native libraries. The Java SDK platform package
is unnecessary for this native-only link.

The SDK C caller compiles as C11 and the headers also pass a C++17
syntax check. The test creates a deterministic archive, reads each
member through `llvm-ar` and compares every byte. The shared library
links all five members with undefined-symbol checks enabled. The NDK's
`llvm-readelf` and a separate [ELF reader](android_elf.py) inspect the
result. The reader checks the API note, SONAME, required libc dependency,
load alignment, absence of writable executable loads, non-executable
stack, RELRO, immediate binding, text relocation tags and the actual
function bytes. It rejects six in-memory corruptions covering CPU,
API level and the four function bodies.

## Apple device versus simulator

The original HIA kit accepts an explicit iOS device target. The
simulator path in this experiment is separate. Its scope is the four
pinned, relocation-free leaf functions with ordinary integer and pointer
ABIs. It does not make arbitrary device objects portable to simulators.

[prepare.py](prepare.py) verifies the kit, HIA source, generated objects
and C headers against the frozen kit report. It extracts the already
lowered ARM64 text from each checked device object. The HIA program
[simulator.hepta](simulator.hepta) then writes a fresh Mach-O object
from the name and text, including its own symbol table, string table and
LC_BUILD_VERSION. Its private input is the eight-byte tag `HIASIM16`,
little-endian u64 name and text lengths, ASCII name and raw text. This
writer validates framing, identifier syntax, size and instruction
alignment. It trusts its code bytes. Use it only with the authenticated
fixtures. The replay requires exactly the device object's bytes with
the platform field changed from 2 to 7 and includes nine malformed-frame
controls. The optional [author.py](author.py) recreates the checked-in
HIA source. Python performs orchestration, packet and metadata checks.
The original HIA assemblers choose instructions.

The simulator link targets `arm64-apple-ios16.0-simulator` and uses
Apple's iOS Simulator SDK headers and libraries. The C caller and C++
syntax checks use that SDK. All four cases of substituting the matching
device object for one simulator object were refused by the Apple linker.
The test checks both the object and final image platform fields. No
simulator runtime is needed for this step.

## Reproduce

On Linux x86-64 with Python 3.12+, from the Hepta root, set
`KIT_ARCHIVE` to the kit tarball recorded in
`experiments/hia_portable_kit` and `ALL` to the trusted `hia-all`
seed. The archive SHA-256 is
`5097662b793ccc8d4b56ade8a129d837e04fff9d71db7444f329f3bde1738bba`.

~~~sh
d=experiments/hia_portable_mobile_sdk
k=experiments/hia_portable_kit
python3 -IB "$d/prepare.py" "$KIT_ARCHIVE" "$k/observed.json" "$ALL" \
  > inputs.txt 2> preparation.json
cmp preparation.json "$d/prepared.json"
python3 -IB "$d/author.py" "$PWD" | cmp - "$d/simulator.hepta"
~~~

On an Apple Silicon Mac with Python 3, the selected Xcode developer
tools, iOS Simulator SDK and Android NDK, use `inputs.txt` with
`verify.py` and `android_elf.py` in the same experiment directory.
Set `NDK` to the actual NDK directory containing `source.properties`.

~~~sh
python3 -IB verify.py --ndk "$NDK" < inputs.txt > local.json
cmp local.json observed.json
~~~

The verifier accepts only the pinned packet. All SDK outputs are
local to a private temporary directory and removed afterward. Two runs
produced identical [reports](observed.json). Different SDK or linker
versions may change linked hashes. Compare the input inventory,
platform identity and per-symbol code comparisons independently when
assessing another toolchain.
