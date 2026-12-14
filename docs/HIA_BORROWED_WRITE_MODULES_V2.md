# Writable borrowed module ABI v2

This is a separately selected Linux x86-64 module profile for one mutable
borrowed byte region and scalar u64 arguments. It adds actual native
`buffer.store` emission, u64-to-u8 wrapping and unsigned checked right shift to
the bounded module chain. The original read-only borrowed v1, scalar module,
helper and packet profiles remain unchanged.

The source implementation and generated outputs do not by themselves establish
a successful generation, cold bootstrap or Native result. Each result must be
bound to the exact complete source from which its compiler and images were
built. This profile does not activate an MCP route or permit executing a
produced ELF through an existing Typed compile-only tool.

## Existing HIA bodies and the new boundary

The retained compiler source is
`tests/fixtures/hia_selfhost_afe63724.hepta`, Git blob
`87bcf08aeec70fb62379ad18ec1e7d7169167685`, 466227 bytes, SHA256
`afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76`.

This immutable fixture is the exact `examples/hia_bootstrap/selfhost.hepta`
from Git commit `1f42d962952a9ab76ac9d09be453d074e587b7fb`.
The current compiler remains at `examples/hia_bootstrap/selfhost.hepta` and
has its own generation and qualification. Results for these retained function
bodies establish only this finite historical witness.

Its `f36` and `f37` bodies already exist in HIA. The fixture reads that exact
source, admits the complete original Core and retains the function spans.
It does not rewrite the original compiler.

- `f36(mutbuf, u64 offset, u64 value) -> u64` performs eight independent stores,
  in low-byte-to-high-byte order, and returns zero on success.
- `f37(mutbuf, u64 offset) -> u64` reads the original eight little-endian bytes.
- The new fixture `roundtrip` is explicitly a new two-call body: it calls the
  actual `f36` and then the actual `f37` in separate modules.
- Both original functions retain the full declared `read, write, trap` set.
  An effect mask is compared as a unique set, not a required list order.

This work connects those bodies to a new multi-module resource ABI. It does not
close `f121`, arbitrary control flow, all resource callers or the complete
self-hosted compiler. The whole compiler's existing features and limits are a
different scope.

## Instruction and memory semantics

Every store checks the unsigned index against the original descriptor length
before pointer addition or memory access. A failed later store traps after any
earlier stores have taken effect. There is no whole-word length precheck,
rollback or atomic publication of the eight-byte value.

The byte at offset `k` is
`(value >> (8*k)) & 255` for `k=0..7`. Each offset addition has the original
u64 wrapping semantics; the u64-to-usize cast preserves the Linux LP64 value.
The u64-to-u8 cast keeps its low eight bits. Checked right shift is unsigned:
counts below 64 are accepted and counts of 64 or greater trap. The existing
checked left shift traps only on an excessive count and truncates shifted-out
bits according to the original u64 behavior.

Concrete observations must distinguish these cases:

| Input | Expected effect |
|---|---|
| Length 8, offset 0, value `0xfedcba9876543210` | Bytes `10 32 54 76 98 ba dc fe`; f36 returns 0; f37 reads the full original u64. |
| Length 8, offset 7, same value | Byte 7 becomes `10`; the second store traps. |
| Length 8, offset 1, same value | Bytes 1 through 7 become the seven-byte prefix; the final store traps. |
| Empty region, or offset `2**64-1` in a bounded region | First bounds check traps; payload is unchanged. |
| Checked right shift by 63 / 64 | 63 is valid; 64 traps. |

The finite owned fixture cannot demonstrate a successful access after wrapping
a near-maximum pointer-sized index: its at-most-1-MiB region makes that first
access invalid. The offset arithmetic is nevertheless retained exactly; no
larger memory-validity claim follows from it.

## Closed profile and actual ownership

All functions have one block. Their first parameter is the original `mutbuf`
descriptor; any remaining parameters are u64, with at most 16 total logical
parameters. Every function returns one u64 and declares mask 14. Loads, stores
and cross-module calls use that same first descriptor. Resource results, extra
resource parameters, new aliases, allocation, capabilities, general CFG,
unsupported casts and non-closed signatures are rejected.

The build entry requires the explicit value
`memory_authority="owned-exclusive-mutbuf.v1"`. A readonly or unknown value is
rejected before selecting or entering an image. This argument declares the
requested profile. It does **not** prove ownership of a pointer or authorize
arbitrary process memory. The build records that pointer ownership has not been
established and that its target remains unexecuted.

The test adapter establishes its narrower premise itself:

1. It validates the retained workspace, complete private Core, selected module
   objects, linked image, native descriptor and source pins.
2. It accepts bounded immutable bytes and u64 values, never a pointer, inherited
   fd, caller-provided slot vector or second resource alias.
3. Inside the existing private 0700 build directory, the child creates one new
   0600, single-link file with `O_EXCL | O_NOFOLLOW`. It initializes the complete
   bytes and both 16-byte canaries and creates the only executing process's
   shared writable mapping.
4. It constructs the actual pointer/length slot and scalar slots itself and
   keeps the region, slots, result and RX image alive for the synchronous call.
   It records the actual new file's identity before entry.
