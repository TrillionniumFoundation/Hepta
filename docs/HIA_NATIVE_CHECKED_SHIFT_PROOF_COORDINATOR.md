# Native unsigned checked-shift proof coordinator

## Scope and status

This document specifies the separate HIAPRF04 coordinator. Its author is
tools/generate_hia_checked_shift_proof.py; its generated primary is
examples/hia_bootstrap/supplied_checked_shift_proof.hepta.

The profile number is exactly 7. The request, subject, completed receipt and
typed refusal have distinct identifiers: HIAPRF04, HIAPSU04, HIAPRR04 and
HIAPRX04. A legacy request or a legacy profile number is refused by this entry.
The existing supplied_safe_core_proof primary is not changed.

This candidate does not itself register an installed Worker profile, issue an
Agent verification document, change a Runtime catalog, or permit adoption by an
existing proof consumer. Its source and VM controls are component evidence.
Native execution, complete obligation replay, receipt consumption and installed
routing must be recorded independently. A synthetic response in a VM sequencing
control is not a proof of that response's formula.

The underlying subject is the separately bounded v8/v9 unsigned scalar
checked-shift subject. It has one function, no calls or loops, no resources or
borrowed memory, at most 16 blocks, 64 operations, 6 ABI argument words and 1024
Core paths. It requires at least one checked shift. Its accepted widths and
operations come from that subject's exact current contract. Core checks the
complete shift count against the operand width before producing a value. A left
shift truncates to the operand width; this profile does not invent an additional
left-value overflow trap.

The machine observer is explicitly invoked with flags=1: the independently
defined unsigned variable-shift extension. This is not the old numeric profile
formula, which would map profile 7 to flags=31 and admit unrelated extensions.
On the retained machine path, CL is masked to six bits for 64-bit D3 shifts.
The original RCX value is used when RCX also names the destination. A subsequent
consumer of flags not established by the admitted instruction graph is refused;
this coordinator does not add a flag-refinement claim or infer an emitter's
provenance. Source count checks and x86 count masking remain separate semantic
facts to be related by the obligations.

## Immutable shared implementation

The author takes the entire current 411032-byte supplied_safe_core_proof.hepta
with SHA-256
63b34549ea1c5a1125bc596fd5970c72c7391fb85c981f512c317f7d7c1e1d3b.
It checks the complete 97-function domain, the schema and module, the exact
typed signatures of its explicit bindings, and the complete reachable closure.

Exactly 35 retained functions provide raw-input hashing, export binding,
observation joining, obligation dispatch, the existing Core canonicalizer and
ordered byte I/O. Each retained function and every call in its body remains
byte-equivalent as a parsed full function. The old verifier entry and its profile
selector are outside the new graph. The new functions form an acyclic extension
with distinct names. The current compiler's function, block and instruction
limits are unchanged and are checked before rendering.

The retained functions come from the complete current primary, rather than from
an unadmitted historical author. The old primary is required even where some
of its functions are not reachable from this new program. This prevents silently
using a partially reconstructed or different legacy implementation.

## Input frame

All integers below are unsigned 64-bit little-endian words. The exact request
size is 48 + Core bytes + object bytes + final ELF bytes.

| Offset | Field | Accepted value |
| --- | --- | --- |
| 0 | Magic | HIAPRF04 |
| 8 | Profile | 7 exactly |
| 16 | Budget in milliseconds | 100 through 60000 inclusive |
| 24 | Core byte count | 1 through 8 MiB |
| 32 | Object byte count | 64 through 8 MiB |
| 40 | Final ELF byte count | 64 through 8 MiB |
| 48 | Payload | Complete Core, then object, then final ELF |

The ordinary output capacity is exactly 2 MiB and work capacity is exactly 1 MiB.
The physical input transport retains its exact 25165872-byte input maximum,
25169920-byte rounded input region and 27267072-byte workspace offset.

The existing transport uses a distinct canonicalization invocation with a
16 MiB output and 32 MiB workspace. In that invocation the new entry delegates
only to the exact retained current Core canonicalizer. The invocation is not a
proof request and cannot return a completed proof receipt.

