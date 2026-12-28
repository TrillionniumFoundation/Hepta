# Android acceptance for the twelve unsigned HIA selectors

The first path builds a temporary shell executable for either supported ABI.
The second builds a single arm64-v8a JNI library and optionally an unsigned,
self-instrumenting APK. Neither build accesses a device, signs code, downloads
packages or changes Android settings. This is an isolated acceptance
experiment, outside the production scalar target and Worker profiles.

## Inputs and identities

[image.py](image.py) checks the frozen [cross-target matrix](../matrix.json),
[cold native record](../native12.json), [instruction table](../reference.json)
and original v9 minimum source. It reconstructs the twelve exact Android
ELF relocatable objects with the repository writer and requires both
historical object hashes. All originally export `calculate`. To link them
together, it gives each a distinct, equally long symbol such as `hia_p0200`.
Only the string table changes. It rebinds the actual bytes before and after
that edit. For the x86-64 shell comparison the same Core subjects use their
recorded eight-byte bodies and original ELF hashes.

The comparison order is eq, ne, lt, le, gt, ge. Each occurs in forward
and reverse selection order. Both probes evaluate 256 boundary and upper-bit
pairs and 65,536 deterministic pairs per selector. Every sixteenth generated
pair has equal low halves. The native result must equal the selected unsigned
32-bit value with zero high bits. The combined checksum is
`051f247f2dfb4821` with hexadecimal padding.

## Temporary PIE, no APK

Use Python 3.10+ and an existing Linux x86-64 or macOS Android NDK with
Clang and LLD. The scripts take the NDK root containing `source.properties`,
not the SDK root. Run from a checkout. Set `NDK` to the selected NDK root.

```sh
set -eu
d=experiments/hia_pair_select8/arm64/android
out=$(mktemp -d)
for abi in arm64-v8a x86_64
do
  python3 -I -B "$d/runner.py" --ndk "$NDK" --abi "$abi" --api 26 \
    --output "$out/$abi" > "$out/$abi.json"
done
```

Each build has a private temporary directory that is removed on exit.
It requires a fresh output path, `/system/bin/linker64`, a nonexecuting
stack, separate write and execute permissions, at least 16 KiB load alignment
and the exact twelve executable byte ranges. Repeat with another NDK root
and a different output path for a toolchain comparison.

For a separate build host, `python3 -I -B "$d/bundle.py" --output "$out/build.tar.gz"`
makes a small source archive. Unpack it in a fresh directory and use the
same relative script paths. No Python packages are needed for building.
Keep the full checkout for the independent verification tools.

On an already authorized Android shell the PIE needs no arguments. Choose
the device's native ABI. A secondary ARM compatibility ABI on an x86-64
device does not establish native ARM execution. For example, with `SERIAL`
set explicitly, this optional subshell removes only its own remote file
and unique directory. It assumes an existing authorized ADB session.

```sh
(
  set -eu
  abi=arm64-v8a
  remote=$(adb -s "$SERIAL" shell -T mktemp -d /data/local/tmp/hiapair.XXXXXXXX)
  case "$remote" in /data/local/tmp/hiapair.????????) ;; *) exit 1 ;; esac
  trap 'adb -s "$SERIAL" shell -T rm -f "$remote/probe"
        adb -s "$SERIAL" shell -T rmdir "$remote"' EXIT
  adb -s "$SERIAL" push "$out/$abi" "$remote/probe" >/dev/null
  adb -s "$SERIAL" shell -T chmod 700 "$remote/probe"
  adb -s "$SERIAL" shell -T "$remote/probe" > "$out/$abi.stdout"
)
```

Require exit zero and exactly one JSON line. On the verification host use
the actual ELF and captured output. Change `abi` for the other architecture.

```sh
abi=arm64-v8a
python3 -I -B "$d/verify_runner.py" --abi "$abi" --image "$out/$abi" \
  --stdout "$out/$abi.stdout" > "$out/$abi-proof.json"
```

This rechecks the executable leaf in each load, compares all-input
register results with admitted Core using the AArch64 model or existing
x86-64 checker and recomputes every per-selector checksum in Python.
It rejects all 1,152 ARM or 768 x86 single-bit body changes in memory.
Omit `--stdout` to check a compiled executable before running it.
Use a temporary work directory and remove it after retaining the required
reports. The checker does not attest which device produced a supplied log.

## Static inclusion and ART/JNI

For the JNI path use NDK r28 or later. To package the app, use an existing
SDK Platform 35, Build Tools 35.0.0 and JDK 17 or 21. Place the JDK on
`PATH`, set `JAVA_HOME` and set `SDK` to the SDK root. No Gradle or Maven
resolution is involved.

```sh
python3 -I -B "$d/build.py" --ndk "$NDK" --sdk "$SDK" \
  --build-tools 35.0.0 --output "$out/android"
python3 -I -B "$d/verify.py" --image "$out/android/libhiapair.so" \
  --apk "$out/android/pair-unsigned.apk" > "$out/android-proof.json"
```

Omit `--sdk` for a library-only build and omit `--apk` for its independent
verification. The NDK assembles only the JNI argument transfers and links
all twelve HIA objects statically into one `libhiapair.so`. The library
has no dynamic dependencies. Each ordinary static Java method takes two
longs and returns one long. ART supplies the environment and class in
X0 and X1 and the words in X2 and X3. The wrapper copies W2 and W3 into
W0 and W1, then branches directly to its checked leaf. The leaf returns
to ART with the original link register. There is no code generation on
the device, executable buffer or alternate implementation in the APK.

