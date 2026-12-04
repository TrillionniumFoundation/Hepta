# Slot complete-range HIA source, version 1

Profile: `hepta.hia.slot-complete-ranges.v1`.

This is a successor of the complete straight-word HIA controller. The actual
HIA program changes; it is not a cached interpreter result or a substitute for
the original full observer. Every instruction and terminator in the new program
executes with its ordinary VM tick. The independent VM, package prohibition,
step/heap/depth limits, provider boundary, raw observer, World lifetime and
collector remain unchanged.

## Actual HIA operations

The entry keeps its exact 128-byte request, 96-byte output and 192-byte state
checks. Only after those checks, its eight reserved request words and literal
request/state reads use actual little-endian word operations at proven ranges.
Stores and their permission checks are unchanged.

Initialization checks complete 192-byte states with twenty-four actual word
loads. The state validator checks its eleven reserved words and fixed state
fields the same way when the complete state is present. The checksum computes
all twenty-three original rotate/or/xor steps and reads every corresponding
word; word ten remains excluded. It does not reuse a previous checksum.

Short state buffers retain the original byte or word-helper loops. The three
existing word helpers, including their first-byte checks, partial short stores,
wrapped offsets, borrow failures and internal argument-shape behavior, are
unchanged. Only controller functions f0, f1, f22 and f26 differ. All control
functions remain inside the original function/block/instruction/source limits.
As with the previous word profile, equal interruptions under arbitrary smaller
step budgets are not claimed: the new source genuinely executes fewer steps.

## Separate current and retained source domains

The fixed history fixture binds both complete current source files: the
generator and the generated HIA. The reader validates their full byte lengths
and SHA-256 values, restores the exact previous generator/program through fixed
byte splices, and replays every splice forward to the complete current bytes.
Unknown bytes, missing fixtures, aliases and terminal source changes are
refusals. The original three test modules and their two fixed fixtures are
separately pinned and remain unchanged.

The new source runner executes all eleven original fixed-word, straight-word
and word-memory test methods in a private complete predecessor projection.
Those assertions retain their original full domain and expected identities.
The projection is never used as the current program. Current source controls
separately compare 647 checksum inputs and 1,470 range, mutation, packet and
resource-shape inputs against results frozen from the complete prior program
before any current invocation. Each side owns a fresh independent VM and fresh
buffers; complete outcomes, buffers, owner/view state and resources are compared.
The current program also proves that its original three word helpers are
structurally unchanged and that its byte-memory predecessor remains exact.

## Qualification remains the original full gate

Run `tests.test_hia_slot_complete_ranges.SlotCompleteRangeSourceTests` for the
source history and differential controls. Then run the original
`tests.test_hia_slot_operations_native.SlotOperationsSourceTests` without
altering its three methods or its complete 248/7,574 matrix. Both independent
original arms, every candidate case, the supplementary public observations,
180-second original children, 1,800-second candidate/total budget and five-second
cleanup remain required. Native compilation, matching-cold provenance, Native6
and actual owner/resource controls remain separate requirements.

Set `HEPTA_HIA_SLOT_COMPLETE_RANGE_EVIDENCE` to a dedicated evidence directory
to retain each control's complete plans, frozen prior observations, current
observations and actual ticks, differences, historical control log, and source
before/after identities. These reports explicitly remain source controls, with
`qualification: false`; the original full gate owns qualification.

Selected-case timings are only a performance diagnostic. They never qualify
this profile, replace a complete original gate, or authorize cleanup of the
predecessor implementation by themselves.
