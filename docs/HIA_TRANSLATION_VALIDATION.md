# HIA scalar translation validation

`hepta.hia_translation_validation` separates **legal resource flow** from
**preserved function behavior**. Every input first passes the existing
`verify_program` authority. Passing that checker alone cannot authorize an
optimization: a well-typed, memory-safe function can still compute the wrong
answer.

## Supported proof domain

The versioned profile `hia.scalar-acyclic-bitvector-traps.v1` compares one public
scalar function in two independently verified programs. It supports:

- All existing signed and unsigned 8/16/32/64-bit integer types, 64-bit
  `usize`/`isize`, booleans, unit, and multiple return values.
- Acyclic closed SSA control-flow graphs with branches, jumps, and block
  parameters. Phi-like values are merged under exact predecessor guards.
- Wrapping and checked add/subtract/multiply; checked division, remainder,
  shifts, negation, and casts; wrapping casts; bitwise/boolean operations,
  comparisons, constants, and scalar selection.
- Exact return values and the **first specified trap code**. An unused checked
  operation may still trap and cannot be discarded without proving that trap
  impossible. Signed division truncates toward zero; signed remainder follows
  the dividend; signed MIN/-1 traps for both operations. Checked shifts check
  the count, not the bits discarded by a left shift.

The encoder creates symbolic inputs covering every value of each declared type
and asks Z3 whether a behavior difference exists. `unsat` yields `proved`;
`sat` yields `disproved` only after the model's arguments are replayed in the
canonical HIA interpreter and reproduce different observations. This replay
validates counterexamples; it is **not** the basis of the all-input proof.

Loops, calls, resources, foreign code, concurrency, and floating point are
outside this profile. A function is limited to 128 blocks, 2048 operations,
32 parameters, and 16 returns. Unsupported inputs, solver absence, solver
timeout/unknown, and invalid canonical programs return `unknown`; none are
implicitly approved, including an identical unsupported before/after pair.

### Explicit v2 profile for current primitive Core v8

`profile_version=2` selects `hia.scalar-acyclic-bitvector-traps.v2`. It admits
primitive v1-v8 inputs and preserves the same scalar instruction meanings,
widths, signedness, CFG restrictions and first-trap observations. Core v8 adds
parameter-bound returned loans; it adds no scalar opcodes or scalar arithmetic
changes. The ordinary verifier still checks v8 `return_loans`, including the
required null entries for scalar results. The scalar profile then excludes
every resource type/operation, returned loan and call. Composite inputs are not
silently normalized into this v2 admission.

The original API default remains v1 and rejects v8. Select v2 explicitly for
both proof production and `verify_translation_receipt` consumption. V2 requires
the identified Z3 4.15.4 binding/library, and its deadline includes admission,
symbolic encoding, solving, counterexample replay and the final source/scope
checks. Unknown, unsupported, unavailable or late results do not prove anything.

```python
receipt = validate_translation(before_v8, after_v8, profile_version=2)
fresh = verify_translation_receipt(before_v8, after_v8, receipt, profile_version=2)
```

The actual Agent route exposes this profile in
`validation.primitive_v8_scalar_equivalence`. A `hia_verify` request for
`behavior_equivalence` on a changed primitive v8 scalar module automatically
selects it when the existing identity/finite-domain routes do not apply.
All module functions must have unchanged scalar interfaces; each function gets
an independent all-input query, even if the frozen workload does not call it.
Every function must prove equivalent before the module result is `proved`.
One replayed counterexample refutes the module. A missing function, changed
scope, partial inventory, solver drift or expired aggregate budget cannot
satisfy a retained proof. This extends behavior verification, not automatic
optimization, native refinement, normal-return totality or deployment authority.

## API and consumers

### Explicit v2 direct-call comparison

The separate `hia_scalar_call_validation` API compares actual caller/callee
execution. `profile_version=2` selects
`hia.scalar-acyclic-direct-calls-bitvector-first-traps.v2` for primitive v1-v8.
The v1 default keeps its v1-v7 boundary. This is a separately bounded extension,
not permission to pass calls through the call-free translation profile:

```python
from hepta.hia_scalar_call_validation import (
    validate_scalar_calls, verify_scalar_call_receipt,
)

proof = validate_scalar_calls(before, inlined_candidate,
    function="calculate", profile_version=2)
fresh = verify_scalar_call_receipt(before, inlined_candidate, proof,
    function="calculate", profile_version=2)
```

