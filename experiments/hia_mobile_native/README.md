# A native HIA read-buffer scan on five object targets

[scan.hepta](scan.hepta) is the unchanged p1 HIA v2 program for a Core v9
`readbuf` with one `u32` result. It counts LF bytes and bytes whose top two
bits differ from `10` in binary. This second metric includes malformed bytes.
It gives no UTF-8 validity guarantee.

[native.hepta](native.hepta) is a separate HIA backend for this family.
One invocation reads one explicit target line followed by the exact HIA
source. It emits the complete relocatable object on stdout, including
the ABI checks, 16-byte SIMD loop, one-byte tail, result packing and object
metadata. No C adapter, LLVM, Python or external assembler participates
in that request. The only C file in this experiment is a test caller and
an independent byte-by-byte reference.

| First line | Target | Container | Scan code |
|---|---|---|---|
| `x86_64g` | x86_64-unknown-linux-gnu | ELF64 | SSE2, 236 B |
| `linux64` | aarch64-unknown-linux-gnu | ELF64 | NEON, 188 B |
| `android` | aarch64-linux-android | ELF64 | NEON, 188 B |
| `macos13` | arm64-apple-macos13 | Mach-O | NEON, 188 B |
| `ios16.0` | arm64-apple-ios16.0 | Mach-O | NEON, 188 B |

The Android and ARM Linux objects are identical generic AAPCS64 ELF leaves.
The two Apple objects have separate LC_BUILD_VERSION platform and minimum
version fields. The iOS target is for devices. ARM uses little-endian
AArch64 with Advanced SIMD enabled. None of these tags selects a device.

## Build and use

Run on Linux x86-64. `ALL` points to the trusted HIA executable from
`experiments/hia_all_pipeline`. The replay pins its SHA-256 to
`21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc`.
The following runs from the Hepta root and writes only to a fresh directory.

~~~sh
set -eu
umask 077
d=experiments/hia_mobile_native
out=$(mktemp -d)
"$ALL" < "$d/native.hepta" > "$out/native"
printf '%s  %s\n' 0d97e2299e13085f6684f19263312b5c740cf6fc4b30416847a75f90c145a4a6 "$out/native" | sha256sum --check
chmod 500 "$out/native"
for t in x86_64g linux64 android macos13 ios16.0
do
  { printf '%s\n' "$t"; cat "$d/scan.hepta"; } | "$out/native" > "$out/$t.o"
done
~~~

Each tag occupies seven ASCII characters plus LF. The only variable parts
of the source are the decimal constants for `lf:u64` and `newline:u8`.
For any needle `k` from 0 through 255, write `k * 72340172838076673` and
`k` respectively in canonical unsigned decimal. Leave every other byte,
including the final LF, unchanged. The HIA code derives the needle, checks
the full repeated-byte literal, the scalar literal and every surrounding
byte. A mismatch within the request bound gives status 2 and no object.
This exact-family admission rule supports 256 programs. It does not grant
general Core v9 support to the portable MCP or change any installed tool.

The exported C ABI is `uint64_t both(const uint8_t *data, uint64_t size)`.
On success, bits 0–15 count the needle, bits 16–31 count starts and the
upper 32 bits are zero. A size above 65,535 returns status 1 in the upper
half. Zero length succeeds without touching data. A null pointer for a
positive admitted length returns status 2. A wrapping end pointer returns
status 3. Errors have zero low bits. Other callers must supply a stable,
readable interval of the declared length. The leaf cannot check mappings
or concurrent writes. Splitting longer streams remains the caller's job.

## What was checked

[check.py](check.py) rebuilds the HIA emitter, checks 26 malformed
requests and independently admits all 256 source variants through the
hosted HIA parser. For each variant and target it checks every code byte
against the instruction spelling in [oracle.S](oracle.S), assembled
separately with Clang. This spelling was also used to check encodings
during development. It is outside the HIA build and request paths.
The two ARM object readers inspect the corresponding Mach-O and ELF
envelopes. Existing hosted writers independently reconstruct the entire
ARM objects from their code and export. The x86-64 metadata is pinned and
inspected with the existing ELF reader.

All 1,280 objects are included in the ledger in [observed.json](observed.json).
For Android, macOS and iOS the replay links all 256 variants per target
using LLD without an SDK or system libraries. All 768 shared images retain
the exact code at the public symbol. The two Apple formats have explicit
platform metadata and no code signature. These links establish symbol and
code preservation. They give no result for Android ART, JNI, Apple loaders,
app packaging, SDK compatibility or physical device execution.

The Linux x86-64 test runs natively and the Linux AArch64 test runs under
QEMU. Each links the LF object directly. A third native Linux test links
the ordinary `hia-all` x86-64 LF object in its place. Each runner also calls
all 256 specialized leaves for its architecture by indexing a byte-exact
concatenation of HIA object text. The ordinary x86-64 runner repeats the
same SSE2 batch. No relocations or byte changes are applied to the batch.
Only pinned test executables run.

Each runner checks 233 calls to the directly linked leaf and 102,912
calls to the batch. Read-only data lies between inaccessible pages.
The test covers empty inputs, all short suffix lengths through 64 next
to the guard page, exact 65,535-byte inputs, each needle repeated at
maximum length, arbitrary alignments and ABI status precedence.

[model.py](model.py) matches the exact 47-word ARM shape including branch
destinations and needle encodings across the 256 leaves. Six altered
bodies are rejected. Z3 checks the status decisions, SWAR source flags,
NEON mask and horizontal sum arithmetic, scalar predicates, SSE2 signed
threshold and bounded memory and packed counter steps. Two deliberate
mistakes produce counterexamples. This model assumes the listed opcode
meanings, ABI, stable readable input and ordinary pointer arithmetic.
It covers selected arithmetic and induction steps. It provides no complete
ISA, compiler, linker, operating system or hardware proof.

## Replay

The recorded run used Python with Hepta dependencies and z3-solver
4.15.4.0, Debian LLVM 20.1.8 with clang, ld.lld and ld64.lld, and
qemu-aarch64 10.0.13. Set LD_LIBRARY_PATH as needed for this toolchain.
A different build of LLVM may change pinned test images and be rejected.

~~~sh
python3 -IB experiments/hia_mobile_native/check.py \
  --seed "$ALL" --llvm-bin "$LLVM_BIN" --qemu "$QEMU_AARCH64" > replay.json
diff -u experiments/hia_mobile_native/observed.json replay.json
~~~

For maintenance, [generate.py](generate.py) uses the existing HIA source
builder and the p1 template. This step is optional. It must reproduce
the checked-in assembler source exactly.

~~~sh
python3 -IB experiments/hia_mobile_native/generate.py . experiments/hia_agent_scan > regenerated.hepta
cmp regenerated.hepta experiments/hia_mobile_native/native.hepta
~~~
