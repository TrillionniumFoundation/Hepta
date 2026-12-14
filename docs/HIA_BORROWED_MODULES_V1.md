# Borrowed resource modules v1

The original compiler witnesses in this guide bind commit
`33bc191ca295e12ed76ba5a9aa47ca5d87f0d752`. Their complete original source is
retained in `tests/fixtures/hia_borrowed_draft_history_v1.json`, including offline
Git commit, tree and blob proofs. Current fixture construction reads those
exact bytes and keeps every original body/span hash and refusal control.
The current v9 compiler is a separate subject; these historical witnesses do
not qualify the current native compiler or whole product.

This is an explicit Linux x86-64 module-object profile for the existing HIA
compiler functions f15 and f37. Their bodies were already HIA. The new work
connects those bodies to a separate native object, linker and borrowed-entry
ABI. It does not add general HIA language support or qualify the seven remaining
resource/CFG callers.

The source definitions and tests are not execution evidence. New official HIA
sources, a matching cold compiler, all four native owners and the owned-entry
controls must be generated and qualified together. Earlier scalar, helper,
packet, compiler or device results do not qualify this profile. The ordinary
MCP defaults and all existing profiles remain unchanged.

## Exact finite slice

The actual original compiler source is
examples/hia_bootstrap/selfhost.hepta, 466227 bytes, SHA256
afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76.
The fixture retains the complete original spans and declarations of f15 and
f37. Together they have two functions, two blocks and one f15-to-f37 call.
Both still declare read, write and trap. There is no store in their bodies;
that fact does not authorize erasing the write declaration.

The profile requires each function's first parameter to be mutbuf, followed by
zero through fifteen u64 parameters, and exactly one u64 result. The effect
declaration must be unique with mask 14; list order has no semantic role.
Every buffer load and cross-function call uses the original first parameter.
New aliases, extra resource parameters, resource results, buffer stores,
allocation, capabilities and general CFG are outside this profile.

The supported body operations are const, call, wrapping add/subtract/multiply,
bitwise and/or/xor, buffer.load, int.shl.checked and the two specific casts
u64-to-usize with wrap and u8-to-u64 with zero extension. Every load compares its
unsigned index with the actual descriptor length before calculating the accessed
address. A checked shift rejects a count of 64 or more; shifting bits out of a
u64 result wraps. It is not an overflow check on the shifted value.

The original compiler bounds stay in force: 128 function records including
imports per object, 1536 blocks, 256 blocks per function, 2048 SSA values,
16 parameters, 8192 operations and 12000 relocations. The object producer has
one MiB each for source, output and workspace. The module linker retains
64 objects, eight MiB input/output and sixteen MiB workspace. Its 256-byte
descriptor fits inside that existing output bound. The new frontend retains
the existing byte-owner JSON limits: eight MiB, 1048576 nodes and depth 128,
with one MiB packet output. These are separate from the whole-Core admission
limits; no whole-Core bound is raised.

## Three distinct identities

Logical module exports describe visibility and entry names selected by the
existing native Core module graph. They do not make a borrowed resource argument
an ordinary public scalar export.

The new private-Core path retains the original fact encoding, actual native
graph result checks, name materialization and call substitution. From its first
construction it produces a complete internal Core document without an exports
field, then calls the unchanged verify_program. It does not call the old
link_workspace and remove a field after rejection. Every real function body,
type, effect, ownership rule and resolved call still receives whole-Core
admission. The resulting Core hash is a new, explicitly internal identity.

The original link_workspace and Core scalar-export rule are unchanged. Passing
the resource entry through that old path must still fail with
“public exports cannot carry resource descriptors”. Source and Native controls
retain this refusal.

Only after whole-Core admission does the new profile extract the actual module
bodies and declarations. Its per-module borrow-json codegen representation may
contain an export directive for the borrowed object producer. That partial
representation is not a VerifiedProgram: imports are real declarations, no
bodies are invented, and its hash is retained separately from the complete
internal Core hash. The native packet frontend, object producer and linker own
the representation bytes, signature checks, instruction emission and relocation.

