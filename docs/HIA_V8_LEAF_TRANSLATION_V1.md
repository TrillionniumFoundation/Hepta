# Explicit primitive-v8 leaf comparison through a v7 projection

The API in `hepta.hia_v8_leaf_translation` attempts all-input return-value
and first-specified-trap equivalence for one public primitive-v8 scalar leaf.
It has its own profile, subject and receipt schema:

- Profile: `hia.v8-leaf-v7-projection-return-traps.v1`.
- Result: `hepta.hia.v8-leaf-translation-validation.v1`.
- Scope: `hepta.hia.v8-leaf-proof-scope.v1`.
- Projection rule: `verified-v8-public-scalar-leaf-to-v7-v1`.

The existing translation validator still accepts only its original v1–v7
schemas. Its code and scalar proof-scope contract are unchanged. The new result
contains the old v7 result as nested evidence; it never replaces that result's
subject SHA with a v8 SHA.

## Explicit entry and bounded domain

```python
from hepta.hia_v8_leaf_translation import (
    validate_v8_leaf_translation,
    verify_v8_leaf_translation_receipt,
)

result = validate_v8_leaf_translation(
    original_before_bytes,
    original_after_bytes,
    function="calculate",
    timeout_ms=2000,
)
# A stored result is not authority. At use, recompute over exact originals:
fresh = verify_v8_leaf_translation_receipt(
    original_before_bytes,
    original_after_bytes,
    result,
    function="calculate",
    timeout_ms=2000,
)
```

Both inputs must be immutable `bytes`, within the existing 8 MiB Core
input limit. Dictionaries and already-verified objects cannot manufacture a
raw-input history for this API. The entire before and after programs are
independently verified before the selected function is extracted. Invalid
unselected functions therefore cannot disappear into an accepted projection.

Each original must be primitive `hepta.hia.program.v8`. The selected
name must be public and have the same full scalar parameter/return signature
on both sides. Workspace and composite normalization are outside this entry.

The selected function must satisfy all these conditions:

- Exactly one entry block with its original parameters.
- Only `ret` or a specified `trap` terminator.
- No `call`, resource types or operations, or `return_loans` field.
  The field is rejected even when every entry is null.
- Declared effects are a subset of `{trap}`; no read/write declarations
  are erased.
- Only the legacy scalar operation set, with its unchanged types, signedness,
  widths, attributes, SSA values and order.
- The original legacy caps of 32 parameters, 16 returns and 2,048 operations;
  this entry further restricts blocks to one.

The legacy scalar types include fixed-width integers, 64-bit `isize/usize`,
`bool` and `unit`. All inputs are still subject to complete canonical
admission. This is not a new way to bypass structural, type or effect checks.

`timeout_ms` is a cooperative total ceiling for this new adapter, from
its initial timestamp through source recheck, admission, query and replay.
It accepts integers from 1 through the unchanged legacy 60,000 ms maximum.
The legacy solver receives only the remaining whole milliseconds. A late
result is unknown, with the old result retained as evidence. This does not
provide process isolation or whole-descendant cleanup; a caller that requires
an enforced wall/resource boundary must supply its own existing supervisor.
There is no automatic retry.

## What is projected and why the narrow bridge is valid

For a verified original P and its selected function f, the proof-only
projection contains P's unchanged module name, schema v7, a deep copy of f
as its only function, and an explicit export of f. It changes no field inside
f. The projection goes through a fresh full `verify_program` call and an
exact plain-JSON equality check before the old checker sees it.

The primary semantic difference between primitive v7 and v8 is parameter-bound
returned loans. In this domain there are no resource values, no loan-return
declaration and no calls, so the new loan-return behavior is unreachable.
The scalar opcode catalog and canonical interpreter use the same operations
and scalar types in both versions. By induction over the unchanged operation
sequence, the corresponding local values, first specified trap and returned
tuple are equal. A leaf cannot observe the other functions omitted from the
projection.

This is a reviewed argument under trusted implementation assumptions. The
Python projection, verifier, symbolic encoder, interpreter and solver have
not thereby acquired a machine-checked soundness theorem. It also does not
establish behavior of other original exports.

## Separate subject identities and point-of-use verification

