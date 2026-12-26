# Explicit HIA source u32 call validation

The existing supplied-byte checker now has a separate shared-object layout:

`hia.safe-core.pure-u32-hia-source-scalar-calls.elf.x86_64.v1`

It requires `profile_version=2` and returns the profile identity
`hia.safe-core.pure-u32-hia-source-calls.supplied-shared-elf.x86_64.v1`.
It independently checks original Core, object and final ELF bytes. It invokes no
producer, linker, loader or generated program and grants no execution authority.
It is not selected by ordinary Agent/MCP, and it adds no catalog input schema.

## Closed source and object domain

Fresh ordinary Core admission is followed by the existing bounded call-graph
admission: primitive v8, two to four functions, one export, every function
reachable, an acyclic call graph and one normally returning block per function.
Each function has one u32 parameter and one u32 result, with no effects. This
slice permits only constants, direct calls, `int.add.wrap` and `int.sub.wrap`.
No loops, branches, resources, trapping operations, casts, mixed widths or u32
static process-result contract are added.

The source producer's complete anonymous private-body partition and single
public wrapper are derived from actual decoded call targets and returns. The
same exact seven-section object inventory, zero imports/relocations, complete
text coverage, body count and reachability rules apply. Source and machine
function names are not assumed to correspond; the exported all-input semantic
proof relates their actual behavior. The existing closed GNU ld shared-image
binder still checks original text, segments, loader symbols, lookup tables,
dynamic metadata and permissions. GNU ld remains an explicit intermediate
linker, not an HIA-authored shared linker.

## Separately selected 32-bit instructions

The earlier `selfhost_u32_forms` flag admits exactly `89 c0` (`MOV EAX,EAX`) and
requires `selfhost_scalar_forms`. Its default remains false. That move clears
the upper half of RAX and preserves flags. The new
`selfhost_u32_arithmetic_forms` flag additionally requires the original u32
selection. It admits only these two exact narrow ALU encodings:

| Bytes | Instruction | RAX result | CF | ZF |
| --- | --- | --- | --- | --- |
| `01 c8` | `ADD EAX,ECX` | Zero-extended low 32 bits of the sum | Carry out of bit 31 | 32-bit result equals zero |
| `29 c8` | `SUB EAX,ECX` | Zero-extended low 32 bits of the difference | Borrow out of bit 31 | 32-bit result equals zero |

Both inputs use their low 32 bits. RCX and every other register remain unchanged
by the instruction. The model does not reuse 64-bit carry or borrow. Only CF/ZF
are modeled here; the existing decoder does not consume OF/SF/AF/PF conditions.
This domain is consistent with Intel's [ADD specification](https://intel.github.io/SDM/instruction/ADD.html),
[SUB specification](https://intel.github.io/SDM/instruction/SUB.html), and the
32-bit general-register write rule in [Intel SDM Volume 1, section 3.4.1.1](https://cdrdv2-public.intel.com/671436/253665-sdm-vol-1.pdf).

Other narrow register pairs, memory operands and prefixes remain refused. The
original 64-bit forms are unchanged. The old default, old selfhost-u8 and the
MOV-only u32 selection still refuse these arithmetic instructions. The new
supplied-u32 layout explicitly enables both u32 gates in the complete object
decoder and byte executor. The u8 shared and zero-argument static layouts keep
their original source and decoder selection.

## Independent checks

`tools/qualify_hia_source_u32_arithmetic.py` retains 56 solver queries against
the actual byte executor: 50 expected UNSAT and six expected SAT. It checks
nonvacuity, complete normal return, full RAX zero extension, stack/saved-state
rules, caller memory, all 15 other registers and all six supported CF/ZF
conditions. The separate reference uses 33-bit input extensions to derive
32-bit result and carry/borrow. The expected SAT controls expose differences
from incorrect full-width results or full-width carry rules.

Its optional `--native` witness compiles normal arithmetic controls and checks
the disassembly contains the exact two instruction sites. The actual run
retains 1,112 observations of complete RAX, unchanged RCX, CF and ZF across
boundary values and unrelated high halves. These are finite CPU observations;
they do not prove the complete ISA or the Python implementation sound.

The full artifact checker retains the same five original obligations, in the
same order: nonempty caller contract; memory bounds; SysV stack/saved state;
terminal outcomes; and equality of Core/final-machine return, abort and caller
bytes. Its 60,000 ms maximum, source/call/expansion limits and stack/path/step
limits remain unchanged. No receipt or finite test result replaces those
fresh all-input obligations.

## Real source-produced fixtures

The two normal programs exercise a repeated helper and a call chain of depth
four. An independent source export was materialized from original Git blobs at
Hepta `0e494f6ef72109fd58cd4db07af5b072f92d1dfe`, tree
`9344da92d89c1984c3c6e264c0306f8326bc56b2`, using all 1,572 paths and SHA-256
values from the original complete-pipeline manifest. Source bytes and modes
were checked before and after production. The unchanged
`build_core_pipeline_object` API accepted that original manifest/source binding
and used its original 20-second limit for each case.

The actual HIA pipeline executable has SHA-256
`745c2d7a07e7b52a0dfda477b687e05a08109641aa67ee2968ca7644b5ab90aa`, with original
manifest SHA-256
`659c9feae9c22d10a0ea9c5d97916eaef4301a02b17460ff3ea84958de3e1dfc`. Its original
exact-source cold chain has equal B1/B2/B3 SHA-256
`cbaab3c5077d46bd1b7466e3b35571da473efc48147fa1e9893a0b321e718e91`.
Actual GNU ld linked the resulting original objects. Complete public-API
receipts, linker processes, byte snapshots and source inventories are retained.
The fixture records these original identities; it does not qualify a different
checkout or installed producer.

| Case | Original object SHA-256 | Final shared ELF SHA-256 |
| --- | --- | --- |
| Repeated helper | `8f7a9d8a5dd2a3e33700ba21a9fc127f1073cd92ef8a760034627e958e4d039d` | `7d5bb238f465dae0bb12095af359abaf2c7435f71149d06ab6aafabbc7b06ac7` |
| Depth four | `6547fda2d79a008d9d107ca3b03756b6f86001143cdaab702f2de615b829ef04` | `0dbe65d68be05801df090f8a222bce5817bbacad003180404608e7a21dc43acf` |

Both original pairs passed fresh five-obligation checks, including arbitrary
argument high bits and normalized complete RAX returns. A different valid Core
is refused at the fifth obligation. The existing read-only
`tools/check_hia_safe_core.py` accepts the explicit u32 layout and retains all
three pinned inputs and every query. No generated HIA program was executed in
this production/proof run; the instruction witness is a separate normal CPU
control. The separate [u32 live-binding interface](HIA_SOURCE_U32_CALLS_LOADED.md)
now revalidates these original artifacts, binds their complete live executable
bytes, and observes the mapping before and after actual u32 ABI calls.
Agent/MCP selection, leases and owner replay still need their own integration
and qualification.

The trusted independent Python Core/x86/ELF models, identified Z3, conforming
loader and caller stack remain assumptions. This is a bounded model refinement,
not whole-language safety, formal verification of the checker, arbitrary
concurrency, hardware fault or side-channel proof.