5. The parent neither maps nor inspects the region while the child runs. After
   the unchanged two-second owner has reported terminal exit and complete
   ECHILD cleanup, the parent reads the complete file and compares its canaries
   and payload against an independent Core/VM expectation. This same read is
   required after SIGILL, when no final child report can exist.

This is a trusted fixture ownership protocol. It assumes no hostile process
with the same UID or greater privileges races the private directory. Native
execution is not a sandbox, and an ELF marker or descriptor cannot establish
pointer validity or exclusivity. Successful child observations also retain
complete input, source, object and image custody checks. A SIGILL case retains
the original owner status `QUALIFICATION_FAILED`, the actual `-SIGILL`
return code and supervisor exit 1; an expected trap is not rewritten as a
successful child exit.

## Distinct packet, object and entry identities

| Layer | Writable v2 identity |
|---|---|
| JSON representation | `hepta.hia.borrow-json.v2` |
| Module packet | `HIABORW2`, version 2, unchanged 22-word import records |
| Object profile | `hia.borrowed-write-u64-slots.v2-linux-x86_64` |
| Internal ELF e_flags | `HBW2` |
| Internal symbols | `.hia_borrowed_slots_v2.` |
| Public typed symbols | `.hia_borrowed_v2_m7_r1_e0e_p<argc-hex>.<name>` |
| Link packet | `HIABRL02` |
| Appended entry descriptor | `HIABABI2`, version 2, 256 bytes |
| Build record | `hepta.hia.borrowed-write-module-build.v2` |

The ELF flag is an internal profile marker, not a claim of general SysV ET_REL
interoperability. The new linker retains the original section, symbol,
relocation, duplicate and bounds checks. It publishes an explicit object index,
symbol index, wrapper extent, RX interval and logical signature. The bridge
checks those fields against the actual retained object and linked image.

The external test entry is
`u32 status(void *logical_slots, void *u64_result)`, with 16-byte logical
slots. The first slot contains a live pointer and its length; scalar slots keep
the upper word zero. The u64 result is read in full, not through a process exit
code. The descriptor locates the validated 13-byte wrapper. No entry is inferred
from `guard + 2`. The separate OS ELF entry is an unconditional trap and is
never a borrowed-buffer invocation.

## Admission and execution ownership

The native HIA graph resolves actual modules and call targets. The host builds
one complete internal resource Core without Core scalar exports from the
outset and applies the unchanged whole-Core verifier. Logical module visibility,
the admitted Core and the external ABI have separate retained identities.
The old Core prohibition on resource-bearing public scalar exports remains.

The native HIA JSON decoder and renderer produce the actual per-module packet.
The native HIA object producer reparses it and emits the stores, checked shifts,
instructions and typed symbols. The native HIA linker resolves the actual
objects. Python retains whole-Core admission, module selection, filesystem
custody and the trusted test pointer adapter. There is no hosted packet,
instruction or relocation fallback.

## Build and official generation

The three new official generators are:

```sh
python -B -m tools.generate_hia_borrowed_write_module_object
python -B -m tools.generate_hia_borrowed_write_module_frontend
python -B -m tools.generate_hia_borrowed_write_module_linker
```

Their outputs are the corresponding
`examples/hia_bootstrap/borrowed_write_module_*.hepta` files. Their `--check`
forms compare complete generated bytes. All use the original compiler limits;
none introduces a Python-generated target instruction fallback. The source
workflow runs them alongside the retained generators, then checks the committed
source. Coverage and the selfhost source contract must be regenerated after all
new source files exist; an old cold report no longer matches that new source
closure.

Each image builder consumes an actual complete-source cold compiler through
the original `tools.build_hia_json_preflight.build` gate. Fixed candidates are
`borrowed-write-module-object`, `borrowed-write-module-frontend` and
`borrowed-write-module-linker`; manifests use their separate v2 schemas. The
matching graph image uses the existing graph candidate. All four images must
bind the same compiler.

`python -B -m tools.compile_hia_borrowed_write_modules` requires source, output,
entry, explicit write authority and all four manifest paths plus SHA256 values.
It builds retained ELF and ABI files without executing them. No new default,
service deployment or MCP execution permission is implied.

## Bounds and validation

The existing limits remain: 128 function records, 1536 total blocks, 256 blocks
per function, 16 parameters, 2048 SSA values per function, 8192 instructions and
12000 relocations. Object input/output/workspace and frontend packet output are
each 1 MiB. The JSON bridge retains its 8 MiB / 1048576-node / depth-128 limits;
the compiler's Core node bound is independently 262144. Link input/output
remain 8 MiB with 16 MiB workspace. The owned image loader retains its narrower
1 MiB image limit; a larger link result is not thereby executable by this
adapter.

The existing 20-second compiler child and two-second owned observation remain.
The new Source and Native classes are
`tests.test_hia_mutable_borrowed_semantics.MutableBorrowedSourceTests` and
`MutableBorrowedNativeTests`. They have separate selection in the existing
workflow, fresh evidence storage and the same-source cold requirement. All
prior read-only, scalar and helper gates remain selected. Test definitions and
a support declaration are not execution evidence; only actual matching results
can qualify this new profile.
