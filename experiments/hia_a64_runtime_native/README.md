# Native ARM64 self-build with HIA startup and runtime

Starting from one pinned ARM64 cold compiler, HIA rebuilt the
[startup emitter](../hia_a64_start_native/start.hepta), the
[runtime emitter](runtime.hepta) and the original
[native compiler](../hia_a64_native/native.hepta) under QEMU Linux user mode.
The bootstrap consumes **no C object, assembler input, external linker or
prebuilt start.o**. Three successive linked generations of all three
executables were byte-identical. The two support objects were regenerated
in each generation.

| Product | Bytes | SHA-256 |
| --- | ---: | --- |
| start.o | 1,416 | e71ddfb6227bd130b3ebb8c30484caa321c335ab670a048437685e3f3a3cf06b |
| runtime.o | 4,968 | 76263fcb609bd7ae69170f9f2e30408093b82bcf7c5f23da670e8d5b9eb804e4 |
| Native compiler HIA text | 268,384 | 9a34158dd74b89a02984868f62eb1897eb47e8f709f2497196b0340dc6e9907c |
| Native compiler ELF | 327,680 | 05f012a849b698443dc178154309426d2c8db65874109267d726a5e236c9d73b |

The native compiler's source, SSA packet, instructions and relocatable
object match the earlier [Android build](../hia_a64_native/generations.json).
The complete executable changes because the new observer changes code and
data layout. Its HIA text begins at byte 3,312. The writable segment now
reserves 5,439,488 bytes, up from 4,325,576 in the C-supported build.

## What ran

1. The ARM64 [cold compiler](../hia_a64_cold/README.md) compiles all three
   HIA files to independent static programs using its own integrated caller.
2. The first two programs emit start.o and runtime.o. The third program
   takes those bytes and each of the three source files. It emits three new
   executables, including itself. The driver also requests its own SSA
   packet, AArch64 text and ELF object separately.
3. The driver repeats step 2 twice with the returned executables. All guest
   binaries and support objects come from preceding HIA calls. The host
   admits Core, checks the authoring expansion and independently compares
   full instruction, relocation and image bytes before guest execution.
4. An additional batch exercises the new runtime. Including the framing
   controls, the bootstrap path uses 20 guest processes and 38 HIA calls.
   The optional C comparison runs only after this path completes.

## Runtime contract

[program.py](program.py) adapts the cold observer's logical register
statements. It calls the separately generated `observe_leaf` with a
184-byte context. It checks the call result, stack alignment and restoration,
x18, x19–x29 sentinels, read-only input and buffer canaries. It reports loaded
code before and after each batch and checks the process mapping and EOF.
The runtime defines `observer_main`, `observer_context`, `memset` and `abort`.
It obtains the HIA entry and text boundaries through relocations.

[generate.py](generate.py) uses the repository's typed HIA Builder. HIA
assembles register operands, resolves 49 local labels, emits 43 ELF
relocations and writes the object. [inspect_object.py](inspect_object.py)
checks the 668 primary and four abort instructions against a separate encoder,
plus relocation bytes, symbol bindings and data sections. The encoders
share a register-level program. Standalone memset and abort exports have
static encoding checks. External calls to them remain untested.

The emitter consumes `HIA64RT1` followed by a little-endian u64. Zero
selects normal BSS. One adds 65,536 bytes to the writable reservation
and changes only one byte of the emitted object. That variant is inspected
as data only. The emitter requires 8,192 output bytes and 6,720 scratch
bytes. Its object targets the existing private three-object linker ABI.

## Reproduce

Use a trusted checkout of Hepta revision
`13127fddfeb53bae9c595f2df8f5b1cc92237fd9` and its Python dependencies.
The seed is `cold.arm64.executable` from the
[earlier cross build](../hia_a64_x86_replay/README.md) with SHA-256
`4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f`.
Use the same [pinned static QEMU 10.0.13](../hia_a64_x86_replay/COLD_QEMU.md).
Run in this directory with an existing writable scratch parent outside the
source trees on an executable filesystem.

```sh
python3 -IB replay.py --root "$root" --cold "$cold" --qemu "$qemu" \
  --start ../hia_a64_start_native/start.hepta --scratch "$scratch" \
  --output "$scratch/runtime.o"
```

The optional output path must be new. The driver checks the report against
[results.json](results.json). The bootstrap uses temporary private storage,
an empty interpreter prefix, a minimal process environment and a 20-second
wall limit per guest. QEMU Linux user mode shares the host kernel. This
experiment uses fixed trusted programs and adds no physical device result.

To compare with the old observer, add `--compare-runtime "$runtime_o"` using
the unmodified 7,728-byte [Debian runtime.o](../hia_a64_support_replay/README.md).
The same 119,808 bytes of runtime-emitter instructions ran under each
observer. Ten calls and nine malformed batches matched for the observables
checked, including payload bytes, statuses, readback lengths and unchanged
output flags. Elapsed times are validated for range and excluded from
equality. The comparison caught a difference in when the full-readback
length check ran. The HIA observer now sends the 24-byte observation row
before exiting with status 75, as the C observer does.

This establishes a bounded self-build from the specified cold seed.
Python still orchestrates execution and validates Core and products.
The runner relies on Linux system calls and QEMU. This experiment does
not change the shipped compiler, cover arbitrary HIA programs, or establish
general runtime equivalence.