The outer result keeps the actual submitted raw size/SHA and the full original
canonical size/SHA separately for before and after. Pretty-printed and compact
submissions may have identical canonical Core but different raw identities.
The selected function's canonical hash is also recorded.

The projection record identifies its fixed rule, v7 canonical size/SHA, the
original canonical SHA it came from, and the unchanged selected function.
The old receipt retains its own v7 subject, v1–v7 assumptions, source inventory
and solver identity as `legacy_evidence`.

The new outer checker records its own source file together with the actual
legacy dependency inventory before and after the attempt. These are on-disk
observations, not an attestation of imported code or process memory. This
entry records a hosted-Python-only admission policy. Before reading input
identities or admitting Core, it refuses every present
`HEPTA_HIA_*_MANIFEST` key, including an empty value, and every active helper
scope. An empty worker scope is conservatively refused too. The scope query
only observes the existing lock and state markers; it does not call an owner's
`check()`, read its files, construct a helper or enter a native image. The helper
source containing that query is already in the recorded admission inventory.

The same refusal is checked before each admission/projection/proof/replay phase,
after the old checker returns and before reading its subject hashes, and at final
return. A newly observed selection makes the outcome unknown, even if the retained
legacy result says proved. No environment value is cleared or changed by the
adapter. The old checker and every original helper-selection function retain
their existing policy.

These are boundary observations, not an atomic selection lock. As with loaded
code and solver integrity, the profile assumes selection remains unchanged
inside each phase. Concurrent selection changes and selected-native admission
are outside this profile; no native manifest/image identity is silently treated
as covered by Python source hashes.

An UNSAT result can be reported as proved only within this exact domain and
these assumptions. A SAT result is separately replayed on both original v8
programs using the same argument tuple. Each original observation must match
the corresponding projected observation, and the two original observations
must differ. A mismatch, unavailable source identity, changed source, unknown
solver or exhausted deadline cannot become a proof or a counterexample.

`verify_v8_leaf_translation_receipt` repeats original admission, projection
and one legacy query, then compares the original subject, projection, claims,
scope and nested evidence. It returns the fresh result, never the supplied
object. Dynamic elapsed time and the inner remaining solver milliseconds
are not identity fields; the requested outer timeout is fixed and the retained
inner timeout must lie within it. A receipt with missing obligations, changed
raw bytes, altered projection, changed original canonical Core or asserted
execution authority is rejected.

## Explicit unknowns and open boundaries

The actual compiler helper f96 at the source baseline declares
`effects(read,write,trap)`. Its scalar instruction body alone does not
allow this entry to erase the declaration: selecting f96 is unknown. Helper
f98 has those declarations and actually calls f96; selecting f98 is unknown.
Source controls retain both sequences. A future proof-only effect projection
or call-closure extension would need its own explicit domain and review.

This result does not prove Typed module import/export signatures, effect-mask
encoding, internal slot ABI, ELF undefined symbols, PLT32 relocation, object or
loaded text bytes, linking, native execution, whole-language safety, resource
bounds or performance. Equivalence permits both sides to trap and does not
establish normal-return totality. It does not authorize artifact publication
or execution and is not wired into the existing Agent caller contract.

## Controls and qualification boundary

`V8LeafSourceTests` separates raw identity, original admission, public
selection, exact projection/reverification, refusal and receipt routing. Its
synthetic legacy terminals only drive negative source/late/mismatch guards.
They are not SMT or native evidence. Additional routing controls cover both
empty and nonempty manifest selectors, the real empty worker scope, all existing
scope/build/binding markers without consulting their objects, and selection
changes after a legacy terminal or during the final source observation.

`V8LeafSmtTests` requires the real solver. It checks wrap cancellation,
bool/unit returns, signed-versus-unsigned comparison, incorrect arithmetic,
first-trap order, original-v8 counterexample replay and receipt rebinding.
The explicit formal workflow already installs its pinned Z3 dependency and its
unittest gate rejects every skipped test. Generic optional test discovery may
skip this class without Z3; such a skip is never a qualified proof.

The initial author draft is unqualified: no AST, official generation, tests,
solver, native execution or CI has run. Source support metadata must be
regenerated with the repository's official command, and all actual gates must
report their own results before any qualification claim. Existing helper,
Typed module, ARM device or old v1–v7 results are not transferred to this entry.
