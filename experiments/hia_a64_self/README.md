# An ARM64 HIA fixed point on Android

Three HIA programs ran on a physical arm64-v8a Android API 36 device.
Together they read their own original `.hepta` sources, generated ARM64
instructions and wrote complete ARM64 ELF relocatable objects. The next
generation used those three objects to repeat the process. **Generations
1, 2 and 3 matched byte for byte** in code, object and independently
linked observer executables. Two fresh trials reproduced the same chain.

| Program | Source bytes | Functions | Blocks | Operations | Hosted seed text | Successor text |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Reader](reader.hepta) | 47,745 | 15 | 182 | 790 | 80,796 | 54,192 |
| [Compiler](compiler.hepta) | 69,994 | 19 | 232 | 1,098 | 136,964 | 86,652 |
| [ELF writer](writer.hepta) | 24,960 | 12 | 62 | 484 | 37,808 | 25,972 |

This fixed point is for a bounded HIA assembly profile. Full Core
verification, independent reference generation, process orchestration
and final observer linkage remain on Linux x86-64. Reproducing the
production toolchain on ARM64 without host assistance remains open.
This experiment changes no default backend, public ABI, installed
application, release route or system setting.

## Where the bytes come from

The HIA sources are retained in this directory. The host regenerates
them for equality checking using [the authoring aid](author.py),
[the reader authoring aid](reader.py) and [the private writer
adaptation](objects.py). The three seeds use the existing direct
[ARM64 emitter](../hia_v9_arm64/README.md). Their machine bytes differ
from all three first-generation products. The seeds contain no
pre-assembled successor payload.

For each new generation the driver supplies the checked-in source files
to the previous reader on Android. The reader's actual output goes to the
previous compiler, whose actual output goes to the previous writer. Each
of those programs runs as a separate Android process. The host compares
each result before passing it on. The pinned linker combines the
device-produced objects with an observation harness. Clang compiles
the observer and its assembly startup only. Final linkage preserves
every byte of each device-produced text section.

- The reader accepts a numbered, newline-delimited spelling of
  `hia-asm.v1` for v8 and v9. It parses identifiers, constants,
  operations, typed declarations, branch arguments and function calls.
  It preserves original numeric value and block identifiers. The host
  independently assembles and verifies Core and compares the reader's
  complete packet. The compressed packet omits information such as
  effect declarations. It is private to the verified caller.
- The compiler validates the packet structure, indexes blocks and
  functions, computes stack locations, performs parallel edge transfers,
  selects instructions, emits buffer bounds and shift guards, and
  resolves branch and call displacements on the device. The
  [reference](oracle.py) separately traverses verified Core and uses
  the repository's direct `A64Code` encoder. It never supplies a
  successor to the linker or phone.
- The writer derives from the repository's
  `arm64_object_container.hepta` with a separate name and wire magic,
  Android-only command 1 and a 576 KiB text bound. It computes ELF
  fields, alignment, names and the complete symbol table for a single
  private entry. The general scalar object owner keeps its original
  2,464-byte text bound. The host compares the entire device object
  against the existing ELF writer and verifies the exact function
  after linking.

### Source sensitivity

An independent chain changes the instruction selected after calls
from `MOV X9, X0` to the equivalent `ADD X9, X0, #0`. The first
compiler built from the edited source still contains the previous
producer's call sites. Its successor selects the replacement
instruction. Generation 3 reproduces generation 2. Compiling the
original source under the edited compiler then using that product to
compile the original once again restores the initial fixed point.

| Compiler object | SHA-256 prefix |
| --- | --- |
| Ordinary generations 1–3 | `80d1fa5dcaa14ab5` |
| First edited product | `ca27a74caaa367a7` |
| Edited generations 2–3 | `6cf9b9524e9d4bce` |
| Original source under the edited producer | `30da905704f91074` |
| Restored ordinary compiler | `80d1fa5dcaa14ab5` |

## Programs built and run by the third generation

Each trial produced 22 successor objects across the fixed point,
mutation and application stages. It also executed the following eight
programs compiled by generation 3.

1. The repository's original `arm64_scalar_packet`,
   `arm64_scalar_lowering`, `arm64_encoding` and
   `arm64_object_container` generated eleven scalar objects. All
   eleven matched the hosted Android target byte for byte. One
   complete function also came from the concatenated responses of
   31 native calls spanning all ten instruction-encoding commands.
   The official Android scalar observer and its original validator
   passed 868 executions including all 256 byte inputs for each
   of three arithmetic stages. The host separately checked each
   expected result with the Core interpreter.
2. The [real partitioner](../hia_native_partition/README.md)
   reproduced all 62 x86-64 reference outputs for 8,209,909 source
   bytes. The 200,888 output bytes include the complete call graphs
   and partitions.
