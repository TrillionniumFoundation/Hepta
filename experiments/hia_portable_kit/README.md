# HIA portable kit

Build one HIA source for one or more explicit targets on Linux x86-64.
Use a trusted private directory on an executable filesystem. The offline
archive includes seven native HIA tools and four editable examples.
The driver requires /usr/bin/python3 (3.10 or later), standard library only.
CMake and a target C toolchain are only needed to integrate or test objects.

## Offline use

After checking the archive against a separately trusted digest, unpack it
and run the following commands inside the extracted hia-portable-kit folder.

~~~sh
sha256sum --check --strict --quiet SHA256SUMS
./hia-portable --verify
./hia-portable --describe
./hia-portable build --profile mutable --target aarch64-linux-android \
  --target arm64-apple-ios16.0 --out products examples/mutable.hepta
(cd products && sha256sum --check --strict SHA256SUMS)
./hia-portable build --profile flow --all-targets --out flow < examples/flow.hepta
~~~

Choose a new output directory with an existing parent. On success it contains
include/NAME.h, TARGET/NAME.o for each target, manifest.json and SHA256SUMS.
The driver reads the source once, chooses no implicit target, checks tool
hashes and stages everything before publishing the directory. It never
runs or deploys the output. Use trusted tools, inputs and a directory without
concurrent writers. Digests detect drift, they do not authenticate publishers.

The original HIA engines perform parsing, admission and machine-code emission.
Python reads the HIA frontend's JSON for interface metadata, constrains the
requested profile, invokes these engines, checks container identity, and
writes headers, digests and the manifest. It does no instruction selection.
The scalar path retains the earlier native text command and verifies the
ARM frontend's Core against the shared frontend. Other profiles pass the
decoded Core directly to the selected HIA backend with a target tag.

## What can be assembled

HIA v1 and v2 text, one function. Source and framed Core each have a 65,536
byte ceiling. Choose a portable C name of at most 63 identifier bytes,
starting with an ASCII letter. Avoid reserved C/C++ names, library symbols
and macros. The driver excludes double underscores, _t suffixes and
INT, UINT, HIA_ prefixes. The same header works across the selected targets.

| Profile | Scope | Interface |
|---|---|---|
| scalar | Core v8, one block, up to 64 constants or wrapping add/sub/mul | 0–6 arguments and one result, common u8, u32 or u64 width |
| flow | Core v8/v9, unsigned scalar control flow | 0–6 u32 arguments and one u32 result |
| buffer | Core v8/v9, single borrowed input, reads and loops | readbuf, 0–4 u32 arguments, one u32 result |
| mutable | Core v8/v9, distinct input and writable output | readbuf, mutbuf, 0–2 u32 arguments, one u32 result |

For scalar and flow supply one explicit scalar export and no effects.
For buffer and mutable omit exports and use exactly the documented
read/trap or read/write/trap effects. Copy and fill can cover subranges.
The three graph profiles support up to 16 blocks, 12 block parameters,
128 combined definitions and 40 total edge arguments. profiles.json
lists operations and limits. Actual admission and code-size limits
can reject a smaller program. There is no automatic fallback.

Each borrowed parameter expands to pointer and uint64_t size in C.
The high 32 return bits hold a status. On success the low 32 bits hold
the result. Status 1 means length above 65,535, 2 means null nonempty
pointer, 3 means address wrap, 4 means overlapping nonempty views.
Supply live, stable, readable storage and exclusive writable output.
Numeric guards do not check actual mappings. Failed HIA instruction
checks trap. Earlier writes remain visible. Loops can run indefinitely.

## C and mobile integration

~~~sh
./examples.sh examples-out
cmake -S examples -B linux-build -DHIA_PRODUCTS="$PWD/examples-out"
cmake --build linux-build
./linux-build/hia_example
~~~

Linux example success has exit status 0. The C caller checks wrapping
arithmetic, both branches, read-only folding, a substring copy, all
four foreign error statuses and unchanged bytes outside the output slice.

For Android or iOS use the same examples-out tree. The generated .o is a
relocatable object, not a dynamic library. For a custom program put the
include directory in the header search path and the matching .o in the
native target's link inputs. Include the generated header in C or C++.
The following CMake recipes create a static example library with a
kit_example(void) function. Use your own NDK/JNI or Xcode app integration.

~~~sh
cmake -S examples -B ndk-build -DHIA_PRODUCTS="$PWD/examples-out" \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-24
cmake --build ndk-build
cmake -S examples -B ios-build -DHIA_PRODUCTS="$PWD/examples-out" \
  -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT=iphoneos \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=16.0
cmake --build ios-build
~~~

Linux ARM64 and Android share a generic little-endian ELF object. Apple
targets are ARM64 Mach-O for macOS 13 or iOS 16 devices. No simulator,
app installation, runtime loading, signing, LAN discovery or device use
is included. Cross-link tests use freestanding Clang and LLD plus minimal
fixed-width integer definitions, without mobile SDKs. These recipes
require validation with the actual SDK and devices.

## Rebuild from source

From a trusted Hepta tree containing all four adjacent experiments,
provide the G3 executable compiler and hia-all seeds described in
hia_portable_assembly and hia_all_pipeline. Use a new output directory
outside the checkout. Requires Bash, GNU coreutils, tar, gzip, patch,
awk, sed and Python. No network or system installation is needed.

~~~sh
d=experiments/hia_portable_kit
w=$(mktemp -d)
bash "$d/build.sh" "$PWD" "$G3" "$ALL" "$w/build"
python3 -IB "$d/check.py" --kit "$w/build/hia-portable-kit" \
  --llvm-bin "$LLVM_BIN" --qemu "$QEMU_AARCH64" > "$w/observed.json"
~~~

The replay is for the trusted example archive only. It compiles and links
a C caller for every target and runs the Linux examples natively on
x86-64 and under AArch64 QEMU user mode. It also checks C++ syntax and
requires malformed requests to leave no published products. Toolchain
versions can affect linked image digests. The tests cover finite examples
and do not establish general compiler correctness or hardware safety.
