# Native complete ELF arena, version 1

This is an explicit candidate for the complete `write_elf_object` operation.
It keeps the public Python arguments and the existing ELF64 profile. Python
snapshots built-in objects, interns byte names, constructs an input frame and
allocates private buffers. A matching-source HIA image validates the frame and
records, sorts private index arrays, assigns symbol and string offsets, derives
the layout and writes the complete ELF object.

The generic eighteen object operations remain hosted for the other object
family entry points. Python object transport, name interning, native-image
admission and result conversion remain part of this path. This candidate does
not establish a wholly native compiler, Worker integration or a default change.
No generation, VM test, native compilation or installed execution has been run
for the initial authoring draft. Qualification requires the actual observations
listed below, using the final source identity.

## Entry and retained object semantics

The explicit API is `native_object_arena_scope(object_manifest, arena_manifest,
arena_manifest_sha256, namespace)`. It admits the original object family and an
independent arena image. The context uses the existing object-owner context
variable. Its owner intercepts only `write_elf_object` with the original
four-argument tuple; other operations delegate to the original admitted owner.
There is no environment selector or Worker registration for the arena family.

The original `MachineObjectError` object and the original 64 MiB / 65,536-symbol
limits must be present in the selected namespace. The selection identity adds
the admitted arena manifest, HIA source, mapped image and adapter hashes. The
same admitted image remains attached to the owner after loader-cache eviction.
Manifest, source and adapter bytes are checked before and after the writer call.

Valid inputs preserve the original output byte for byte: Linux x86-64 ELF64
ET_REL, one executable read-only text section, declared local/public functions,
explicit PLT32 E8 relocations, bounded undefined symbols, deterministic tables
and an empty nonexecuting stack note. Symbol ranges must not overlap. Relocations
must name a zero E8 rel32 placeholder; the only admitted type/addend is 4/-4.
The writer does not claim to disassemble or validate every instruction in text.

Containers, numeric values and symbol-name values retain their original exact
built-in type checks. Each exact dictionary is copied before comparing its key
set and looking up the original field names. Ordinary `str` subclasses used as
dictionary keys therefore retain the original accepted semantics; the adapter
does not impose a new exact-key-type restriction. It never calls foreign integer
or indexing protocols. Invalid record shapes and scalar values
are encoded as refusal tags for the native validator. Bounded allocation and
excess-name refusals can precede a different error in multiply-invalid input;
they do not accept a previously refused description or reduce the valid profile.

## Closed packet

All integer words are unsigned little-endian 64-bit quantities. Signed addends
use their two's-complement representation. The native entry is
`emit_elf(readbuf packet, mutbuf output, mutbuf workspace) -> u32`; the existing
native buffer ABI supplies each address and length separately. The adapter
allocates three distinct buffers. Raw callers must satisfy the same disjoint
borrowed-buffer ABI, rather than aliasing mutable output with an input.

| Header byte offset | Value |
| --- | --- |
| 0 | Eight bytes `HIAELF01` |
| 8 | Exact complete packet byte count |
| 16 | Machine-text byte count |
| 24 | Number of interned names, N |
| 32 | Number of function definitions, D |
| 40 | Number of relocations, R |
| 48 | Name-pool byte count |
| 56 | Text alignment: 16, 32 or 64 |
| 64, 72 | Zero reserved words |

After the 80-byte header come N 16-byte name entries, D 40-byte definition
records and R 40-byte relocation records, followed by the name pool and text.
Name entries contain `(pool_offset, byte_count)` and describe a contiguous pool
without gaps, overlaps or unreferenced trailing bytes. Names are interned in
encounter order, so this transport performs no sorting or ELF layout work.

A definition record contains `(name_id, offset, size, global, shape_invalid)`.
A relocation record contains `(offset, name_id, type, addend, shape_invalid)`.
Every valid name is referenced by a definition or relocation. Native validation
also rejects duplicate names under distinct IDs, preventing raw frames from
creating a second representation of the same symbol.