The build checks javac's JNI declarations, the twelve dynamic exports,
the exact jump targets and literal bodies, segment permissions and
alignment. APK verification compares the actual uncompressed,
16 KiB-aligned library payload against the separately verified ELF. It
can also be applied to a separately supplied signed package. It does not
authenticate signatures or verify DEX semantics.

The unsigned package has no launcher, permissions or networking. For
an already installed, separately authorized copy, the instrumentation
entry is `org.hepta.pair/org.hepta.pair.Acceptance`. A device operator
can invoke it with `adb -s "$SERIAL" shell am instrument -w org.hepta.pair/org.hepta.pair.Acceptance`.
Require `hia_status=PASS`, result code `-1`, the exact packaged library
SHA-256 from the build report, and
`selectors=12 calls=789504 refused=2 checksum=51f247f2dfb4821`.
Java omits the leading zero. The two refusals exercise invalid Java
selector indices. This check reads the package file and observes Java
results. It does not prove the live mapping's identity.

## Local checks and limits

The independent checks use Z3 4.15.4 and Unicorn 2.1.4. [host.json](host.json)
records a Linux x86-64 development run using LLVM 19, rust-lld from
Rust 1.95, GCC and OpenJDK 21. Run locally with the two existing tools.

```sh
python3 -I -B "$d/host.py" --llvm /usr/lib/x86_64-linux-gnu/libLLVM.so.19.1 \
  --lld "$(rustc --print sysroot)/lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld" \
  > "$out/host.json"
```

The local test reconstructs the pinned objects, repeats encoding with the
HIA VM, links an AArch64 image and proves the selected result for every
pair of 64-bit JNI arguments under the six-instruction model. It checks
all 144 Core-to-leaf comparisons, including 104 distinct-result witnesses,
and emulates the linked paths for 3,072 boundary calls. All 2,304 single
bit changes to wrappers and leaves and all 132 wrong leaf assignments are
refused. A separate x86-64 host library exercises the actual Java JNI
declarations and catches a deliberately misrouted method. Both the host
PIE and host JVM run 789,504 calls. Layout-only PIE and ZIP fixtures check
the readers without executing those fixtures.

The local report does not claim an NDK build, ART run, physical hardware
run, signing or installation. The finite symbolic checks cover only the
selected leaf and the specified JNI register transfer. They do not verify
the Android loader, C harness, ART, whole compiler, app or OS.

## Recorded Android runs

Both shell builds used the Android NDK r28c (28.2.13676358), API 26.
The first collection attempt compared alphabetically sorted JSON against
the harness field order. It failed on both targets. After restoring the
oracle's native field order, each target ran the original binary twice
in a new temporary directory. The two stdout byte strings on each target
matched exactly. The two targets also produced identical bytes. The
observed SHA-256 of stdout, including its newline, was
`ef7d9a237dc04b223ad2d414963b6a066bda4dccb0af3208242e25a465ba9bde`.

| Execution | Build | Independent recheck | Captured output |
| --- | --- | --- | --- |
| USB Android API 36 arm64-v8a PIE | [8,784 bytes](arm64-v8a.build.json) | [12 proofs, 1,152 changed bits refused](arm64-v8a.proof.json) | [2 × 789,504](arm64-v8a.observation.json) |
| Android API 37 x86_64 PIE | [8,088 bytes](x86_64.build.json) | [12 proofs, 768 changed bits refused](x86_64.proof.json) | [2 × 789,504](x86_64.observation.json) |
| USB Android API 36 ART with JNI | [Unsigned APK](apk.build.json) | [Package, JNI and linked leaves](apk.proof.json) | [2 × 789,504](arm64-art.observation.json) |

One ready target was selected on each test host, with its serial fixed
for the duration of the commands. USB was reported only for the arm64
device. The classification of the x86_64 target as physical hardware or
emulation remains unspecified. An ABI report alone cannot establish that.
Only private temporary files under the Android shell test directory
were used. Their SHA-256 digests matched before and after the two runs.
Each run group removed its files and confirmed removal of its directory.

The ARM64 device used the installed ART command-line launcher. The
unsigned APK supplied classes.dex. A separate read-only copy of its exact
libhiapair.so supplied the library. Both were temporary files. The invocation
inside that directory was equivalent to the following.

```sh
/apex/com.android.art/bin/dalvikvm64 -Djava.library.path="$PWD" \
  -cp "$PWD/pair.apk" org.hepta.pair.PairSmoke
```

ART matched the PIE checksum in both runs and refused both invalid
indices per run. This tests the Java entry, JNI and selected machine
code. It provides no evidence of installation, instrumentation entry,
activity lifecycle, update, signing, LAN services or physical attestation.
Package timestamps vary. Two NDK package builds delivered the same
4,336-byte ELF digest and different ZIP digests. The receipts here refer
to the second package, whose exact bytes were independently inspected.

Run `python3 -I -B "$d/observations.py"` to recheck the recorded bindings
and recompute the expected output. Rebuilding, rechecking the binaries
with the scripts above, and observing a new target require fresh evidence.
