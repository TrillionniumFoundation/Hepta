# Editable HIA with distinct input and output buffers

`hia-mutable` assembles a function taking one `readbuf`, one `mutbuf`
and up to two `u32` arguments. The same text targets Linux x86-64,
Linux AArch64, Android ARM64, macOS ARM64 and iOS ARM64 device objects.
This is a separate experimental command hosted on Linux x86-64.

[slice.hepta](slice.hepta) copies `count` bytes starting at input offset
`start` to output offset 1. The leading and trailing output bytes survive.
[mix.hepta](mix.hepta) reads both buffers, transforms each byte, writes
it back and returns a caller-seeded sum. [reverse.hepta](reverse.hepta)
writes the input in reverse order with explicit branches and a loop.
The output can be read again within the same invocation. All loops and
stores live in the HIA-generated code.

## Build and assemble

Set `ALL` to the trusted static `hia-all` seed from
`experiments/hia_all_pipeline`. Run from the Hepta root with Bash,
GNU coreutils, patch and sed. The build checks all pinned inputs and
generated program digests. Use a fresh private directory.

~~~sh
set -eu
umask 077
d=experiments/hia_portable_mutable
work=$(mktemp -d)
bash "$d/build.sh" "$PWD" "$ALL" "$work/bin"
"$work/bin/hia-mutable" --describe
for target in x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu \
    aarch64-linux-android arm64-apple-macos13 arm64-apple-ios16.0
do
    "$work/bin/hia-mutable" "$target" < "$d/slice.hepta" > "$work/$target.o"
done
~~~

Only `hia-mutable`, `frontend` and `mutable` from that installation
are required for subsequent assembly. The shell checks binary digests,
selects the target tag, connects the native HIA text frontend to the
native HIA admission and object writer, and publishes bytes on success.
No C, LLVM, Python, external assembler, device access or execution of
generated objects participates in an assembly request.

## Borrowed-byte interface

The signature of the slice example on every target is

~~~c
#include <stdint.h>
uint64_t copy_slice(const uint8_t *input, uint64_t input_size,
                    uint8_t *output, uint64_t output_size,
                    uint32_t start, uint32_t count);
~~~

The return packs a `u32` status in the high half and a `u32` result in
the low half. The entry checks the input descriptor first, the output
descriptor second, then the overlap of the two half-open ranges.
Invalid descriptors return before touching either buffer with zero low
bits. This follows the native borrowed-byte ABI status order.

| Status | Meaning |
|---|---|
| 0 | The HIA function returned normally |
| 1 | The current length exceeds 65,535 bytes |
| 2 | Positive admitted length and a null pointer |
| 3 | Pointer plus length carries out of 64 bits |
| 4 | Two nonempty ranges overlap |

Two adjacent ranges are permitted. An empty range can have a null pointer
or share the other base. A zero-byte subrange still requires an offset
within or at the end of its root. A subrange check uses
`offset <= size && count <= size - offset`. Both ranges are checked in
full before copying. Whole and range fills, byte stores and unaligned
little-endian 64-bit stores also check their complete footprint before
writing.

A failed instruction check traps through `ud2` or `udf #0`. Earlier
successful instructions retain their writes. For example,
[commit.hepta](commit.hepta) can commit the first byte then trap on
a word load or store. There is no rollback or normal status return in
that case. [clamp.hepta](clamp.hepta) shows how to handle invalid
indices explicitly inside HIA instead.

Callers must provide live, untagged, stable mappings of the declared
sizes, with read access to the input and exclusive read/write access to
the output. These buffers must be separate from the callee's stack and
code. Numeric ABI checks cannot validate mappings, pointer provenance,
concurrent access or physical aliases through distinct virtual mappings.
A program can trap or loop forever. Use process isolation for testing.

## Profile and implementation

- One private HIA v1/v2 function in Core v8 or v9. The command uses this
  function as a globally visible foreign entry. Explicit scalar `exports`
  lists and return-loan metadata are rejected. Effects must be exactly
  `read`, `write` and `trap`. The symbol can have at most 63 identifier
  bytes. Leading underscores, `main`, `start` and native ABI runtime
  imports are reserved. Choose a unique final symbol.
- The function must contain a static input load or copy, and a write
  instruction. Blocks can use either root at any argument position,
  at most once per type. The graph supports `jump`, `branch`, `ret`,
  joins, non-first entry, backward edges and self edges.
- Buffer operations are `buffer.len`, `buffer.load`, `buffer.load.u64.le`,
  `buffer.store`, `buffer.store.u64.le`, `buffer.copy`, `buffer.copy_range`,
  `buffer.fill` and `buffer.fill_range`. The write operations produce no
  SSA value. Mutating the input, extra roots, allocation, internal calls,
  overlapping moves and additional subviews are outside this profile.
- Unsigned types are `u8`, `u32`, `u64` and `usize`. Scalar operations
  include constants, wrapping casts, wrapping add/sub/mul, bit operations,
  boolean operations, six comparisons and `select`. Checked add, subtract
  and logical right shift are limited to the two unsigned 64-bit types.
