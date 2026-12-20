# Deterministic physical prefixes and exact guard decisions

`formal/selected/HiaObservedHeapDeterminism.lean` connects the selected heap
model's Boolean decisions to its logical rules and establishes a unique state
at each accepted action prefix. This supplies the uniqueness side of the
physical-prefix correspondence used by `HiaObservedMemoryWalk`.

## Guard correspondence

For arbitrary finite capability lists, the model proves both directions of
the following equivalences:

| Executable Lean decision | Logical premise |
| --- | --- |
| `checkFresh caps name = true` | `Fresh caps name` |
| `checkFree caps name = true` | `Unreferenced caps name` |
| `checkAccess caps capability write = true` | `Access caps capability write` |

These are statements about the existing Lean Boolean functions, including
their membership, kind and child-loan checks. They quantify over every input
to those functions. Relating the complete production Python checker to these
functions remains a separate implementation obligation.

## Unique execution states

`step_deterministic` proves that two accepted `Step` transitions with the same
initial physical state and action have equal final states, provided physical
capability names in the initial state are unique. Borrow transitions use
`unique_same_name` to identify the source capability. Write transitions also
identify the backing byte list from the common heap lookup. The result uses
the existing transition constructors and does not add a new execution rule.

`walk_deterministic` lifts this property to arbitrary finite action lists.
The proof decomposes equal lists at their final action, applies the induction
hypothesis to their preceding walks, and uses the existing resource trace's
preservation of uniqueness for the final step. Initial uniqueness is the
only additional premise; `Safe initial` already includes it.

The two `anchored_*_is_only_endpoint` theorems then state that every accepted
walk over an occurrence's exact `take effect` or `take (effect + 1)` prefix
ends in the physical state recorded by that occurrence. Together with
`PhysicalAnchored`, this establishes both existence and uniqueness for each
recorded physical prefix. Scalar/resource slot coupling, event coverage and
actual evaluator observations keep their existing independent obligations.

## Verification and integration status

The ten theorem declarations were checked with the pinned Lean 4.19.0 binary
(`92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023`). The final
model check completed in 2.843 seconds and the complete axiom audit in 2.495
seconds, each below the existing 60-second limit. All ten theorem queries
were present; the only dependencies were `propext` and `Quot.sound`.

The checked model digest is
`f086f438eb8909bc529da3d8b6ba91be51e8e9c6dcae1c001f13f50e073d1838`.
All ten previously checked dependency sources and compiled modules were
rehashed before and after the audit. This was a same-session generic-model
check, not a fresh complete source checkout qualification. The original
combined finite-observation gate and implementation/machine correspondence
remain separately recorded in their own reports.
