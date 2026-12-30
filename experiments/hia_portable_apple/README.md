# Native Apple replay for four portable HIA interfaces

The four examples from `hia_portable_kit` were reassembled on Linux
x86-64 for two explicit targets. An Apple Silicon Mac then compiled the
bundled C caller with Apple's macOS and iPhoneOS SDKs, linked the supplied
objects, and ran the macOS executable. Both SDKs also passed C++17
header syntax checks. Two separate temporary builds produced identical
[reports](observed.json). The iOS dynamic library was unsigned and never
executed. There was no simulator, phone, app deployment or device lookup.

| Profile | Symbol | ARM64 code bytes per object | Native macOS observation |
|---|---|---:|---|
| Scalar | shift | 116 | All 256 byte values matched wrapping addition by 51 |
| Control flow | flow_exchange | 248 | All 256 round counts matched parity-based exchange |
| Read-only | fold_bytes | 440 | 26 lengths from zero to 65,535 matched a separate C loop |
| Writable | copy_slice | 292 | 26 lengths from zero to 65,534 preserved the expected 65,535 output bytes each time |

The first check calls the kit's unmodified `kit_example`. The additional
C driver in [verify.py](verify.py) independently checks the table, repeats
each borrowed ABI error status and rechecks the whole destination after
the refusals. The four raw error words are 1, 2, 3 and 4 shifted left
32 bits. The native program returned 0. These finite checks make no
claim about other programs, termination, hardware safety or performance.

## Evidence and boundaries

- Linux preparation checks the exact archive and prior report digests,
  extracts the private kit, and verifies its file inventory. For each
  source it invokes the packaged command once with both target arguments.
  The source, Core, header and object hashes must match the original kit
  report. [prepared.json](prepared.json) records all 13 transported files
  and the uncompressed packet hash. No Linux executable is transferred.
- The Apple check accepts only that exact packet, verifies the Mach-O
  CPU, object type, platform, deployment target, text range and symbol,
  and checks that each pair of input code bodies agrees. Eight corrupted
  magic or platform controls are rejected in memory before the linker.
- Apple Clang 21.0.0 with macOS SDK 27.3 and iPhoneOS SDK 27.3 produced
  the two linked images. The minimum deployment versions are macOS 13
  and iOS 16. Both linked images retained the original bytes at all four
  function symbols. The C caller is present in each linked image.
- The macOS test ran on arm64, macOS 26.6.2. The local macOS linker
  emitted the usual signature command for the native executable. No
  signing identity, provisioning profile or distribution process was
  requested. The iOS link explicitly disabled ad hoc signing. No test
  binary or SDK content is distributed.
- The checker permits the system's Mach-O header marker outside the first
  section and requires a UUID load command in linked images. An earlier
  trial that suppressed UUID generation was refused by the macOS loader.
  The final replay keeps the linker's standard UUID behavior.

## Replay

Use a trusted kit archive matching the digest in the adjacent kit
experiment. On Linux x86-64 with Python 3.12+, from the Hepta root run

~~~sh
d=experiments/hia_portable_apple
k=experiments/hia_portable_kit
python3 -IB "$d/prepare.py" "$KIT_ARCHIVE" "$k/observed.json" \
  > inputs.txt 2> preparation.json
cmp preparation.json "$d/prepared.json"
~~~

On an Apple Silicon Mac with the selected Xcode developer tools, both SDKs
and Python 3, use `verify.py` and `inputs.txt`. The checker builds only
the fixed inputs in a private temporary directory and removes the directory
afterward. The recorded results require the same SDK and toolchain versions.

~~~sh
python3 -IB verify.py < inputs.txt > local.json
cmp local.json observed.json
~~~

Available SDK versions, linked image digests and OS version may change
on another host. Compare input hashes, unchanged symbol bodies, deployment
targets and actual execution values separately when evaluating such a run.