The build records the original workspace hash, complete internal Core hash,
native graph logical-name receipt, raw per-module JSON/packet/assembly/object
bytes and the new linked image/descriptor. The external ABI binds an actual
logical name, module index and admitted signature to the actual retained object
symbol and linked callable range. These identities are not interchangeable.

## Native packet, object and linker ownership

The object profile is hia.borrowed-u64-slots.v1-linux-x86_64.
HIABORR1 version 1 retains a 22-word import record. Type 7 is the first mutbuf
parameter, subsequent interface parameters and the result use type 1, and
the full effect word is 14. The new HIA frontend consumes original names, type
strings, effect strings and the partial Core representation. Python does not
pack those records or fall back to its assembly renderer.

Internal names begin with .hia_borrowed_slots_v1. and contain the complete
actual signature. Public borrowed wrapper names use
.hia_borrowed_v1_m7_r1_e0e_p followed by the two-hex-digit logical argument
count, a dot and the original entry name. Public wrapper and internal namespaces
are separate.

The nonzero ELF e_flags value HBR1 is an internal resource-profile marker.
It is not an ABI claim about ordinary SysV ET_REL objects. The old HIA linker
continues to reject it; the new linker refuses ordinary zero-flag scalar
objects. Neither a marker nor an ELF header proves a body's correctness.
The source pipeline supplies only the new fixed object producer's own retained
objects from the admitted workspace.

HIABRL01 selects the new linker and carries the entry name and logical argument
count. The linker retains the original bounds, symbol, section, narrowing and
relocation checks; this profile additionally narrows allocated sections to
executable text and refuses absolute/common data symbols. It resolves a real
global function symbol, not an offset inferred by skipping a guard.

## Explicit descriptor and external adapter

The new linker appends a 256-byte HIABABI1 descriptor to the produced ELF.
The returned payload, separate ELF bytes and descriptor bytes each have their
own retained SHA256. The bridge checks the actual retained object and symbol
indexes, the real symbol name/size/type, the 13-byte wrapper and local call,
the linked wrapper bytes, RX interval, ELF layout and complete signature.

| Descriptor words | Meaning |
| --- | --- |
| 0–3 | Magic, version, ELF byte length, OS entry offset |
| 4–7 | Callable offset/size, executable text begin/end |
| 8–11 | Logical argument count, 16-byte slot size, u64 result type, effect mask 14 |
| 12–27 | Sixteen argument type slots, zero padded |
| 28–31 | HBR1 marker, actual object index, descriptor size, actual symbol index |

The OS entry is UD2 at offset 232. It intentionally refuses a normal zero-argument
ELF launch. The borrowed callable is separately identified by its actual symbol
and descriptor. There is no implicit guard-plus-two calling convention.

The callable uses the explicit two-pointer C adapter signature
u32 status(void *slots, void *result). RDI points to 16-byte logical slots;
RSI points to an owned u64 result. Slot zero contains the real buffer pointer
and byte length; subsequent slots contain a u64 and a zero high word. The wrapper
calls the internal HIA body and returns status zero only after normal return.
The borrowed function's full u64 result is written through the result pointer.

A pointer and length are not memory ownership. The descriptor establishes no
storage lifetime, pointer provenance, bounds of an allocation or right to call
arbitrary executable code. The low-level native images are trusted components,
not an executable sandbox. The bridge's wrapper comparison does not independently
recompile every body or redo every relocation.

The test-only owned adapter accepts buffer bytes and scalar values, never an
address or supplied slot vector. It allocates and retains the buffer, slots and
result storage, validates actual allocation bounds/alignment, uses canaries,
independently verifies the same complete internal Core, checks the original
logical entry/module/signature and exact object/ELF/descriptor binding, and
rechecks source/files/RX/slots/buffer after return. It uses the existing loader,
whose one-MiB mapped-image bound remains unchanged even though the linker can
publish larger unexecuted images. Only this fixture's trusted produced bytes
are called. The original scalar zero-argument observer is not reused.

The parent keeps each owned observer or separate OS-entry refusal in the
existing two-second process owner and retains original stdout/stderr/receipt.
OS trap and borrowed-slot success are separate observations.

## Official sources and build entry

The new official generation modules are:

- tools.generate_hia_borrowed_module_object
- tools.generate_hia_borrowed_module_frontend
- tools.generate_hia_borrowed_module_linker

