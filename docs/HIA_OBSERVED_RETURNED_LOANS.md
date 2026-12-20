# Finite forwarded-return coupling

`HiaObservedReturnedLoans` joins each observed `_View` construction during a
forwarded return to the existing accepted return contract, physical action
and caller/callee result boundary. It uses the original event list, anchor
list, `H.Step` proof and `H.Walk` prefixes. It adds no VM ticks or actions.

The original three source families still use counts `0`, `1`, `3`, `17`.
Together those twelve observations contain 63 forwarded constructions, 126
resource return slots and 297 load/store events. The original byte-event
and call-return proofs remain mandatory. These samples contain one forwarded
construction per call; the other resource return already names a child.
The general `Run` relation composes any finite list of single-slot updates,
but these finite observations do not establish coverage of additional VM
programs or general evaluator behavior.

## Checked correspondence

| Obligation | Existing evidence and new kernel condition |
| --- | --- |
| Return site | The original event lookup must be a return with the same frame, block and result arity. |
| Construction position | The original anchor at the physical effect index must name that event, frame and `returnedLoan` result slot. |
| Accepted contract | The forwarded contract must belong to the existing call's `return_loans` list, including the exact result and origin slot numbers and mutable flag. |
| Actual parent | The existing callee argument at `originSlot` and the current result at `resultSlot` must both be the actual parent resource. |
| Physical action | The action at that original effect index must be the corresponding read or mutable borrow of that parent into the actual new child. |
| Physical execution | The existing `H.Step` must prove that borrow between the original before/after states. The before state must be reached by `actions.take effect` from the existing initial state. |
| Result update | The observed after list must equal `before.set resultSlot child`. The generic theorems derive the selected value, preservation of every other slot, and preservation of length. |
| Sequential return | `Run` composes each observed before/after list, beginning with the accepted return term's values in the original frame snapshot and ending at the existing callee-return list. |
| Caller boundary | The existing callee-return/caller-result equality and `CallReturns` theorem are reused. No independent replacement result table supplies that proof. |
| Coverage | Flattened construction effect indices must equal every `returnedLoan` index in the entire original anchor list, in the same order. |

Aliased read parameters remain legal. The shared-loan samples bind two
different argument slots to the same physical parent. Contract membership
still checks the accepted origin slot number. Changing that number is not
accepted merely because two observed pointers happen to be equal.

`Call.Valid` also requires distinct constructed result slots. `Run` connects
the actual intermediate lists in construction order. Its final list is the
existing `callee_returns` definition, and the existing `caller_results`
equality connects it to the caller. A construction cannot silently alter an
unrelated resource or scalar return slot.

## Physical prefixes and provenance

The prefix dependency is the unchanged `HiaObservedMemoryWalk.lean` from
commit `fbbb2655bda4938aefc83aaf2a0a459c9a8e6126` in
`TrillionniumFoundation/Hepta`, blob
`698a7249ec0823ae75672d144ac47c295548478f`, SHA-256
`711715fcc0bfb322f04855d3b82ef8c87684db113285f03faa786ba4d3c1c065`.
Its eleven general theorems are retained verbatim and checked as a dependency
of the same proof. This reuse does not claim that another branch's complete
qualification has passed, or add a finite byte-event anchoring claim that
this exporter has not emitted.

The additional `prefix_of_append_take` theorem composes the exact ordinary
physical-action segment between consecutive selected return positions. The
generator explicitly unfolds the original snoc action definitions for every
segment, proves the append equation and length, and descends from the full
action list through named `take` equalities. Every original action remains
present; no unchecked cache or alternate interpreter establishes a prefix.

Local irreducibility annotations only keep inference from unfolding the
entire historical append chain. Each required original definition is
explicitly unfolded in its segment equation, and all equations are kernel
checked. The annotations end with the generated namespace.

## Original qualification and refusal controls

The original counted-call qualifier appends this relation to each existing
same-run `Complete` + physical `Walk` + memory-event proof. Both new finite
conclusions and the seventeen returned-loan model theorems have explicit
`#print axioms` checks. The unchanged prefix dependency contributes its
eleven checks. Generated manifests continue to say `kernel_checked: false`;
only a retained successful original-kernel process and the exact axiom
inventory establish that emitted evidence was checked.

All original observations, ordinary public results, one-tick-short reports,
positive proofs and refusal controls remain required. The two-MiB proof
limit, sixty-second per-kernel deadline, one-MiB combined output cap and
original overall qualification/workflow limits remain unchanged. Generated
declarations use the existing batches of at most sixteen ordinary command
elaborations; each declaration still goes through the same kernel.

Eight additional original-kernel controls change only one selected boundary:
the return event, result slot, origin slot, mutable permission, effect index,
actual borrow parent, an unrelated return slot, or coverage of an original
construction. Each retains the checked positive prefix through the changed
declaration. Rejection requires a non-timeout process failure with every
reported error inside that declaration. An earlier malformed prefix or a
resource-limit failure does not count as rejection.

These controls use the same actual one-cycle observation as the original
memory refusal basis. That local basis checks the full one-cycle physical
Walk and the relevant original byte operations; it does not independently
claim a completed scalar program and cannot replace any of the twelve full
positive observations.

## Scope that remains outside this proof

The additional [accepted return contract bridge](HIA_OBSERVED_RETURN_CONTRACTS.md)
links these physical contracts to the original static `ReturnValid` witnesses.
It retains formal parameter positions even when two actual arguments alias.
That finite link is checked in the same original qualification and leaves the
general implementation scope below unchanged.

Parsing and acceptance of Core, observation collection, extraction of the
accepted return term and reflection into Lean remain executable Python
components. The finite statements do not prove a general refinement of that
checker or evaluator. They do not establish arbitrary recursion, nested
calling leaves, traps, external resource-entry contracts, machine calls,
native memory, loading or any ABI. The corresponding report flags remain
false, and this certificate grants no execution authority.