## State and deadline

The mechanical adapter supplies CLOCK_MONOTONIC seconds and nanoseconds at work
offsets 112 and 120. The coordinator rejects invalid nanoseconds, multiplication
overflow, deadline-addition overflow and a backward observed clock.

There is one absolute deadline: admitted start time plus the requested budget.
Each later policy entry checks that same deadline before consuming a child
response. Remaining solver milliseconds are derived from the same deadline and
are never reset. A solver request with fewer than 100 whole milliseconds left is
incomplete. This describes the coordinator's sampled-clock contract; the
independent process owner and its timeout remain mandatory.

The private mode marker at work offset 1040 and last observed clock at 1048 are
separate from the adapter's original fields and canonicalization pointer. Every
ordinary continuation requires profile 7, typed mode, canonical-identity mode,
and disabled SIMD mode. A changed marker or profile is rejected.

## Dispatch and identity sequence

The mechanical adapter remains restricted to its five sealed child images, the
HIA SHA function and the canonical-Core hashing action. It preserves its original
48-dispatch cap, sealed memfd input, parent-death/parent-identity checks, child
exit status, descriptor isolation, complete output bounds and exact input bytes.

| Phase | Work selected by the coordinator |
| --- | --- |
| Admission / 1 | Hash the complete original Core |
| 2 | Hash the complete object |
| 3 | Hash the complete final ELF |
| 4 | Obtain the new bounded HIAPSU04 subject from the exact original Core |
| 5 | Bind the named export to the object and final ELF using the existing diagnostic binder |
| 6 | Hash the exact linked text selected by that binding |
| 7 | Decode and observe the actual supplied machine text with flags=1 |
| 8 | Join the complete Core and machine observation graphs |
| 9 | Execute all five ordered obligation roles |
| 10 | Hash the exact canonical Core through the retained canonicalizer |
| 11 | Hash the complete bound object text and finish the identity trailer |

The subject must have HIAPSU04 and minimum profile 7 exactly. It retains the
320-byte subject header, exact graph partition, maximum name length 256,
six-argument bound, 1..1024 paths and both required zero words.

The binder retains its HIAEBND2 request and complete object/ELF/symbol binding.
Only its existing loader_section_unreviewed diagnostic becomes an explicit
outside-profile result. All other malformed diagnostics or output extents are
incomplete. The final-text offset and span must be nonempty and inside the
complete final ELF.

The machine response must have the existing HIAMOPR1 frame and exact bounded
extent. The complete subject and machine graphs are passed to the existing
HIAOBV01 joiner. The projection must have HIABVC01 and its complete admitted
extent. No graph or profile is relabeled to fit a different consumer.

## Five obligations

Roles are exactly 0, 1, 2, 3 and 4, in that order. Each request carries the current
remaining budget. Roles 0..2 retain the original caller/control obligations;
roles 3 and 4 additionally carry the complete joined projection.

Role 0 requires SAT. Roles 1..4 require UNSAT. A SAT result in role 3 or 4 is an
explicit counterexample result. UNKNOWN, timeout, malformed status, a wrong role,
or an unexpected early result cannot become success.

Each complete HIAPROR1 child response is stored with its exact byte length.
Its formula, witness and mapping/table regions must partition the response
exactly; the coordinator does not omit any region or replace a witness.
The original obligation child performs its native formula/result replay.
Independent receipt consumption must preserve that same relation.

The total receipt output is bounded before every append. A cursor before the
464-byte receipt header, an overflowed/too-large extent, a role outside 0..4, or
an incomplete response is refused.

## Completed receipt

The HIAPRR04 header is 464 bytes and retains the raw input and linked-text
identity locations used by the current transport.