They author the three corresponding examples/hia_bootstrap/borrowed_module_*.hepta
files. All use the existing source Builder and explicit unchanged capacity
guards. Object generation depends on the original scalar/helper authoring
modules; frontend generation depends on the existing packet authoring module,
JSON decoder and Core renderer; linker generation reuses the old linker
authoring source with closed profile changes. No old generator or old generated
component is overwritten.

The original source workflow runs the new generation modules after the existing
helper module frontend, then checks for a clean generated tree. The selfhost
support contract and language-coverage files must also be regenerated by their
official tools. Catalog/schema/journal generation and checks remain official;
this draft never edits their result bytes or fills in future identities.

The build command is tools.compile_hia_borrowed_modules. It requires a new
absolute output path, original workspace input, explicit entry name, and the
four exact graph/object/linker/frontend manifest paths and SHA256 values.
Each new builder tools.build_hia_borrowed_module_* delegates to the unchanged
matching-complete-source cold check and original 20-second compiler child.
The manifest boundary still requires explicit text; the CLIs convert only their
known Path arguments to text. They do not relax the shared path validator.

The package registers the three HIA resources and this guide. The existing
multi-role installed-resource test map associates all three resources with
hepta.hia_borrowed_module_native.SOURCES and their exact role keys. It preserves
all earlier source-resolution checks, sdist/wheel verification and negative
controls. No same-name adapter shim hides a resource mapping failure.

## Required controls and limits

The new test module defines five Source and four Native methods. These are
definitions, not an observed loader result. One workflow test checks the new
selector, three generators, same cold path and original evidence upload while
retaining prior scalar/helper/packet steps.

Source controls cover official generated bytes and original capacities, exact
compiler bodies/declarations and Core field shape, the unchanged scalar-resource
export refusal, old-profile and actual f47 rejection, ambient selector/scoped
refusal before loading, exact text manifest paths, fixed packet extents and
the installed resource map.

Native controls require the same newly qualified compiler and complete current
source. They observe the actual C entries behind the selected native images and
retain workspace, internal Core, raw packets, assembly, objects, ELF, descriptor,
original streams, owner receipts and independent Core results. They include:

- Actual f15-to-f37 undefined typed symbol, PLT32/E8 relocation and complete packet
  equality against an independent original formatter/reference frame.
- Full u64 results using a real owned buffer. f37 directly checks values with high
  32 bits and all bits set. f15 checks its original buffer[72]-dependent offset
  and wrapping arithmetic rather than pretending its output is the raw read.
- Length and unsigned-index refusals as SIGILL rather than accidental SIGSEGV.
  Checked shifts exercise 0, 63 and refusal at 64. A real cross-module call uses
  sixteen logical slots: one mutbuf descriptor and fifteen distinct u64 values
  in an order-sensitive weighted sum.
- Original Core scalar exports still refusing the borrowed entry; native type,
  effect, alias, store, CFG and old/new profile refusals; actual descriptor
  object/symbol/range/wrapper mismatches rejected before mapping.
- Exact selection/pairing before producer entry, retained warm-file drift
  refusal, separate OS-entry trap, and explicit-slot success on the same image.

The original compiler child cap is 20 seconds. The owned adapter and OS-entry
child each keep two seconds. The established Source 120+3 and Native command
150/formal owner 180+3 obligations are not enlarged by this source draft.
Ordinary product CI is not by itself a replacement for a separately required
formal owner lifecycle. There is no new activation, runner, qualification or
machine-code result in this document.

## Remaining boundary

Python still owns bounded workspace JSON/Core admission, native graph-result
materialization, module selection, the original import/export string transport
and filesystem custody. The test adapter also owns buffer allocation and the
two-pointer call boundary. HIA owns module representation, actual object type
and resource-origin checks, instructions, typed symbols, relocation and the
explicit linked entry descriptor.

The seven larger resource/CFG compiler callers remain outside this finite module
profile. f47's complete original closure and its unchanged rejection are retained.
Whole-compiler self-hosting, a component's own generation capacity, this new
module ABI and general all-input refinement are distinct claims. This slice
does not transfer any qualification among them.
