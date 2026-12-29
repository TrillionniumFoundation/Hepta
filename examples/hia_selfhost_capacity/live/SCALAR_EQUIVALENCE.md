# Independent equivalence checks for scheduled and pruned scalar Core

For every well-typed input tuple, the checked edit preserves the returned
word if both evaluations have sufficient resources. The observation omits runtime,
interpreter step counters, costs and stack usage. A caller with a tight step budget
may observe a stopped source program and a completed shorter one.

The checker accepts one explicitly exported v8 function with one SSA block and
one returned word. All definitions and 1–6 arguments have the same type among
`u8`, `u32`, `u64` and 64-bit `usize`. Allowed operations are modular addition,
subtraction, multiplication and bitwise AND, OR and XOR. Each operation takes
two ordered inputs and produces one fresh value. The source has 1–8,192
operations. Removal may leave a parameter return with zero operations.
Checked arithmetic, memory, calls, other effects, branches and loops are
outside the theorem.

## Reproduce

Run at the Hepta root with Python 3.12. The structural checker uses only the
standard library. The solver option and full tests use libz3. A shared system
library or the library shipped with z3py suffices. The recorded version was
4.13.3.0. When using a different solver version compare the reports after
omitting only the top-level `z3` field.

```bash
set -euo pipefail
L=examples/hia_selfhost_capacity/live
T=$(mktemp -d)
for part in before after order swapped; do
    python3 -IB "$L/scalar_trials.py" --fixture "$part" >"$T/$part"
done
python3 -IB "$L/scalar_equivalence.py" schedule_prune "$T/before" "$T/after" --order "$T/order" --z3
python3 -IB "$L/scalar_equivalence.py" schedule_prune "$T/before" "$T/after" --order "$T/order" --smt2 >"$T/query.smt2"
if python3 -IB "$L/scalar_equivalence.py" schedule_prune "$T/before" "$T/swapped" --order "$T/order"; then
    exit 1
fi
python3 -IB "$L/scalar_induction.py" --smt2 64 int.sub.wrap step >"$T/step.smt2"
python3 -IB "$L/scalar_induction.py" | cmp - "$L/scalar-induction.json"
python3 -IB "$L/scalar_trials.py" | cmp - "$L/scalar-trials.json"
```

The [assembly example](scalar-example.hia.inc) has seven instructions. Schedule
`[1,3,0,4,5,2,6]` moves definitions while preserving dependencies. The last two
scheduled operations disappear under pruning. The five remaining operations
compute the same result for all 65,536 input pairs. For `a=1, b=0`, swapping the subtraction
operands changes the returned word from 1 to 255.

For pure scheduling pass `schedule` and the original operation IDs in target
order. For removal without reordering pass `prune` and omit `--order`. For
the composed edit specify the complete pre-pruning order, including removed
operations. The checker consumes Core bytes straight from a producer, with no
access to its register choices, interpreter results or proof receipt.
`--smt2` prints a portable SMT-LIB query for a structurally accepted pair.

## Why the relation suffices

Let a word have width $w$ and range from 0 through $2^w-1$. Arithmetic
uses the low $w$ bits and bitwise operations act pointwise. All six functions
are deterministic and total. Thus a complete source evaluation assigns a
unique value $S(v)$ to each input and instruction result $v$.

1. **Scheduling** requires that the IDs form a permutation. The assigned rank of each operand
   definition is strictly smaller than its consumer's rank. Parameters use
   rank −1. This condition also checks dependencies of later-deleted rows.
2. **Pruning** starts with the multiplicity of every operand use and one
   permanent use of the return. Repeatedly remove operations with zero uses
   and decrement both input counts, even when they refer to the same value.
   Each remaining count equals uses by remaining operations plus the permanent
   return use. A definition on a path to the return cannot be removed, by
   induction on path length. Conversely, from any remaining definition follow
   one use at a time. Source ranks increase strictly, so finiteness forces a
   path to the return. The remaining set is exactly the transitive dependency
   closure. Every retained operand is therefore available in the restricted
   schedule. Skipping the others has no observable effect under totality.
3. **Induction** proves agreement on all retained definitions. The checker compares the exact retained rows, signatures
   and return. In the target prefix, let $D$ agree with $S$ on the inputs
   and all results produced so far. Agreement holds initially by positional
   argument binding. In the next row $d = f(x,y)$, both operands agree,
   so $f(D(x),D(y)) = f(S(x),S(y)) = S(d)$. Storing the result under the
   fresh name $d$ leaves all older bindings unchanged. This proves agreement
   for the next prefix. The returned name has been retained or names an input,
   including the case of an empty target block.
4. **Expression checking** folds both blocks into one table of
   exact typed terms. Argument leaves use negative position IDs. Internal
   nodes use nonnegative IDs indexed by type, opcode and both operand IDs in
   order. Equal returned IDs denote the same expression by structural
   induction. Python tuple equality resolves hash collisions. SHA-256
   digests in the receipt identify artifacts and never decide equality of
   expressions.

[The induction queries](scalar_induction.py) quantify implicitly over arbitrary
source and target arrays by looking for a counterexample in QF_AUFBV. The 16-bit
key domain fits every SSA binding in this profile. The step leaves the two
operand keys free to coincide. For arbitrary key $p$, a failure means that
the new value disagrees with the source result, or that another key changed.
Z3 returned `unsat` on all six operations at all three widths. It returned
`sat` on all 39 controls that drop agreement of the second operand, introduce
another write, or reverse subtraction. See [the results and query hashes](scalar-induction.json).

## Whole-program checks and limits

[The standalone verifier](scalar_equivalence.py) and [SMT encoder](scalar_smt.py)
import no Hepta modules. [The trial harness](scalar_trials.py) uses the project's
fixture builders and hosted expected-edit functions to obtain candidate Core
documents. It also rechecks both documents with the standard Core frontend.
The solver encodes each document separately over shared unconstrained
arguments. The assertion asks whether the two returned bit vectors ever
differ. Solver timeouts and unknown results fail the check.

| Tested transformation | Pairs | Counterexample queries returning unsat |
| --- | ---: | ---: |
| Reorder, including the 8,192-operation case | 185 | 185 |
| Remove unused values, including 84 parameter projections | 220 | 220 |
| Reorder followed by removal | 185 | 185 |

The [trial report](scalar-trials.json) binds the ordered checks and the
8,192-operation source and target to their byte digests. That query covers
two arbitrary 64-bit arguments. Other pairs cover up to 384 input bits.
The counts include identity cases and repeat some sources across edit modes.
An additional small assembly example passes. All 18 declared negative
controls are refused. Three well-typed controls admit differing outputs.
Three others return equal outputs while violating the requested edit.

These are per-pair solver decisions and generic single-step lemmas plus
a mathematical proof of composition. The verifier, parser, model-to-SMT
translation and solver remain trusted. This run did not execute an emitted
program or establish correctness of a machine-code emitter, loader or
runtime. A consumer must use the exact pair it intends to accept and verify
the downstream representation separately.
