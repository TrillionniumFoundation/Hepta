# Original compiler scanner checks

`tools/qualify_hia_selfhost_scanner.py` performs static verification of the
original hidden scanner bodies and their callers. It first reruns the
[conditional f0 caller checks](HIA_SELFHOST_F0_CALLS.md), including the
full buffer qualification, on the same complete original inputs. A saved
report cannot replace this step. No entry in the compiler is invoked.

| Body | Verified scope |
| --- | --- |
| `f30` | Read-only input and full mutable workspace. The initial cursor may be arbitrary. Two character-scanning loops. |
| `f31` | Decimal scanning, overflow conditions and a loop over digits. |
| `f32` | Complete hidden scalar predicate including checked shifts. |
| `f33` | Keyword lookup, bounded packing loop and 103 conditional selections. |
| `f110` | Conditional call to the verified `f35` error handler. |
| `f27` | Only the seven token arguments passed directly by `f0`. |

The tool decodes 8,138 instructions in these six original bodies and checks
112 block intervals. Every side of a conditional select must match a closed
diamond of loads, stores and branches. Checks retain both input arms and the
actual common result slot. Arithmetic after an instruction with unmodeled
flags must define new flags before any condition can consume them.

## Simulation and termination

One set of queries compares each Core step against every decoded instruction
in the corresponding interval. It checks each trap guard in order, including
the preceding memory effects, every access address, register and frame
arguments at calls, result stores and parameter transfers across all exits.
A verified callee on identical inputs may abort on both sides. On a normal
return the proof continues for any matching result and memory, or uses an
already checked word-effect summary. The scanner call graph is checked in
callee-first order. An unexpected recursive call fails the check.

Exactly four cyclic block components are admitted. Within each component
the rank is the pair of the complemented unsigned cursor and the descending
position in the reviewed block order. The cursor must stay unchanged on all
forward transfers inside the component and strictly increase at its unique
backedge. A short-circuit flag leading to an increment implies that the cursor
is below its limit. Both a stalled cursor and an unsigned wrap violate the
proof. The checked call DAG and the finite ordering of components complete
the termination argument for these scanners. The three outer `f0` backedges
have only their previous step checks.

A separate group of queries checks sufficient conditions for normal return.
These conditions are absent from the general return-or-abort checks. For
`f30` the stronger condition is that the initial cursor in workspace bytes
0 through 3 is at most the input length. In `f0.b8` the preceding fill and
stores force it to zero, so this first call returns normally. At `f0.b16`
the block abstraction admits an out-of-range cursor. That satisfiability
witness does not show global reachability. The second call retains a checked
return-or-abort relation without an unconditional normal-return claim.

The direct `f27` calls use exactly 0, 10, 300, 301, 359, 396 and 402.
The source and machine edges from `b0` into `b1` and from `b2` into `b3`
must each be unreachable under that restriction. The interface checks still
inspect the two excluded call sites. No theorem about their targets `f116`
or `f118`, any other token or guaranteed normal return from `f27` is issued.

In total, eleven more direct calls are covered in this scope. Thirteen other
direct `f0` calls still need matching behavior outside the scanner proof.
The reserved 32 KiB disjoint caller stack includes 27,168 bytes for the
deepest composition with the original helper stack reservation. As before,
the model assumes live initialized data, exclusive mutable loans, SysV,
the checked loader and libc contracts, the independent Python semantics
and pinned Z3. The result grants no execution, adoption or publication
authority. It does not prove full compiler or outer-loop termination.

## Qualification

Use fresh private output directories outside a clean source tree.

```sh
python -B tools/qualify_hia_selfhost_scanner.py \
  --expected-head "$(git rev-parse HEAD)" --output "$OUT/first" \
  --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
python -B tools/qualify_hia_selfhost_scanner.py \
  --expected-head "$(git rev-parse HEAD)" --output "$OUT/replay" \
  --supplied-directory "$OUT/first"
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_scanner \
  tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```

Each run retains 95 helper, 115 caller and 457 scanner queries and replays
each in a fresh solver context. The final `scanner.json` binds the unchanged
scope of the prerequisite `f0-calls.json`, including its original 24 open
calls. The scanner report records which eleven of those were subsequently
checked, plus the thirteen remaining sites. A timeout, unknown result or
counterexample fails the run.