| Offset | Field |
| --- | --- |
| 0 | HIAPRR04 |
| 8 | 1: all five conclusive roles; 2: counterexample in role 3 or 4 |
| 16 | Profile 7 |
| 24 | ABI argument words |
| 32 | Core path count |
| 40 | Number of included obligation responses |
| 48 | Bound final-text file offset |
| 56 | Bound final-text byte count |
| 64 | Export name byte count |
| 72 | Machine observation depth from the admitted machine response |
| 80 | Complete original Core SHA-256, 32 bytes |
| 112 | Complete object SHA-256, 32 bytes |
| 144 | Complete final ELF SHA-256, 32 bytes |
| 176 | Exact linked-text SHA-256, 32 bytes |
| 208 | Export name, at most 256 bytes |
| 464 | Length-prefixed complete obligation responses |

A conclusive five-role result then has a mandatory 72-byte identity trailer:
complete final ELF byte count (8), bound object-text SHA-256 (32), and canonical
Core SHA-256 (32). Success is not returned while either trailer hash is pending.
The object-text digest uses the unique `.text` section's actual file offset,
not an assumed offset of 64. The complete independent binder must first accept
the object, final ELF, export and text relation. The coordinator then extracts
that object's section identity from its original complete bytes: ELF64
little-endian x86-64 ET_REL, the bounded 64-byte section rows (at most 64),
the bounded section-name table and an exact NUL-terminated `.text` name.
Exactly one such section must have PROGBITS type, flags 6, zero virtual address,
and a nonempty size equal to the binder's exact text span. Its start must be
at least 64 and the entire range must remain within the object; following final
ELF bytes cannot complete an object range. The stored offset and full section
identity are rechecked before the final object-text hash is requested.

This extraction adds an explicit identity relation after binding. It does not
replace the independent binder's relocation, symbol, loader or complete ELF
validation. The final-text digest still uses the binder's independent final ELF
offset. The object offset may differ from both 64 and that final offset.

A counterexample result has exactly its completed roles and no success identity
trailer. Neither a counterexample nor a header temporarily prepared in the
workspace authorizes proof adoption. The adapter only emits the completed
returned length; dispatch result 1 continues the state machine.

A deadline or failure at the final canonical/object hash stages replaces the
prepared positive header with a typed refusal. No previously prepared positive
header is emitted as a successful receipt.

## Typed refusal

HIAPRX04 is exactly 464 bytes. It is available only after all three complete raw
inputs have been hashed.

| Offset | Field |
| --- | --- |
| 0 | HIAPRX04 |
| 8 | 3 deadline, 4 outside-profile, 5 incomplete |
| 16 | Profile 7 |
| 24 | Phase that refused |
| 32 | Exact reason, including the retained loader diagnostic when applicable |
| 40..79 | Zero |
| 80..175 | Three complete raw-input hashes |
| 176..463 | Zero |

Earlier failures have no typed receipt. Typed refusal does not carry linked-text,
export, graph, obligation, identity-trailer or success claims. Unknown solver
status and interrupted children remain incomplete. A legacy consumer must reject
the new magic; a new consumer must explicitly bind profile 7 and all source,
object, final-image, formula and identity relations.

## Maintenance and qualification

The author writes one deterministic primary by default. --check compares its
entire current rendering with the tracked primary and raises on any difference.
It does not update the legacy coordinator.

The source test module is tests.test_hia_checked_shift_native_proof. It preserves
all 32 original test methods. Two original methods adjust only their explicit
fixture-size assertions because the 96-byte placeholder object is replaced by
a complete 512-byte ELF section fixture; their binding and input-range
assertions remain. Seven additional methods cover actual relocated section
offsets (including the final in-object byte), exact trailer digests, header and
section/name-table bounds, duplicate `.text`, text geometry and final offset
rechecking. The complete old tests and exact reversible fixture edits remain
with the component evidence.

These finite VM controls also cover complete function preservation, request and
response bounds, clock and deadline boundaries, exact profile/flag selection,
five-role ordering and counterexample/refusal separation. The child replies in
these controls remain synthetic. They do not replace a
real B3 compilation, a native end-to-end proof, a receipt consumer, or a same-head
installed Worker/Runtime gate.

The existing 85, 132 and formal 137+3 evidence remains in its original scope.
prefix_verified is not accepted as ordinary verified by this protocol.
