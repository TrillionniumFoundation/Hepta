# Explicit finite scalar prefixes

`hepta.hia_optimization_scalar_prefix.verify_scalar_recursive_prefix` is a
separate relation for explicit primitive Core v8/v9. It can inspect direct
recursion, mutual recursion, non-tail calls, returns and loops. Its successful
status is **`prefix_verified`**. That status is not `verified`, does not prove
whole-program equivalence, and cannot authorize optimized artifact construction,
publication or adoption. The existing scalar call-DAG verifier and both optimized
builders retain their existing behavior.

## Interface and domain

```python
verify_scalar_recursive_prefix(
    base, candidate,
    entry="entry",
    prefix_limits={
        "schema": "hepta.hia.scalar-recursive-prefix-limits.v1",
        "event_limit": 32,
        "call_depth_limit": 8,
    },
    policy=None,
)
```

Both complete programs are canonically admitted again. The entry must be a
public scalar entry in both. Every function, block parameter, local and result
must be one of `i8/i16/i32/i64`, `u8/u16/u32/u64`, `isize`, `usize`, `bool` or
`unit`. `isize` and `usize` are 64-bit in this relation. Only scalar instructions,
calls and the four ordinary terminators are admitted. Declared effects can
contain `trap`; returned-loan declarations must all be null. Resources, memory,
foreign calls and composite lowering are outside this relation.

The programs must have the same schema, function interfaces, block interfaces,
CFG, call sites and terminators. Pure scalar instruction sequences may differ.
The new relation does not infer a call DAG and does not silently change the
admission conditions of the existing DAG relation.

There are no caller-supplied assumptions on entry arguments. Initial symbolic
values range over every value in each declared width, both boolean values, and
the single unit value. Only the explicitly selected entry is proved. An unused
export is not implicitly included in that claim.

## Observations and semantic cutoffs

One event is one of:

| Event | Observed information |
| --- | --- |
| Call | Callee and the ordered, typed arguments |
| Return | Ordered, typed results, including a non-root return |
| Jump | Target and the simultaneously transferred arguments |
| Branch | Condition, selected target and that edge's arguments |
| First trap | The first trap tag and all preceding events |

Each step evaluates the pure scalar segment before the next call or terminator.
If the segment traps, its first trap replaces the pending event and terminates
the prefix. Values computed after that trap are never observed. A terminator
trap occurs after its preceding scalar segment and cannot replace an earlier
arithmetic trap. Trap instruction locations and VM tick counts are not language
observations in this relation.

Calls push an actual callee frame. Returning supplies the actual callee results
to the saved caller continuation. No unconstrained symbolic call result is used.
Block transfer is simultaneous and discards unrelated block locals. Branch
proofs compare only the selected edge's arguments, not values on an unselected
edge.

`event_limit` is an exact built-in integer from 0 through 128. At zero, execution
stops before the first scalar segment. Otherwise it stops before the segment
following the stated number of events. This can intentionally prove an empty or
short prefix of programs that differ later. Such a result says nothing about
the unobserved suffix.

`call_depth_limit` is an exact built-in integer from 1 through 64. The initial
frame counts as depth 1. At the depth limit, equal call arguments are still
observed; the prefix then stops before entering another frame. It does not claim
that the callee terminates or that its result is equivalent. A first trap, root
return or depth stop occurring on the last permitted event retains that reason;
it is not relabeled as an event-limit stop.

## Integer and trap semantics

The implementation reuses the unchanged scalar verifier's finite-width encoder.
Wrapping addition, subtraction and multiplication use arithmetic modulo the
declared width. Checked arithmetic and checked casts observe the first overflow.
Signed division truncates toward zero; a zero divisor is tested before signed
minimum divided by minus one. Checked shifts reject an out-of-range shift count;
signed right shift is arithmetic. Comparisons use the declared signedness.

