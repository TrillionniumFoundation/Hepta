# Accepted return contracts and physical slots

The selected counted-call proof now links each physical return contract to
the existing accepted checker return witness. This closes a finite model
correspondence gap: two read-only formal parameters may have the same actual
resource, so physical identity alone cannot establish which formal was named
by `return_loans`.

The original checker acceptance rules and runtime execution remain unchanged.
The bridge uses the existing `HiaCapabilityCalls.ContextValid`,
`ReturnsValid` and `ReturnValid` witnesses already emitted by the accepted
Core trace. It adds no alternate checker, return simulation or execution tick.

## Kernel obligations

`formal/selected/HiaObservedReturnContracts.lean` defines a shared `Layout`
for an original static call site. Its parameter and result lists retain
scalar positions as `none`. Selected entries reference the original checker
parameter bindings and return witnesses, including their formal identities.

| Obligation | Checked relation |
| --- | --- |
| Accepted static rules | Reuse the original context and return validity theorems |
| Formal parameter positions | Removing scalar holes yields the original ordered parameter bindings |
| Return positions | Removing scalar holes yields the original ordered return witnesses |
| Complete return contract slots | Contract result slots equal every selected result-layout position |
| Declared origin | A contract selects the exact returned witness and that witness's parameter binding |
| Return permission | The mutable bit equals the checked returned witness's kind |
| Actual interface layout | Parameter/result resource shapes retain all scalar holes and the full arity |
| Physical contract identity | The actual physical contract list equals the shared static contract list |
| Every forwarded effect | Compose the original ordered coverage and `Coupled` witnesses with all reflected calls |

`OriginBound` compares formal parameter bindings, not the physical resources
passed as arguments. The latter may alias. `every_returned_effect_accepted`
therefore supplies both the existing event/action/slot coupling and an
accepted static `ReturnValid` witness with the declared origin and permission.

This profile contains view and scalar call interfaces. An owned-resource
interface cannot be represented as a scalar hole: the actual resource shape
check refuses it. Extending this profile requires explicit ownership layout
semantics and corresponding qualifications.

## Producer and original gate

`tools/hia_counted_return_contracts.py` selects each static call context from
the original call event's caller block and operation. The function identity,
parameter order, return slots, origin names and permissions must agree with
the source already admitted by the original checker. One shared layout is
then referenced by every actual invocation of that static call.

The producer first regenerates and compares the preceding returned-loan
manifest. Its output is appended to the existing full combined proof; the
old proof remains an exact prefix. The same twelve original observations,
all 63 forwarded constructions, 126 resource return slots and 297 byte
load/store events remain required. Generated manifests retain
`kernel_checked: false`; the original qualifier establishes checked status
only from a successful pinned-kernel process and the exact axiom inventory.

The original `qualify_hia_counted_call_cfg.py` entry point checks all seven
new generic model theorems and both finite conclusions. The existing
sixty-second kernel timeout, two-MiB proof bound, one-MiB combined output
bound, original sample membership and qualification/workflow deadlines are
unchanged. Commands use the existing batches of ordinary Lean elaborations.

Five additional kernel refusal controls retain the complete positive prefix
through a selected changed declaration:

1. Change both physical and forwarded origin slots together while retaining
   equal actual read arguments and every original static checker declaration.
2. Change the shared declaration's origin slot.
3. Swap formal parameter positions while retaining the original binding list.
4. Omit a declared return slot while retaining the original returned list.
5. Change the declared mutable permission.

The first control specifically tests a mismatch that physical identity alone
cannot distinguish. Rejection must occur inside the new static reflection
declaration; an earlier malformed proof or a timeout does not qualify.
The other controls must fail inside the shared static layout's validity
declaration. All original positive samples and earlier refusal controls
remain mandatory.

## Exact scope

This bridge proves a relation between finite, existing accepted-checker
witnesses and the same finite physical observations. Python parsing,
admission, event extraction and source-to-model reflection remain executable
implementation boundaries; their general refinement is not proved here.

The prior `Call.Valid.site.after` is still used by the physical `CallReturns`
premise. This addition does not prove that field generically equals the end
state of the complete physical action prefix. Arbitrary nested calls,
recursion, external entry resources, traps, native machine calls, loading
and ABI behavior remain outside the selected theorem. The corresponding
general-refinement flags stay false. Evidence grants no execution authority.

The separately checked [call-return endpoint bridge](HIA_OBSERVED_CALL_ENDPOINTS.md)
adds that complete-State equality for every retained call with forwarded
returns. It composes the original `Walk`, the same `CallReturns`, and this
accepted-contract reflection without widening the general implementation
refinement claims above.