- Limits are 16 blocks, 12 block parameters, 40 total edge arguments,
  128 definitions including block parameters and operation outputs,
  and 65,536 bytes of framed Core. Code limits are 8,192 bytes on x86
  and 4,096 on ARM. Frontend and admission arenas can impose earlier
  limits.

The input root remains in `rdi/rsi` or `x0/x1`. The output initially
uses `rdx/rcx` and moves to `r10/r11` on x86, or stays in `x2/x3` on
AArch64. The optional scalars use `r8d/r9d` or `w4/w5`. Every call
reserves a 1,152-byte stack frame. Two-phase scalar edge moves use
staging slots below the SSA slots, skipping each root position. Root
identity follows from the two distinct parameter types, whole-Core
admission and the absence of any descriptor-producing operation in the
accepted subset. Copy and fill use scalar loops. No speed claim is made.

## Reproduce the evidence

The recorded replay used Linux x86-64 with `memfd_create`, Hepta's
Python dependencies, Z3 4.15.4, GNU as, Ubuntu Clang/LLD 21.1.8 and
qemu-aarch64 10.2.1. Earlier Clang/LLD 20.1.8 runner digests are
retained. The aggregate source/object/call digest is identical across
these two toolchains. Linked caller images and report digests can differ.

~~~sh
python3 -IB "$d/check.py" --hepta "$PWD" --install "$work/bin" \
  --llvm-bin "$LLVM_BIN" --qemu "$QEMU_AARCH64" > "$work/report.json"
diff -u "$d/observed.json" "$work/report.json"
python3 -IB "$d/author.py" "$PWD" > "$work/mutable.hepta.inc"
cmp "$d/mutable.hepta.inc" "$work/mutable.hepta.inc"
~~~

[author.py](author.py) is optional authoring provenance. The checked-in
HIA prefix and the repository admission body, patched only for framing
and entry naming, form the HIA backend compiled by [build.sh](build.sh).
[oracle.py](oracle.py) reconstructs assembly mnemonics from verified
Core for separate GNU as and Clang encodings. [snippets.py](snippets.py)
contains the reference sequences also used to derive instruction bytes
during development. This cross-check shares the lowering plan.

The [replay](check.py) verifies eleven programs in both spellings for five
targets, 110 object generations. Both spellings give identical complete
objects per target. Machine text must match the reference encodings.
ARM envelopes are reconstructed with the hosted ELF and Mach-O writers.
The x86 checker examines text, symbols and stack metadata. All nine
buffer operations and all 31 supported opcodes occur in the
fixture set. There are 63 rejection attempts across 33 controls.

[fixtures.py](fixtures.py) provides an independent byte model. The
hosted VM and this model compare each return or trap plus both final
buffer digests on 206 snapshots. They include zero and maximum lengths,
unaligned word accesses, short outputs, boundary, near-boundary and
full-width indices. Additional ABI cases cover overlapping, touching,
wrapped and null descriptors. Invalid descriptors are tested directly
on the native ABI because the VM accepts separate valid snapshots.

[caller.py](caller.py) checks the digest of each initial and expected
memory image through a pinned aggregate ledger. The replay verifies the
Linux executable digest before invoking any test program. Each call runs
in a fresh child with a private shared data file and disabled core dumps.
The six 65,536-byte spans hold a guard, read-only input, guard, writable
output, guard and read-only call header. Valid nonempty ranges are
tested at both ends of their spans. The adjacency and alias controls
also use offset pairs in a single mapping. The parent compares all
393,216 mapped bytes against the complete expected image after each
return or trap. It accepts SIGILL for a language trap and rejects a
memory fault.

| Linux execution | Returns | ABI refusals | Traps, unchanged | Traps, earlier writes retained | Total |
|---|---:|---:|---:|---:|---:|
| x86-64 native | 368 | 154 | 86 | 16 | 624 |
| AArch64 QEMU user mode | 368 | 154 | 86 | 16 | 624 |

The 102 trap observations per architecture match VM bounds errors.
SIGILL and the observed bytes do not uniquely identify the faulting
instruction. The byte comparison checks final state and cannot detect
a transient write that is later undone.

Android, macOS and iOS each passed an SDK-free cross-link checking all
eleven symbol bodies and platform metadata. Android and Linux ARM64 use
the same generic AAPCS64 ELF. Apple Mach-O objects specify macOS 13
or iOS 16 device targets. The Apple linked images are unsigned.
No SDK, application loader, mobile runtime or physical device was tested.

[bounds.py](bounds.py) checks local descriptor arithmetic, alias and
range guards, individual loop and store steps and stack-slot separation.
Z3 found no counterexample for 19 claims and found all four intentionally
incorrect controls. These are local claims under modeled semantics.
They do not establish instruction decoding, end-to-end equivalence,
termination or absolute safety.