The receipt records widths and symbolic trap tags. Tags 1 and 2 are the existing
encoder's overflow and division-by-zero tags; bounds, allocation and user traps
have distinct tags in this observation model. These tags are not a process exit
ABI or a newly asserted native ABI.

## Proof obligations and incomplete results

The checker explores paired control states under symbolic entry-input guards.
It first establishes reachability, then asks whether the next observed values
or first trap differ. SAT yields a reached counterexample with entry arguments;
UNSAT allows the corresponding successor states. Loops and recursion repeat
this process only within the semantic limits.

Every feasible path must end at a recorded return, trap or explicit semantic
cutoff. A final UNSAT query proves that the union of these terminal input regions
covers the complete initial input domain. Reachability queries may legitimately
be SAT; they are not themselves equivalence proofs. Event-equivalence and final
coverage queries must be UNSAT for `prefix_verified`.

Computational budgets are separate from semantic limits. The default policy has
a 5,000 ms total deadline, 4,096 scalar operations, 256 explored states and 1,024
queries. Admitted maxima are 30,000 ms, 65,536 scalar operations, 4,096 states and
4,096 queries. The scalar limit applies both to the complete static input pair
and to actual symbolic operations evaluated during exploration. Query text is
limited to 2 MiB per query and complete query/observation evidence to 16 MiB; the
complete receipt is limited to 32 MiB. Exceeding any such budget returns
`unknown` or `timeout`, never a successful prefix with an implicit shorter bound.
An unavailable or nonmatching solver is also incomplete. The solver remains the
existing pinned Z3 4.15.4 implementation, identified before and after verification.
One absolute deadline covers admission, exploration and complete evidence
serialization, hashing and size checking. A final clock sample follows that
sealing work. If it reaches the deadline, a would-be successful result becomes
`timeout` and all three positive prefix claims are cleared. Its complete queries
and terminal observations remain in the failed receipt.

## Evidence and fresh rechecking

The result binds exact input/Core hashes, entry, semantic limits, policy,
checker/solver identities, complete SMT queries and their hashes, reached
terminal guards, cutoff reasons and event traces. All positive claims remain
false until exploration, coverage and the final deadline check close successfully.
`verification_sha256` binds the complete canonical semantic payload: every field
except itself and `elapsed_ns`. The excluded elapsed value is a non-semantic
observation, sampled after the complete evidence is sealed. The size check
reserves its largest admitted unsigned 64-bit encoding before that final sample,
so replacing the reservation with the actual elapsed value cannot grow the
receipt. This avoids a timing/hash self-reference without excluding status,
claims, source identities, policy, solver identities, queries or coverage. A
stored full-file SHA-256 separately binds every byte of an archived receipt.
Neither digest grants authority by itself.

`recheck_scalar_recursive_prefix(receipt, base, candidate, entry=...,
prefix_limits=..., policy=...)` requires this exact receipt schema and status,
then repeats the complete verification from actual inputs. It requires elapsed
time to be a non-boolean built-in integer, nonnegative and strictly below the
declared total timeout for a successful receipt. Apart from that observation,
the fresh complete evidence and its digest must agree.
Rechecking still returns only prefix evidence. It does not call a builder or
convert a prefix receipt into an ordinary optimization receipt.

## Formal and backend boundary

`formal/HiaScalarRecursivePrefix.lean` states the finite, indexed observation
relation and its trace/cutoff composition theorem. Its zero-index case imposes
no conditions on a later suffix. Its call-depth, return-continuation and
first-trap lemmas describe the abstract transition contract. This abstract model
does not itself prove the Python checker, canonical admission, scalar encoder,
SMT solver, compiler or native runtime correct.

The existing scalar operation/LLVM relationships can be referenced with their
own scopes. They do not establish recursive native execution. The new receipt
therefore keeps backend refinement, recursive native refinement, native execution,
termination, whole-program equivalence, exact VM budget-stop preservation,
resource rewrites and artifact adoption authority explicitly false. Unsupported
models are not replaced by a header-only acceptance rule.
