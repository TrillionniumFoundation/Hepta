# Accepted call resource names and physical slots

This bridge makes each selected resource argument and result identity
explicit under the existing before/after checkpoint renamings. It reuses
the original accepted call context, return witnesses, renaming functions,
injectivity proofs, physical States and source body Trace. It adds no VM
event, tick, action, trusted axiom or host permission.

## The correspondence

The preceding return-contract reflection preserves formal parameter
positions, scalar holes, return positions, origins and permissions. Its
`Shape` premise distinguishes resources from scalars but does not equate a
physical resource ID with a renamed accepted capability name. Independently,
the preceding `Checkpoint` premise identifies capability multisets under
an injective renaming. Two same-permission loans with equal parents and
roots can be exchanged in that multiset while their result slots remain
different.

`formal/selected/HiaObservedCallBindings.lean` supplies the explicit slot
relation. `Aligned` maps each optional static resource witness to its
renamed ID and compares the whole list with the physical values' optional
resource IDs. `none` entries retain scalar positions. Equal resource
arguments may still alias; distinct returned resources remain bound to
their own declared result positions.

`Bound` records these premises for one original accepted layout:

1. The existing input and output name functions are injective.
2. Renaming the accepted caller frame gives the original physical
   before-checkpoint capabilities, up to the existing list permutation.
3. Renaming the accepted caller-after capabilities gives the capabilities
   of the same complete return State already used by the endpoint proof.
4. Each parameter resource ID is the input renaming of
   `ParameterBinding.actual.name`.
5. Each result resource ID is the output renaming of
   `ReturnWitness.callerResult.name`.
6. Both renamings agree on every name in the preserved caller frame.
7. The original source body Trace connects that accepted frame to the
   existing expanded-after state.

The before-checkpoint premise concerns capabilities. It does not by itself
assert a new theorem about arbitrary call-entry heaps. The existing physical
Walk and full return-State endpoint obligations remain unchanged.
The additional [call-entry bridge](HIA_OBSERVED_CALL_ENTRIES.md) uses this
same `Bound.before` in an original full-State prefix witness and checks the
call/entry events, callee identity, complete anchor partition and ordering
before the existing return endpoint. Its scope remains finite observations.

`aligned_slot`, `bound_parameter` and `bound_result` derive the indexed slot
equalities. `bound_checkpoints` yields the two existing checkpoint
relations. `bound_source_call` reconstructs `CertifiedCall` from the same
accepted context and returns plus its original body Trace.
`bound_coupled_names` combines `Bound`, the preceding `Reflected` relation
and the existing physical `Coupled` action witness. Its conclusion states
that the actual forwarding parent is the renamed accepted argument
capability and the actual forwarding child is the renamed accepted result
capability. The accepted return witness and origin slot remain the same.

`AllBindings` retains every original returned call. The all-member and
returned-effect theorems connect the complete original forwarding inventory
to these identities. Their premises are explicit; they are not a general
Python checker or evaluator correctness theorem.

## Producer and finite conclusions

`tools/hia_counted_call_bindings.py` regenerates the preceding endpoint
manifest through the existing producer chain before using any Lean names.
For each original call it selects the exact accepted caller location and
the original event/snapshot checkpoints. It checks the recorded static
name maps against physical argument and result IDs, checks preserved frame
IDs, and selects the existing complete physical States. It refuses another
call, another checkpoint or a changed inventory.

Generated witnesses refer to the existing checkpoint name functions and
injectivity proofs. Kernel reduction checks the resource-slot equalities;
the producer's Python comparisons do not replace these obligations. The
source body witness is the original `call_*_body` theorem. The endpoint
State is the original one, including its heap bytes.

The two finite conclusions are:

- `observed_call_resource_bindings`: every original call has the explicit
  resource-slot binding under its checkpoint names.
- `observed_named_returns_at_prefix`: all original forwarding effects have
  named accepted origins/results, paired with the existing accepted-return
  and complete-State endpoint conclusions for the same original call list.

All twelve original observations, 63 calls and forwarded constructions,
126 resource parameter slots, 126 resource return slots and 297 load/store
events remain in the full original qualification. Empty call lists in the
zero-cycle observations remain valid. The selected call profile is inherited
from the preceding models; this bridge adds no owned-resource, non-forwarding,
recursion or native-call profile.

## Original gate and targeted refusals

The original counted-call qualification appends this module and its finite
witnesses after the entire previous proof. All previous 40 kernel negative
controls remain unchanged. Three additional controls isolate the new
correspondence:

1. Swap the two distinct same-permission physical return IDs in the output
   renaming. A preceding theorem proves that the swapped injective map
   still satisfies the original capability-multiset checkpoint. The new
   exact result-slot binding must fail.
2. Change the resource ID at one parameter slot in the new binding claim
   while retaining original source bindings, actual call definitions,
   checkpoint names and all earlier proofs.
3. Omit a call binding while retaining the complete original call list.

Each control must fail inside its changed binding declaration. A failure
in the earlier swapped-checkpoint proof, parser, original prefix, or a
timeout does not satisfy the control. The positive one-cycle basis is
checked independently, and all twelve complete positive observations still
run through the original qualification entry point.

Six Python controls check the original alias/result distinctions, scalar
holes and inventory, a result-name swap, an argument-ID change, preserved
frame identity, exact checkpoint anchors and omission of a call binding.
The original 900-second gate budget, 60-second per-kernel limit, two-MiB
complete proof limit and one-MiB combined kernel output bound are unchanged.
Every old proof remains an exact byte prefix. The existing command batches
still elaborate all declarations through the ordinary pinned Lean kernel.

## Claim boundary

The generic theorems are conditional on `Bound`, `Reflected`, the existing
call validity and coverage premises. The generated witnesses establish those
finite relations for the retained programs and original observations. The
source/event/snapshot extraction is still implemented in Python, and this
does not establish its general refinement or general checker admission
soundness. General checker, evaluator, exporter and native ABI refinement
flags remain false. Runtime installation, executable loading and machine
execution require their own original product-chain evidence.
