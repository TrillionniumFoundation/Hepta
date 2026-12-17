# Current Core private modules: bounded Linux x86-64 profile

The current 127-function self-host compiler can now be emitted as real native
modules, linked through its private argument/result/budget ABI, and used to
rebuild its original complete flat compiler byte for byte. The new HIA-authored
module object producer and HIA-authored linker can also be emitted through this
same module profile. Their linked private entries reproduce the Core, producer,
linker, and both module placement orders byte for byte.

This result applies to the exact **28-operation, Linux x86-64 profile** described
here. The retained controls made **53 native calls**: 12 bootstrap/module
controls followed by 41 cycle and refusal controls. Five controls ended in a
real kernel SIGILL at an intended guard. All calls used the existing process
owner, with 20 seconds for work and 3 seconds for cleanup. The complete raw
observations remain separate from the compact public result in
[the derived result](../evidence/hia/core-private-module-v1/actual-summary.json).

## Scope and source bodies

The first module cut preserves the original bytes and names of every function.
It does not replace imported functions with dummy bodies. The cut starts from
the complete original self-host source with SHA256
18382c05e9ec42e0fdad06f03be6c4aacfd164dbd190b0a6b8a35a11df93dd23.

| Module | Definitions | Blocks | Operations | Imports | Exports |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current Core library | 90 | 956 | 4,806 | 0 | 46 |
| Current Core entry | 37 | 572 | 3,381 | 46 | 1 |
| Private module producer | 97 | 1,339 | 6,584 | 0 | 1 |
| Private module linker | 27 | 662 | 2,565 | 0 | 1 |

There is no Core-library-to-Core-entry dependency. The original recursive
f45 stays inside the library, and the original f110 bool parameter is
preserved in a real cross-module interface.

Each producer input retains the existing limits: 1 MiB input, output and
workspace; at most 128 definitions plus imports, 1,536 blocks, 8,192 operations,
256 blocks in one function, and 16 logical parameters or block arguments.
The separate linker application retains its existing 8 MiB input/output,
16 MiB workspace and 64-object bounds. These linker bounds do not enlarge
the compiler's ordinary profile.

The accepted module operations are:

    const, buffer.len, int.cast,
    compare.lt, compare.gt, compare.ne, compare.eq, compare.ge, compare.le,
    buffer.fill_range, buffer.store, buffer.load,
    buffer.store.u64.le, buffer.load.u64.le,
    call, int.sub.wrap, int.add.wrap, int.mul.wrap, select,
    bool.and, bool.or, int.shr.checked, int.shl.checked,
    bit.and, bit.or, bit.xor, int.div.checked, int.rem.checked

Module function parameters are u64, bool, readbuf or mutbuf; the single result
is u64 or u32. Local unsigned scalars also include usize and u8. Casts in this
profile use explicit wrap mode. Checked division and remainder require matching
unsigned operand/result types and the trap effect. Their emitted zero-divisor
check executes UD2 before DIV; the upper dividend half is cleared before
unsigned DIV. Signed and owned-resource module interfaces are outside this
profile.

## Private ABI and budget

| Register or location | Meaning |
| --- | --- |
| RDI | Pointer to caller-owned 16-byte logical argument slots |
| RSI | Pointer to caller-owned scalar result storage |
| RDX | Packed remaining stack/depth value, not a pointer |
| [rbp-8] | Original result pointer saved by the callee |
| [rbp-16] | Remaining live budget saved after the callee's guard |
| RAX | Unspecified at the module boundary; callers read the RSI result |

A resource slot contains its pointer and length. A scalar uses word zero.
Internal scalar word one is unused and need not be initialized by the
existing private caller. The external canonical encoding helper requires it
to be zero. Bool word zero must be 0 or 1. Encoding checks do not establish
buffer lifetime, disjoint mutable authority, or validity of an arbitrary
external pointer; the caller must own and retain these regions.

The initial budget is (6,291,456 << 9) | 256, or 3,221,225,728.
Its low nine bits are remaining call depth; its upper bits are remaining
private stack bytes. A function checks the live value before probing or
using its frame, then subtracts (frame_bytes + 16) * 512 + 1.
A normal call reloads the saved parent's RDX value from [rbp-16].
A direct self tail call stages all arguments and jumps to the declared entry
block after the original prologue, retaining the same frame, result pointer
and saved budget. No cross-module wrapper resets the budget.

