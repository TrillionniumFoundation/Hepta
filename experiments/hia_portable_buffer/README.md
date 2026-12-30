# Editable borrowed-buffer HIA on five targets

`hia-buffer` assembles one HIA source into a relocatable object for an
explicit target. The input chooses the graph, arithmetic, loads and result.
The loop that traverses the supplied bytes is part of the HIA function.
This experimental Linux x86-64 command leaves the existing commands and
their accepted inputs unchanged.

[sum.hepta](sum.hepta) folds the bytes with a caller-provided seed and
multiplier. [reverse.hepta](reverse.hepta) walks backwards, moving the
borrowed value through the third block argument. [select.hepta](select.hepta)
branches to a fallback for a missing byte. [at.hepta](at.hepta) traps on
the same invalid index. [word.hepta](word.hepta) supports unaligned
little-endian word loads and checked shifts. [scan.hepta](scan.hepta)
is the earlier paired scan, unchanged. Its exact bytes have no special
status in this assembler.

## Build and use

Set `ALL` to the trusted static `hia-all` seed from
`experiments/hia_all_pipeline` and run from the Hepta root. The private
build requires Bash, GNU coreutils, sed and patch. [build.sh](build.sh)
checks SHA-256 digests for the seed, sources, patched assembly and
generated executables. It uses a new installation directory.

~~~sh
set -eu
umask 077
d=experiments/hia_portable_buffer
work=$(mktemp -d)
bash "$d/build.sh" "$PWD" "$ALL" "$work/bin"
"$work/bin/hia-buffer" --describe
for target in x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu \
    aarch64-linux-android arm64-apple-macos13 arm64-apple-ios16.0
do
    "$work/bin/hia-buffer" "$target" < "$d/sum.hepta" > "$work/$target.o"
done
~~~

Keep `hia-buffer`, `frontend` and `buffer` in the private installation.
The launcher checks the executables, selects the 8-byte target tag, and
forwards input to two HIA executables. The first converts v1/v2 text
to Core. The second performs whole-program admission before assigning
slots, emitting code, patching branches and building the ELF or Mach-O
object. Only a successful request publishes object bytes on stdout. No
generated object is run by the command. Assembly requires no Python, C,
LLVM or external assembler.

## Accepted profile

| Feature | Scope |
|---|---|
| Input | HIA v1/v2, Core v8/v9, exactly one function, no explicit scalar `exports` list or return-loan metadata |
| Entry | First parameter `readbuf`, then 0–4 `u32` arguments, one `u32` result, effects exactly `read` and `trap` |
| Symbol | Function name up to 63 admitted identifier bytes, no leading underscore, `main`, `start` and the native ABI runtime imports reserved |
| Blocks | Up to 16, at most 12 parameters per block including at most one `readbuf`, at most 40 total edge arguments |
| Graph | `jump`, `branch`, `ret`, joins, non-first entry, backward and self edges |
| Storage | At most 128 block parameters and operation results combined, 65,536 bytes of framed Core, 8,192 x86 or 4,096 ARM code bytes |
| Unsigned values | `u8`, `u32`, `u64`, `usize`, `const`, `int.cast` with mode `wrap`, wrapping add/sub/mul and bit and/or/xor/not |
| Checked arithmetic | `int.add.checked`, `int.sub.checked` and `int.shr.checked` for `u64` and `usize` |
| Predicates | Six comparisons, `bool.and`, `bool.or`, `bool.not` and `select` |
| Read-only input | `buffer.len`, `buffer.load`, `buffer.load.u64.le`, at least one static load instruction |

The existing frontend and admission arenas can refuse inputs below
these caps. Calls, allocation, mutation, other roots and subviews are
outside the profile. A loop can run forever. The command provides no
termination guarantee.

## Foreign interface

Core permits explicit `exports` only for scalar signatures. This profile
uses the sole private function as an explicit foreign entry selected by
the command, with a dedicated checked ABI. The symbol is globally visible
in the relocatable object. Choose a unique name for the final linkage.
For [sum.hepta](sum.hepta) the declaration is

~~~c
#include <stdint.h>
uint64_t fold_bytes(const uint8_t *data, uint64_t size,
                    uint32_t seed, uint32_t multiplier);
~~~

The high 32 bits of the return value hold status and the low 32 bits
hold the result. Invalid descriptors return zero low bits before any
program load. Checks run in the following order.