3. The full 126-function `selfhost.hepta` compiled to 538,812 bytes
   of ARM64 code and ran on Android. Its own output target is
   **Linux x86-64**. Its 628,108-byte flat M3, executable compiler,
   ET_REL compiler object and edited first product match the
   [earlier cross-compiler qualification](../hia_compiler_android/README.md).
   It also refused all 37 negative compiler inputs.
4. `bytesum` reproduced six nonconstant results including an exact
   1 MiB input. A separate HIA boundary exercise passed five exact
   endpoint cases and terminated with status 86 in six fresh
   processes for invalid byte and word accesses, shifts and fills.

Each trial used 38 tool processes for 322 calls plus the original
scalar observer for 868 calls. The 322 include 207 successful returns,
109 expected refusals and six deliberate guard exits. Twenty refusals
changed private output scratch bytes. Only successful results can
advance to a later stage. The rejection controls cover malformed
source, oversized decimal values, missing blocks, invalid opcodes,
wrong call targets, invalid frame sizes, old wire magic, unsupported
targets and insufficient output or workspace.

### Observed execution times

Milliseconds below sum monotonic-clock readings around calls including
integer ABI observation. Startup, host work, device transfers and
process cleanup are outside the measured interval. The first three
rows each sum nine calls for the three original sources only. Mutation
and rejection controls are excluded.

| Work | Trial 1 | Trial 2 |
| --- | ---: | ---: |
| Generation 1 from hosted seeds | 50.909 | 39.577 |
| Generation 2 | 62.789 | 49.953 |
| Generation 3 | 58.525 | 49.674 |
| Full selfhost source to ARM64 ELF | 156.302 | 151.280 |
| Running that compiler to produce flat x86-64 M3 | 1,692.867 | 1,700.144 |
| 62 real partition requests | 818.207 | 828.268 |

## Bounds and trust

The accepted subset uses three buffers at entry, one scalar result,
unsigned 8-, 32- and 64-bit integers, usize and bool. It supports
structured SSA branches, direct calls and verified direct tail
self-calls. The host rejects other call cycles. The admission layer
limits programs to 128 functions, 128 blocks per function, 64
parameters per block, SSA identifiers below 1984 and at most 16,000
packet records. Buffers remain bounded at 1 MiB. Frames reserve
32 KiB for private slots plus a 16-byte frame record. The observer
sets an 8 MiB stack limit and a 20-second process CPU limit.

The private caller supplies live, disjoint, correctly sized allocations.
The device reader and structural packet checks do not replace the host
semantic verifier or provide a public API for untrusted programs.
The driver only executes the fixed, source-checked subjects after
complete byte comparison. There is no general verifier equivalence or
ABI proof. Checks cover read-only input preservation, buffer guards,
x18, x19 through x29, aligned restored SP, and complete code readback
from private RX mappings before and after returning calls. Deliberate
process exits have only the before readback and terminal status. Each
session verifies the bound device and removes only its own temporary
files and directory.

## Reproduction

Offline checks use the retained receipts and adjacent prior evidence.
The [second receipt data](second.json) reconstruct the second file
exactly from [the first receipt](results.json). Only clock readings,
timed stream digests and the separate scalar observer's stream digest
and byte count may differ.

```sh
dir=experiments/hia_a64_self
python3 -IB "$dir/audit.py"
python3 -IB "$dir/test_evidence.py"
python3 -IB "$dir/repeat.py"
```

For independent source and object checks use a clean checkout of
[c462f37](https://github.com/TrillionniumFoundation/Hepta/commit/c462f377d6c8da77b61e2f1ede73a70ddd1b59a4)
as `ROOT`. Run `bash experiments/hia_a64_self/historical.sh "$ROOT" "$FRESH"`
to prepare a fresh export and run both checks below. The export uses
`hepta/hia_v9_aarch64.py` and the four experiment directories
`hia_native_partition` (the four original planner inputs only),
`hia_v9_arm64`, `hia_compiler_android` and
`hia_a64_self` added. The optional historical audit regenerates each
subject, packet, reference text, complete object and writer response
including padding and cursor. These checks need no device.

```sh
dir=experiments/hia_a64_self
python3 -IB "$dir/audit.py" --root "$ROOT"
python3 -IB "$dir/test_profile.py"
```

Physical replay needs the pinned Linux x86-64 tools, an already
authorized physical arm64 Android device and a private tool/device
manifest accepted by `tools/qualify_hia_android_arm64_scalar.py`.
Choose a fresh private output directory outside the clean checkout.
The comparison below requires identical platform and artifact pins.

```sh
python3 -IB "$dir/run.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$FRESH"
python3 -IB "$dir/repeat.py" --compare "$FRESH/results.json"
```
