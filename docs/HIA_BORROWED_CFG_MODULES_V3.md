# Finite borrowed CFG modules v3

## Scope

This opt-in profile connects the existing compiler functions f35, f38 and f39
to an actual HIA multi-module native object chain. Their original bodies and
read/write/trap declarations remain unchanged. The new work is object/backend
support for their finite control flow and an explicit borrowed entry ABI.
It does not establish f121, general Core module ABI or whole-stack self-hosting.

The separate v1 read-only and v2 single-block writable profiles retain their
source, names, markers, entry rules and rejections. A v3 build does not grant an
old profile new capabilities. There is no default compiler or MCP activation.

The accepted function shape is deliberately narrow:

- One to three blocks, with the entry declared first.
- Every jump/branch edge targets a later declaration; every block is reachable.
- Each function and each block has exactly one first mutbuf, followed by zero
  through fifteen u64 parameters. All functions return exactly one u64.
- Every edge transfers the current block's descriptor into the target block's
  first slot. It cannot manufacture, duplicate or change the resource origin.
- All declarations retain the effect set read/write/trap (mask 14).
- Internal bool values may be produced by constants or u64 compare.eq and used
  by branch. Bool is type code 5; u16 code 10 is not admitted by this profile.
- The old writable operations retain their order and semantics: const, call,
  the three explicit wrap/zero-extension casts, buffer.load, buffer.store,
  checked u64 shifts, wrapping arithmetic and bitwise and/or/xor.
- Terminators are ret, jump and branch. Local/direct or mutual recursive calls
  remain rejected by the original object call graph; module import cycles
  remain rejected by the original native module graph.

These are profile restrictions on the new object entry. HIA Core and the full
self-host compiler already support wider control flow. This profile does not
claim that the HIA language lacks those features.

## Exact original functions and fault order

The fixture reads the complete fixed 466227-byte source at
`tests/fixtures/hia_selfhost_afe63724.hepta`, verifies its SHA256,
admits that complete Core, and independently checks each exact function span
including its final LF. It also verifies the complete three-function closure
before constructing the module workspace.

This immutable fixture is the exact `examples/hia_bootstrap/selfhost.hepta`
from Git commit `1f42d962952a9ab76ac9d09be453d074e587b7fb`.
The current compiler remains at `examples/hia_bootstrap/selfhost.hepta` and
has its own generation and qualification. Results for these retained function
bodies establish only this finite historical witness.


| Function | Source bytes | Blocks | Operations | Signature |
| --- | ---: | ---: | ---: | --- |
| f35 | 608 | 3 | 11 | (mutbuf, u64) -> u64 |
| f38 | 1153 | 1 | 30 | (mutbuf, u64, u64) -> u64 |
| f39 | 1050 | 1 | 27 | (mutbuf, u64) -> u64 |

The complete source Git blob is
87bcf08aeec70fb62379ad18ec1e7d7169167685 with SHA256
afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76.
Exact span SHA256 values are in tools/hia_compiler_borrowed_cfg_workspace.py.
No source body is rewritten into a host equivalent or replaced by a stub.

f38 writes four little-endian low bytes of its full u64 input. Each address
offset uses the original u64 wrapping addition and conversion to usize, then
the byte store checks that index. f39 reads four bytes in the same order,
zero-extends them and returns a u64 value.

f35 first reads the word at offset 40. If nonzero, it returns zero without
accessing offset 104. If zero, the selected arm writes the low 32 bits of the
supplied u64 at offset 40, reads the word at offset 24, then writes that word
at offset 104. Those accesses are not speculated into the unselected arm.

Distinguishing cases include:

- A 44-byte buffer with a nonzero word at 40 returns zero without accessing
  104 or changing any byte.
- A buffer shorter than 44 traps during the first read, before any store.
- A zero word at 40 with a 44-byte buffer updates bytes 40–43, then traps at
  the first write to 104. The earlier write remains visible.
- Lengths 105, 106 and 107 preserve one, two and three bytes of the later write
  at 104, in addition to the complete earlier write at 40, before trapping.
- Length 108 completes both writes and returns zero.
- Values with nonzero high 32 bits still store exactly their low 32 bits.
- Direct f38/f39 entries expose offset overflow, short buffers, byte order
  and zero-extension without hiding those behaviors behind f35.

Partial writes are not atomic and are not rolled back on trap. The parent must
observe actual shared bytes after complete cleanup; a host model or a pre-trap
child print is insufficient.

## Native ownership of the new steps

Complete JSON/Core admission and the real native module graph remain. The
private linked Core is constructed without public scalar exports and fully
verified in that representation. Logical module exports and the external
owned-buffer ABI remain separate identities. The existing Core rejection of
public resource exports is unchanged.

The HIA packet frontend uses the existing JSON decoder/Core renderer, including
all blocks. Python slices modules and collects calls from every block; it does
not render assembly, pack numeric type/effect records, emit instructions or
relocate target text.

The new HIA object owner performs bounded block-name discovery, full subset
parsing, reachability and forward-edge admission, and single-resource-origin
checks. It emits u64 equality, real conditional branches, parallel block-slot
transfer and local block relocations. Parallel transfer captures all source
slots before replacing destination slots; both the pointer and length words
move together. Per-byte access and checked-shift instructions are retained.

The existing four admission/size/emission passes remain. No instruction, node,
relocation, function, block, SSA or byte capacity is increased.

## Explicit versioned ABI