The native reader checks all count and extent bounds before dereferencing record
arrays. Counts are bounded by the original profile, individual names by 192
bytes, machine text by 64 MiB and the complete packet by 192 MiB. Function D is
at least one and below 65,536; R cannot exceed text-size divided by five. N plus
the null and section symbols cannot exceed 65,536. ASCII identifier grammar is
checked in the native image, independently of Python's byte-name interning.

The transport bound does not shrink accepted objects. For valid inputs D <= N;
the packet is `80 + code + pool + 16*N + 40*D + 40*R`, while the ELF contains at
least `code + pool + N + 24*(N+R)`, besides headers. An accepted ELF at most
64 MiB therefore has a packet below 192 MiB. The adapter's output capacity is a
conservative allocation bound; the native image independently derives all
actual offsets and rejects complete output beyond the original 64 MiB limit.

## Native arena and output transaction

Workspace capacity is `256 + 32*N + 8*D + 8*R`. The first 256 bytes contain
temporary layout scalars. Four N-word arrays hold name order, definition
mapping, symbol mapping and string offsets. Two additional arrays sort
definition and relocation indices. Allocation belongs to the adapter; all
sorting, mapping, range checks and ELF layout belong to the native image.

Heapsort orders names lexicographically, function spans by offset and relocations
by offset. It does not recurse or use a Python comparator. The native image
checks span and relocation overlap, then emits local functions, public functions
and undefined names in their original canonical groups. Name comparisons are
bounded by the 192-byte identifier limit.

No output byte is written until frame validation, record validation, sorting,
symbol limits, complete layout and output capacity have all passed. A semantic
refusal may change the private workspace. Input bytes, output bytes and the
sixteen-byte outer canaries remain unchanged. Accepted output leaves its unused
tail unchanged. The Python adapter checks these properties after the actual
native call and converts semantic refusal codes back to `MachineObjectError`.

The ELF contains the null, `.text`, `.rela.text`, `.symtab`, `.strtab`,
`.shstrtab` and `.note.GNU-stack` section headers. Text begins at byte 64, which
meets all three admitted alignments. Relocations, symbols and section headers
have their original 8-byte alignment. Private functions have STV_HIDDEN; public
functions and undefined symbols retain their original bindings. The native
writer emits all headers and records directly with byte/word stores.

## Source closure and qualification

`tools/generate_hia_object_arena.py` uses the existing source builder and CFG
compactor. It declares the existing Core v9 schema because its checked 64-bit
little-endian buffer loads/stores are existing v9 operations. The independent
VM and matching cold compiler must accept that exact schema; the draft does not
substitute a different parser or weaken version checks. Its generated assembly
must pass the existing size, function,
parameter, block and operation caps. `tools/build_hia_object_arena.py` uses the
original matching-source cold admission and compile-stage API. It retains the
original 180-second cold / 3-second cleanup checks and the original per-stage
compile deadline. A build receipt is explicitly not a qualification receipt.

The isolated integration successor preserves the source12 caller changes and
the original arena draft. Its selfhost registry includes the HIA source,
adapter, generator, builder, test and this document. The HIA source is added to
the existing object build resources; this standalone guide stays in the source
distribution support list. Both have explicit MANIFEST entries. Existing CI
source/VM and native object gates include the new classes and retain the arena
fixture directory in the always-uploaded evidence. All prior entries and gates
remain present. The original generators and their checks must still produce
and verify the HIA source and support document. Neither generated output is
supplied or claimed by this static integration.

The complete-caller successor is based on the actual source12 authoring
inventory. Its generated support and all 4,536 source files are retained as
baseline inputs; their earlier results do not qualify the arena successor.
The arena caller control module is explicitly included in the new source
closure. The original resource tests and both earlier native caller selections
remain present.

The proposed test module contains four source tests, two independent VM tests
and twelve native tests. Its original fifteen methods remain unchanged. It
checks original generation bounds, exact built-in
boxing, cold refusal, full independent VM bytes, malformed frame/capacity
refusal, canonical sorting and alignment, original profile errors, canaries,
actual selected-entry execution, retained identity under cache eviction,
changed/missing source refusal, the maximum symbol inventory, concurrent calls,
real GNU readelf/ld consumers and internal/external calls returning 37.