The actual low-depth control called a tail-recursive imported function twice
from the same parent, with 10,000 tail iterations and only two remaining
levels. The sibling call therefore also tested reuse of the saved parent
budget. With one level and the same 6 MiB stack allowance, the callee guard
raised SIGILL after the caller's earlier output store; later stores did not
occur. A budget word of 1 has zero stack allowance and is a separate negative
control.

## Object and link framing

HIACPR01 carries exact source bodies and full import/export signatures.
The independent packet reader validates every actual function, block, local
operation, call interface and graph edge in its declared domain.

The HIA object producer emits canonical ELF64 ET_REL objects with marker
HCP1, seven sections and full typed private symbol names. Exports point to
the real function prologue, before its depth/stack guard. Imported E8 fields
remain zero and have R_X86_64_PLT32 RELA records with addend -4.
Internal function and CFG relocations are resolved by the HIA producer.

HIACPL01 carries one full typed entry name and up to 64 complete objects.
The HIA linker checks the complete typed names, resolves all declared imports,
rejects duplicate/conflicting definitions and unsupported object layouts,
and applies each signed rel32 as S - P - 4 exactly once. An independent
reader checks every placed text byte against the retained objects, allowing
changes only at the declared relocation fields, and recomputes those fields.

The resulting ELF has RX text, no runtime data segment, and a non-executable
stack declaration. Its OS process entry is UD2. A 256-byte HIACPAB1
descriptor appended outside the ELF identifies the actual private entry,
its complete logical signature, RX bounds, slot size and initial budget.
A reviewed owner adapter initializes RDX once and makes the three-register
private call. This is a callable build product; direct OS process execution
does not supply that private ABI.

## What the actual controls established

The starting native compiler component was 650,904 bytes with SHA256
ec1517bb81ae24c2d562ab7a7639127e213ce01b85b05a01cf7e2c290be4e15d.
Its complete retained B1/B2/B3 bytes and exact current input source were read
before reuse. Reusing this component does not transfer an earlier whole-tree
or release qualification.

After that component emitted the new object producer and linker, real HIA
execution emitted all four module objects and linked the Core, producer and
linker. The linked private Core reproduced the exact 650,904-byte compiler.
The linked private producer and linker then reproduced every original object
and linked product, including reversed module placement. No Python emitter
or system linker created these module objects or final images.

The native controls also covered the actual bool import mismatch, repeated
mutable-origin rejection and a distinct-origin positive pair, old packet and
object markers, a wrong typed entry, an incorrect RELA addend, unresolved
imports, unsigned division/remainder with high-bit u64 values, zero divisors,
and zero-length output/workspace sentinels. Negative traps required actual
SIGILL and complete process-owner cleanup; a Python validation exception was
not accepted as a native trap.

## Remaining boundaries

This is a bounded executable self-hosting result, not a proof of arbitrary
HIA programs, complete source-body-to-ISA refinement, absolute safety, or
whole-tree release readiness. The independent representation readers do not
decode all machine instructions or prove ownership for arbitrary callers.
The five intended traps are behavior checks, not a universal safety theorem.

The explicit [ordinary build](hia_core_private_backend_build.md) now creates
this fixed backend bundle with ten additional owned native calls. The
[portable bundle checker](hia_core_private_backend_bundle.md) validates all
complete retained representations as data. The
[file-based consumer](hia_core_private_backend_emit.md) supplies separate
assemble, object and link operations through the pinned private entries. Its
three actual consumer calls compiled a new two-function program, emitted its
module object and linked its image; a fourth flat-compiler reference call
matched the assembled output and the complete one-MiB output buffer. The new
program artifacts were not executed. These ordinary interfaces retain the
original owner limits and do not change the default emit/run backend.

Catalog and Worker integration of this explicit bundle remains a separate
step. The finite qualification drivers preserve the exact seed, inputs,
process owner and observations, while the ordinary commands accept only the
fixed compiler images and file data. They are not an unrestricted executable
upload service. No claim of Rust/C++ performance superiority or
multi-architecture/mobile support follows from these Linux x86-64 controls.