| Status | Condition |
|---|---|
| 1 | Length exceeds 65,535 |
| 2 | Positive admitted length with null data pointer |
| 3 | Pointer plus length carries out of 64 bits |
| 0 | The HIA function returned normally |

A zero-length descriptor may have a null pointer. The program still runs
and can trap. Within the admitted range the caller must supply stable,
readable ordinary memory for the whole interval, with a valid ABI stack.
Hardware mapping, provenance, pointer tags and concurrent mutation are
outside the checks. Byte loads require `index < size`. Word loads require
`size >= 8` and `index <= size - 8` before the unaligned little-endian
read. An invalid load, checked add/sub overflow or shift count above 63
issues `ud2` on x86 or `udf #0` on ARM. These traps have no ABI return
value. Handle untrusted inputs in an isolated process.

The sole read-only root remains in `rdi/rsi` or `x0/x1` while the body
runs. The remaining arguments arrive in `edx/ecx/r8d/r9d` or `w2..w5`.
Each call reserves a 1,152-byte frame with 16 staging slots and 128
value slots of eight bytes each. Edge transfer snapshots every scalar
before updating any destination, preserving swaps and repetitions.
The root register pair survives each edge independent of its argument
position. Narrow results are normalized after each operation. This is
a stack-based backend without a global optimizer or speed claim.

## Replay

The recorded replay used Linux x86-64, Hepta Python dependencies,
Z3 4.15.4, GNU as 2.44, Debian Clang/LLD 20.1.8 and qemu-aarch64
10.0.13. Set LD_LIBRARY_PATH if needed by the local toolchain.
The test refuses Linux test images or source/object/call ledgers with
changed digests.

~~~sh
python3 -IB "$d/check.py" --hepta "$PWD" --install "$work/bin" \
  --llvm-bin "$LLVM_BIN" --qemu "$QEMU_AARCH64" > "$work/report.json"
diff -u "$d/observed.json" "$work/report.json"
python3 -IB "$d/author.py" "$PWD" > "$work/buffer.hepta.inc"
cmp "$d/buffer.hepta.inc" "$work/buffer.hepta.inc"
~~~

[author.py](author.py) is optional authoring provenance for the HIA
prefix. [offset.patch](offset.patch) adjusts the original admission parser
for the target tag. The build combines these pinned HIA inputs with the
repository Core admission body. The Python generation step is excluded
from the build and assembly paths.

The [replay](check.py) covers 12 programs and 25 operations. Two programs
come from splitting `benchmarks/hia_source_scan/scan.hepta` by function.
Other cases exercise a self-edge swap, the 128-slot limit, high unsigned
indices, the exact paired program and checked arithmetic. For each graph
both text spellings must yield identical objects on each target. All
120 generations agree with the separately assembled mnemonics from
[oracle.py](oracle.py). The mnemonic generator shares the lowering plan.
It checks encodings and branch displacements independently of the HIA
encoder. ARM writers reconstruct all object bytes and the x86 reader
checks the symbol, stack flag and code section. Rejected inputs cover
typed admission, unsupported features and malformed requests.

The hosted VM and a separate direct model agree on 357 snapshots including
the 65,535-byte limit. Each Linux runner makes 674 successful calls on
read-only mappings adjacent to guard pages or empty null inputs, 48
invalid descriptor calls, and 24 isolated trap calls. The VM attributes
20 traps to bounds and four to arithmetic overflow. The Linux check
requires SIGILL and rejects an accidental memory fault. SIGILL alone
does not identify a trap site. Only the digest-pinned test executables
run, natively on Linux x86-64 and under QEMU user mode on Linux AArch64.

ARM Linux and Android share a little-endian AAPCS64 leaf ELF. The Apple
objects use underscored names and distinct device platform fields for
macOS 13 and iOS 16. SDK-free cross-links check the 12 symbols and
preserved code bytes on Android, macOS and iOS. The Apple outputs are
unsigned. Results for packaging, loaders, SDKs, Android ART, Apple
simulators and physical devices remain open.

[bounds.py](bounds.py) checks local arithmetic properties in Z3, including
full-width byte and word guards, no address wrap under the ABI condition,
stack layout, parallel edge transfers, unsigned flag arithmetic and
branch displacements. Negative controls include overflow-prone guards,
signed comparison and a destructive swap. These claims use abstract
instruction semantics and admission assumptions. End-to-end correctness,
hardware behavior and arbitrary program safety remain unproved.