The new key-compatibility controls compare both canonical packets and complete
native ELF bytes for ordinary string-subclass keys. The original sixteen simple
concurrent calls remain. A separate sixteen-case control uses six definitions,
three relocations and varied input ordering. A four-party barrier in the actual
entry observer holds four calls' input, output and workspace allocations live
at once. It checks every active address extent, including mutable-buffer
canaries, for overlap before invoking the admitted entry, waits again before
releasing the recorded extents, and retains each packet/image digest, extent
and native return. Every complete result must equal the independent original
writer. This observes simultaneous live buffer ownership; it does not claim
that four processors execute native instructions at the same instant.

The installed test performs actual sdist -> wheel -> target installation. Its
child uses `-I -S -B`, an empty PATH, complete installed Python hashes and the
installed HIA resource. It forbids authoring imports, subprocess creation,
retained ELF helpers, host `struct.pack` and all generic object primitives
during the writer call. It observes the admitted owner's actual native entry,
compares the complete output, and tests bad manifest, changed installed source
and missing installed source refusals. Every packaging/consumer command keeps
the existing 60-second limit; independent linker commands use 20 seconds.

## Complete original caller selection

`tools/qualify_hia_machine_object_callers.py --with-object-arena` requires the
successor's matching cold report and all three original groups: 11 component,
56 machine and 55 Core methods. It rejects development-only or partial groups
before creating evidence and is mutually exclusive with `--with-object-fields`.
The component group retains the original object owner. The machine and Core
groups select the complete arena writer in the parent process. Child processes
are explicitly outside this arena selection claim.

An observation around each selected writer call retains the admitted native
image identity, packet digest, capacities, actual return status, and complete
output digest. A successful writer must return exactly the bytes from one
actual native entry. Entry observations followed by a bridge refusal remain
distinct from successful writer returns. Each original caller group must
produce successful arena output; the original generic object step ledger is
kept separate. Core Function, Emitter and byte-wrapper selections retain their
original per-group native-return requirements.

Every native entry and successful writer return is linked to a balanced
`object_arena_caller_attribution` event ledger. Test events use the current
group's full executed test ID. Module/class setup, teardown and cleanup calls
have their actual declared owner, phase and begin/end boundaries; their native
rows use `test: null`. Explicit cleanup calls can nest within another event.
Original fixture callables are delegated once and their descriptors restored;
None class fixtures remain skipped by unittest. A group transition cannot
inherit the preceding group's last test ID. Calls outside an active actual
test or fixture are retained as violations and refused.

The producer and report consumer validate the same event schema, closed stack,
exact test roster and row links. Both complete entry and writer-return lists
must be consumed. Duplicate group labels, unknown groups and unlogged rows
refuse qualification. Existing native status, image, byte-digest and return
multiplicity requirements continue to apply.

During the captured writer call, guards record and reject retained ELF writer,
name/integer helpers, host `struct.pack`, and generic object primitive attempts.
Catching such a rejection does not erase its record: final acceptance rejects
any recorded attempt. Outside that captured context the original oracle
functions delegate normally. These guards cover the explicit patched entries;
they do not establish enforcement over arbitrary aliases, unrelated contexts
or child processes. Manifest, image and build-receipt bytes are retained and
compared after all groups.

Nineteen source and inert controls cover the five retained admission and writer
controls plus actual test/fixture scheduling and malformed attribution records.
They retain the original admission, mutually exclusive selection, oracle
delegation, caught forbidden attempt, native-entry multiplicity, substituted
output, and context-restoration checks. The additional controls exercise
inherited and None fixtures, exception/SkipTest delegation, nested cleanup,
concurrent entry indexes, stale/unknown test IDs, invalid fixture owners,
incomplete/duplicate events, and extra or unknown-group rows. Their Python
buffer fixtures do not establish native qualification. CI retains the
two original 122-method lanes and the field-composed lane, and adds a separate
full arena-composed lane. The fixture and both field/arena caller evidence
directories are included in the existing always-uploaded artifacts. Native
qualification requires the complete matching-source gates for this successor.

Passing these tests would qualify the explicit complete-writer slice against
the final source and original native image identity. Existing object/caller and
composed family gates must also run on the successor. It would not retire all
eighteen general object primitives, qualify default Worker execution, or grant
production admission.