| Boundary | Exact value |
| --- | --- |
| Build profile | hia.borrowed-cfg-module-native.v3-linux-x86_64 |
| Object profile | hia.borrowed-cfg-u64-slots.v3-linux-x86_64 |
| JSON representation | hepta.hia.borrow-json.v3 (24 UTF-8 bytes) |
| Object packet magic/version | HIABORC3 / 3 |
| Internal ELF e_flags | HBC3 |
| Link packet magic | HIABRL03 |
| Descriptor magic/version | HIABABI3 / 3 |
| Hidden symbol prefix | .hia_borrowed_slots_v3. |
| Public symbol prefix | .hia_borrowed_v3_m7_r1_e0e_p |
| Logical slot size / descriptor size | 16 / 256 bytes |
| Required authority | owned-exclusive-mutbuf.v1 |

HBC3 is an internal ET_REL marker, not ordinary SysV object compatibility. The
linker retains its bounded ELF, section, symbol and relocation checks. Its
descriptor selects an actual public symbol with a 13-byte wrapper and binds
object index, symbol index, signature, linked RX extent and full image. An
implicit offset after an OS trap is not an entry-location protocol.

The trusted adapter has the explicit C boundary
u32 status(void *logical_slots, void *u64_result). Slots carry one owned mutbuf
pointer/length pair, then u64 values with zero second words. The result remains
full u64. Ordinary OS startup instead reaches the deliberate UD2 refusal.

A pointer/length pair, an authority string or a descriptor does not prove valid
memory. The test adapter creates one fresh O_EXCL/0600/single-link shared file
in a private 0700 directory. It owns the mapping and canaries, constructs the
slots itself and keeps storage alive for the call. No caller address, imported
fd, mutable alias or pre-existing storage is accepted. The parent inspects
only after the original owner reaps the process tree. Hostile same-UID
interference is outside this trusted fixture assumption.

## Build and retained material

The explicit command is:

~~~sh
python -I -B tools/compile_hia_borrowed_cfg_modules.py \
  --source workspace.json --output /absolute/new-build --entry f35 \
  --memory-authority owned-exclusive-mutbuf.v1 \
  --graph-manifest /absolute/graph/manifest.json --graph-manifest-sha256 SHA256 \
  --object-manifest /absolute/object/manifest.json --object-manifest-sha256 SHA256 \
  --frontend-manifest /absolute/frontend/manifest.json --frontend-manifest-sha256 SHA256 \
  --linker-manifest /absolute/linker/manifest.json --linker-manifest-sha256 SHA256
~~~

Each source-tree CLI selects its own canonical repository root before imports,
including the displayed isolated Python invocation; it does not rely on an
ambient installed copy of Hepta. The complete-source guard still runs in the
actual builder.

All four images bind the same compiler and complete-source cold identity. The
new candidate builders use borrowed-cfg-module-object,
borrowed-cfg-module-frontend and borrowed-cfg-module-linker; the graph owner is
unchanged. The build links but never executes its ELF.

Retained files include the original workspace, canonical internal linked Core,
graph receipt, every per-module frontend JSON/packet/assembly, all objects,
linked ELF, linked.borrowed-cfg.bin, entry-abi.bin and build.json. The build
record binds cfg_profile=one-to-three-topologically-ordered-blocks.v1.
Current-source and image identities are checked around native entry and after
publication. Ambient manifest selection or native scopes are refused.

The child is tests/hia_borrowed_cfg_owned_adapter.py. Its closed request schema
is hepta.audit.owned-borrowed-cfg-fixture-request.v3; storage names match
owned-cfg-*.bin. It re-reads complete Core, graph, objects, image and descriptor
before entry. Normal reports use hepta.audit.owned-borrowed-cfg-full-u64.v3.
Traps require the parent's original owner/cleanup record and actual bytes.

## Budgets and qualification

| Bound | Value |
| --- | ---: |
| Object source/output/workspace, each | 1 MiB |
| Functions including imports | 128 |
| Global blocks / existing per-function ceiling | 1536 / 256 |
| This profile's accepted blocks per function | 1–3 |
| Function or block parameters | 16 |
| SSA values per function | 2048 |
| Instructions / relocations | 8192 / 12000 |
| Frontend JSON bytes / nodes / depth | 8 MiB / 1048576 / 128 |
| Link input/output, each / workspace | 8 MiB / 16 MiB |
| Individual owned observation / compiler child | original 2 / 20 seconds |

Fresh cold and Native retain the original deadlines and cleanup. SIGILL keeps
the original QUALIFICATION_FAILED owner status. The negative control passes
only when the expected signal, timing, cleanup and actual bytes match.

At authoring time, new generation, loader, Source, fresh cold and Native results
are pending. Exact generated bytes and capacities must come from the official
generators. No result from v2 or another platform is transferred to v3.

## Remaining common-backend extension points

| Requirement | Exact current boundary |
| --- | --- |
| First readbuf or a second mutbuf | HIA borrowed_signature, cfg_block/cfg_edge; host _finite_borrowed_cfg_source; import/export descriptors; adapter authority and alias checks |
| Joins of several resource origins | Replace the single-origin induction with checked per-parameter origin and rights maps, preserving consistency at joins |
| Larger or non-topological CFG | module_function/cfg_edge reachability and label admission; add checked work-list traversal without deleting old guards |
| Loops | Separate cyclic-CFG resource-state checks; two-second observations do not prove termination |
| Mixed signatures | Preserve f96/f98 mask14 although their arguments are scalar; do not remap them to effect-zero |
| f112/f113 | Their readbuf+mutbuf and 8/9 blocks exceed this profile |
| f121 | Its 21-block body and ten-function closure remain open |

The f121 dependency closure is f37, f36, f39, f112, f113, f38, f35, f96, f98
and f121. Connecting f35 removes one concrete gap inside that closure. It does
not claim the remaining functions or whole compiler are qualified through this
module ABI.
