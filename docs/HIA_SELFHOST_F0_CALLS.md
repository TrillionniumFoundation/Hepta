# Conditional caller verification for the original selfhost f0

`tools/qualify_hia_selfhost_f0_calls.py` checks the pinned direct x86-64
compiler's public wrapper and its internal caller, including every outgoing
transfer in all 52 Core blocks. This is a static experiment. It grants no
execution, adoption or publication authority. Its only successful status is
`conditional_caller_steps_checked`. Full `f0` refinement remains open.

## Scope

The tool always runs the original [buffer fragment qualification](HIA_SELFHOST_SCALAR_FRAGMENTS.md)
from scratch. That run rechecks the complete original source, Core, object,
shared ELF, symbol partition and 1,956 call relocations, and replays 95 SMT
queries over the ten selected buffer closures. The caller proof consumes
the same pinned input in that checkout. A previous receipt cannot replace
either run.

The 589-byte public `f0` and 22,439-byte hidden `__hia_native_fn_0` are
decoded in place. Ordered extent, null, overflow and overlap checks precede
the private call. Empty ranges have no alias conflict. The public result
keeps the low 32 bits or an ordered ABI failure status. The proof matches
the actual wrapper and prologue instruction sequences, including the six
incoming register words and the separate private result slot.

Each block is verified for every related live-in state. The first three
parameters retain the input, output and workspace descriptors. The workspace
is exactly 1 MiB after the initial length test. The pass counter starts at
zero, ranges up to three at `b7` and is less than three inside a pass. Every
transfer checks the destination's parameter slots, data bytes, guard and
invariant. A single step must either transfer to the exact corresponding block
or perform the matching return. A feasible native abort inside these caller
steps, unexpected external target, unmodeled instruction, stray stack read
or incorrect helper argument fails the run. The invariant is checked across
the `b31 → b28`, `b61 → b7` and `b62 → b7` backedges. These checks cover a
single iteration from arbitrary related states. They establish no termination
bound on either loop.

| Sites in f0 | Scope |
| --- | --- |
| 10 calls to `f36`, 2 to `f37`, 2 to `f38`, 12 to `f39` | Actual argument and result slots, all argument words, offsets, call alignment and disjointness. Four additional lemmas connect the helper proofs to their little-endian read or write effects. |
| 3 calls to `memset` | Actual target, range, data byte and count. The trusted libc effect is applied only at a matching call. |
| 24 calls to 16 remaining helpers | Caller target, flat argument words and private slots checked. The callee behavior remains an assumption. On a corresponding normal return the model allows any common result word and memory. |

The caller proof has 115 obligations. Every query is retained and checked
again in a new solver context. There are four helper effect lemmas, a wrapper
equivalence check, two nested-stack checks, 52 live-in consistency checks, 52
block transfer checks, and two existence and two equivalence checks for the
following composed paths.

- For an admitted short workspace the caller returns `0xfffffffe` without
  writing caller data or invoking another helper.
- For a full workspace the first unresolved call is `f30` in `b8`. The
  checks establish both descriptors at this boundary and every workspace
  byte after the three fills, helper writes and the local store. The zeroed
  half-open ranges are [0,256), [264,280), [344,352), [360,376), [432,440),
  [858368,875776) and [924928,926464). Offset 248 has byte 4, offset 432
  has byte 1, and bytes outside the ranges remain unchanged.

The caller provides live initialized ranges with exclusive mutable loans
and a disjoint 32 KiB stack for this composition. The nested helper proof
itself still requires its original 16 KiB below the callee's stack pointer.
The tool checks numeric guard and stack arithmetic. It assumes live storage,
SysV AMD64, conforming ELF loading, libc semantics and the independent Python
models with pinned Z3. The 24 open calls require matching behavior including
caller frame preservation, stack sufficiency and memory effects. The tool
makes no claim about their termination, aborts or correctness. Block live-in
satisfiability does not imply global reachability.

## Reproduction

Use a clean checkout in the existing checked-encoder environment. Select
fresh private outputs outside the checkout.

```sh
python -B tools/qualify_hia_selfhost_f0_calls.py \
  --expected-head "$(git rev-parse HEAD)" --output "$OUT/first" \
  --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
python -B tools/qualify_hia_selfhost_f0_calls.py \
  --expected-head "$(git rev-parse HEAD)" --output "$OUT/replay" \
  --supplied-directory "$OUT/first"
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_f0_calls
```

The helper output is `report.json`. The separate `f0-calls.json` binds the
helper report and records every original call PC and target, interval, open
assumption and replayed query digest. The latter is written only after every
caller obligation succeeds. Timeouts, unknown results and counterexamples
fail closed. Neither command calls any compiler entry.
