# Counted returned-loan loops: control, resource paths and VM events

This profile adds an explicit decreasing control measure to the existing
actual v8 call/CFG resource proof. It reads the original accepted Core,
checks its scalar bindings, and composes the resulting normal cycle count
with the previously checked resource paths. Core admission and source syntax
remain unchanged.

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_counted_call_cfg
python -B tools/qualify_hia_counted_call_cfg.py \
  --expected-head FULL_40_CHARACTER_FROZEN_COMMIT \
  --lean /absolute/pinned-checker/lean-4.19.0-linux/bin/lean \
  --output-directory /absolute/new-counted-evidence
```

## Source obligations

The observed caller has four distinct blocks: setup, header, body and normal
finish. Setup passes a public `usize` parameter into the header counter slot.
The header's sole operation compares its preserved zero with that counter;
its actual comparison result selects the body on the positive branch and
the finish otherwise. The body returns through one backedge. The value
passed into the counter slot must be the actual `int.sub.wrap` output of
the incoming counter and a preserved unit constant.

The observer checks the complete simultaneous argument maps, including
setup's literal zero and one and their preservation through both cycle
edges. It does not infer these properties from variable names or an
annotation. Other scalar values can change in the body. Ordinary SSA
uniqueness, types, calls, effects and capability admission come from the
original checker, which runs before this additional profile.

Every call is in the body and invokes an actually checked, noncalling
single-block returned-loan leaf. The inherited observer retains each local
callee operation, returned-loan contract, expanded caller operation and
original CFG transfer. All original resource-profile bounds remain in force.

## Decreasing measure and complete normal cycles

The scalar model uses the original 64-bit unsigned domain. A positive
transition requires `0 < remaining < 2^64` and computes
`(remaining - 1) mod 2^64`. Lean proves that its successor plus one equals
the original counter. Every finite transition prefix therefore has length
at most the initial counter, and a completed trace ending at zero has
exactly that many cycles. An infinite sequence of positive transitions is
impossible in this model.

The proof generator retains concrete setup-to-header, header-to-header and
header-to-return paths from the original resource graph. It composes the
cycle for the count proved by the scalar relation and applies the existing
`Closed`, `Unique` and `Compatible` preservation theorem. The observed normal
return has no remaining local capabilities.

## Exact normal VM event formulas

The source-derived formula is `base + input_counter * period`. It counts
the root invocation, each caller operation and terminator, and every leaf
invocation, leaf operation and return. A returned-loan forwarding operation
inside the existing return handler adds no separate VM tick.

| Original Core case | Base ticks | Ticks per complete cycle | Formula |
| --- | ---: | ---: | --- |
| `loop_shared_returns.hepta` | 15 | 19 | `15 + 19n` |
| `loop_mutable_returns.hepta` | 25 | 15 | `25 + 15n` |

The qualifier executes the actual original VM for counts 0, 1, 3 and 17.
Each normal execution must use exactly the derived number of ticks. A
second invocation with one fewer allowed tick must raise the original
`steps` budget failure. Source controls also exercise 257 cycles and an
additional actual returned-loan call. They refuse accepted Core whose
comparison, unit, decrement or backedge bindings cannot support this measure.

## Qualification and scope

Both original resource cases and their nine resource theorem diagnostics
remain mandatory. Six additional final theorem diagnostics must have exactly
the expected identities and original standard-axiom allowlist. A deliberately
changed model that leaves the counter unchanged must be rejected by Lean at
`step_rank`, within the unchanged 60-second per-process limit.

The replay binds the exact clean commit, full required source set, original
Core bytes, generated proof bytes, actual Lean executable, support-file hashes
and original VM observations before and after execution. A null expected head
is explicitly development evidence. Rendering reobserves the complete original
Core before accepting retained control, cost or path records.

The scalar `Execution` relation describes complete normal cycles. Its
existence does not prove allocation success, nontrapping heap execution or
sufficient runtime call capacity. The actual VM's finite policy limit can
reject a large input even though the mathematical counter decreases. Tick
events are distinct from CPU time, native instructions, stack bytes and OS
scheduling. The source observer and Python implementation still require a
general refinement proof; this profile does not establish whole-language
soundness or native ABI behavior. Its receipt grants no execution, adoption,
installation or deployment authority.