The checker traverses original callee bodies independently of the inlining
producer. Each selected closure is limited to 16 functions, 32 blocks, 512
operations and 32 symbolic call expansions per side. CFGs and call graphs must
be acyclic, each function must return exactly one scalar (including unit), and
all parameters, block values and results must be scalar. Loans, ownership,
allocation, memory and foreign effects remain outside the profile. Argument
expressions, result propagation and the first callee/caller trap are observable.
Both exact closure inventories are retained, so removing an unneeded private
helper after inlining is allowed without trusting an inliner's description.

The real Agent route advertises
`validation.primitive_v8_scalar_call_equivalence`. For admitted primitive
direct-call rewrites it checks every public scalar export, up to 16, including
exports absent from the workload. Public signatures and the export set must
match; each export's actual reachable closure is independently checked. Private
functions unreachable from every export are outside the behavioral claim.
Contexts exposing additional foreign-buffer entries cannot select this scalar
module proof; those entries require their separate behavioral obligations.
The older structural effect checker remains available for its v1-v7 resource
and loop profile; selecting scalar calls does not replace that domain.

Before emission or satisfying a required acceptance claim, the Agent rebinds
the complete actual export/closure inventory and recomputes every successful
call proof. Missing proofs, widened scope, changed callee bytes, solver failure
or an exhausted aggregate deadline refuse consumption. Observing a cached
result preserves its original scoped conclusion and does not constitute a new
proof or authorize execution. The checker, Z3 and canonical VM remain trusted;
this Core proof does not validate the resulting machine code.

### Normal return is a separate property

`validate_scalar_totality(..., profile_version=2)` and
`validate_scalar_call_totality(..., profile_version=2)` explicitly admit the
corresponding primitive v1-v8 scalar domains. Their defaults remain v1-v7.
They prove that every typed input returns normally by querying for any first
trap or missing outcome; the call variant uses the caller's actual guards and
arguments. A program can be equivalent to itself yet fail totality because of
division by zero or checked overflow. A `behavior_equivalence` Agent result
therefore never promotes that result to a totality claim. These totality APIs
also retain source/solver identities, the full deadline and no execution
authority. The bounded-loop validator keeps its existing v1-v7 profile.

### Call-free API

```python
from hepta.hia_translation_validation import (
    validate_translation,
    verify_translation_receipt,
)

receipt = validate_translation(before, after, function="calculate", timeout_ms=2000)
if receipt["status"] != "proved":
    # Keep the previously verified baseline.
    ...

# When loading persisted evidence, bind it to the current exact documents and
# recompute the proof before admitting the candidate.
fresh = verify_translation_receipt(before, after, receipt, function="calculate")
```

`before_sha256` and `after_sha256` bind canonical primitive Core bytes.
`before_input_sha256` and `after_input_sha256` additionally bind the structured
input when composite elaboration is involved. `function`, `profile`, `scope`,
and `validator_sha256` prevent reuse under a different target, profile, or
checker implementation. A consumer may instead call `validate_translation`
fresh and check those identities directly. A serialized `"status": "proved"`
is never an authorization token. Even a forged receipt with correct program
hashes is rejected if the recomputed semantic query is not proved.

The proof covers only the selected function. A module-level consumer must
preserve the public ABI and check every relevant export; one receipt cannot
authorize arbitrary edits to other functions.

## Trust and claims

Z3 and the Python symbolic encoder are in the trusted implementation. The
encoder follows the canonical executable HIA semantics; its correspondence is
tested and inspected, not proved by Lean/Coq. Canonical ownership checks remain
executable checks, not a whole-language soundness theorem. This module does not
prove LLVM/native refinement, resource bounds, latency, energy, or global
optimality. Backend execution requires its existing qualification independently.

The optional `z3-solver` dependency is needed to obtain `proved` or `disproved`.
Absence is reported as `unknown` with `reason = "solver_unavailable"`.

Run the focused adversarial tests and retain a real qualification receipt:

```sh
python -m unittest tests.test_hia_translation_validation -v
python tools/qualify_hia_translation_validation.py --output translation-evidence.json
```

Qualification includes a wrapping cancellation proved for all u32 inputs, a
safe-but-wrong replacement, removal of an observable checked trap, an unsupported
loop, and a forged proof receipt. A missing solver fails qualification instead
of being counted as a successful proof.
