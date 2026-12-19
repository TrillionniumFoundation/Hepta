# Counted returned-loan loops: control, resource paths and VM events

This profile adds an explicit decreasing control measure to the existing
actual v8 call/CFG resource proof. It reads the original accepted Core,
checks its scalar bindings, and composes the resulting normal cycle count
with the previously checked resource paths. Core admission and source syntax
remain unchanged.

Version 2 also reflects the actual scalar instructions, their output slots
and simultaneous edge arguments into Lean. The kernel checks the binding
obligations and proves that every normal execution of this accepted scalar
projection follows the decreasing counter relation.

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

## Kernel-checked scalar bindings

`HiaCountedControlBindings.lean` gives word constants, wrapping subtraction
and unsigned comparison explicit semantics. Other normally completed
instructions may choose arbitrary values for their declared outputs while
preserving other scalar slots. This includes the scalar projection of a
returned-loan call: the separate resource proof checks its actual body,
borrowed parameter context and returned capabilities.

The exporter assigns slots to the original block parameters and operation
outputs. Each reflected row retains its original Core instruction and source
position. Transfers read all source arguments from the preceding environment,
then bind the new block's parameter slots simultaneously. No source identifier
is emitted as Lean code.

The accepted binding obligation checks seven symbolic results plus the
original four block identities, edge targets and parameter arities:

| Point | Required expression in the preceding inputs |
| --- | --- |
| Setup counter | The actual public counter parameter |
| Setup zero and unit | Literal zero and literal one |
| Header branch condition | Unsigned zero-slot less than counter-slot |
| Complete backedge counter | Wrapping subtraction of counter-slot and unit-slot |
| Complete backedge zero and unit | The same preceding zero and unit slots |

Ten generic theorems prove the symbolic evaluator sound for this normal
scalar projection, establish the initial invariant, preserve it across the
actual reflected cycle, and show that the false exit branch has counter zero.
Their composition proves that any complete normal setup/cycle/exit execution
performs exactly the public input's number of cycles. The resource theorem
uses that same cycle count in its repeated observed resource path.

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

## Parameterized normal call and loop accounting

`HiaCountedMeteredControl.lean` connects one normally completed reflected
execution to the counter model. Its instruction relation counts the original
caller instruction, then each noncalling leaf's entry, body operations and
return. Leaf arguments and returned scalar projections use simultaneous
bindings. The same relation includes setup, both actual branch conditions,
the backedge map, the false edge, the finish block and root entry. It retains
both the number of completed cycles and the total tick count as indices.

The source observer reflects the original leaf body and its actual argument
and return slots, including multiple returned loans and repeated call
occurrences. It reuses the existing scalar-operation projection and checks
that erasing metered caller instructions gives the already accepted scalar
control program. A separate concrete Lean obligation computes the base and
period from the reflected instructions and leaves, and compares them with
the original source event formula.

Eleven generic kernel-checked theorems establish erasure, instruction costs,
loop refinement, complete cycle counts and complete execution costs. Under
the original accepted scalar bindings and public input bound, the same
normal metered execution yields an `Execution` witness with its own tick
index. The source-specific composition uses that execution's cycle count
for the original resource graph, proving the exact tick formula and normal
resource discharge together. It does not choose a separate abstract
execution with a predicted number of ticks.

The range premise remains explicit. For example, modulo two, subtraction
of one from three wraps to zero, while the bounded `Step` relation rejects
that transition. A kernel-checked counterexample records this boundary.
The qualifier changes the counterexample to assert the invalid transition
and requires Lean to reject it. Another negative control adds one operation
to the reflected leaf while preserving the original declared base and
period; Lean must reject the concrete cost obligation.

These are parameterized statements about the normal reflected relation,
not finite VM samples promoted to a general evaluator theorem. Operations
outside the selected word semantics still expose only their declared scalar
output footprint. Normal leaf and heap-operation completion is a premise;
resource values use the independent original call certificates. General
Python projection/evaluator refinement, heap success and policy capacity
remain unproved. Existing finite VM observations and all their original
negative controls remain required. Those observed event streams retain their
existing `Trace`/`Execution` witnesses; exporting them as witnesses of the new
metered `Complete` relation remains separate work.

### Original interpreter frames and finite kernel witnesses

For the same four counts, a second normal invocation installs a bounded
CPython profile hook around the original public `execute_program`. The hook
reads the original `invoke` frame at each existing entry, operation and
terminator `tick` call. It records source callsites, function/frame identities,
depth, scalar arguments, live scalar registers, instruction positions and
the original global step counter. Before and after execution, compilation of
the retained source bytes must match the loaded VM method/function code,
globals, closure and defaults; compilation does not execute that source.
It replaces no evaluator method. An existing
profile or trace hook is refused, and the new hook is removed even when the
ordinary evaluator raises its original budget failure.

The retained event stream must account for every original tick. Its validator
reobserves the original Core through the current checker, checks each declared
scalar type and output footprint, and evaluates the reflected `usize`
constant, wrapping subtraction and comparison semantics. It follows the
actual Boolean branch and simultaneous block-argument map, and checks that
each callee occupies exactly the interval following its original call event.
Scalar call arguments and returns must agree with their caller bindings.
The observed public result must equal the independent ordinary invocation.

The actual header counters then supply four finite Lean `Trace` witnesses
per case, with exactly the original 0, 1, 3 and 17 counts in that order.
The same observed transitions also construct four `Execution` witnesses.
Each witness includes the source-derived base and cycle cost and the actual
number of retained VM events. Its final tick index is read from the original
observation, rather than filled with the predicted formula. The kernel checks
every cycle constructor and its final event total, then applies
`execution_ticks` to obtain the exact source-bound formula for that execution.
The public value types, result summary, word width and report scope are checked
as well. Four additional theorem
diagnostics establish these observed decreasing traces and their completed
cycle counts, normal executions and exact tick formulas. The qualifier retains
every observation and generated witness;
changing a witnessed transition from `3 → 2` to `3 → 3` must fail at the
finite witness in the original Lean kernel. A separate negative control changes
only the observed tick index of the three-cycle `Execution` witness by one,
preserving its source costs and all transition proof terms; Lean must reject
the changed declaration. This adds a direct check between
these concrete interpreter executions and the counter relation. General
evaluator refinement, all-input execution success and heap semantics remain
separate proof obligations. Profile instrumentation has overhead, so these
observations do not establish execution speed or optimization benefit.
CPython, imported helpers and the surrounding process remain in the source
qualification's trusted base; the observer is not an isolation boundary.

## Qualification and scope

Both original resource cases and their nine resource theorem diagnostics
remain mandatory. Each case also requires the original six counter theorem
diagnostics, five concrete binding/composition diagnostics and ten generic
binding-model diagnostics, four concrete metered execution/composition diagnostics,
eleven generic metered-model diagnostics and four finite observed-VM diagnostics,
with exactly the expected identities and original
standard-axiom allowlist. A deliberately changed model that leaves the counter
unchanged must be rejected by Lean at `step_rank`. A second mutation returns
the unchanged incoming counter on the actual reflected backedge; the kernel
must reject it at `actual_control_bindings_checked`. The observed transition
mutation must fail at its finite witness, and the changed tick total must fail
at its finite `Execution` declaration. The changed leaf length must fail at
`actual_metered_costs_checked`, and the invalid unbounded transition must fail
at `missing_range_counterexample`. All use the unchanged 60-second per-process limit.

The replay binds the exact clean commit, full required source set, original
Core bytes, generated proof bytes, actual Lean executable, support-file hashes
and original VM observations before and after execution. A null expected head
is explicitly development evidence. Rendering reobserves the complete original
Core before accepting retained control, cost or path records.

The scalar projection and `Execution` relation describe normally completed
operations and cycles. Their theorems are conditional on normal operation
completion; allocation success, nontrapping heap execution and sufficient
runtime call capacity need their own evidence. The actual VM's finite policy limit can
reject a large input even though the mathematical counter decreases. Tick
events are distinct from CPU time, native instructions, stack bytes and OS
scheduling. The reflected scalar program now has a proved binding checker;
the Python source projection and complete evaluator still require a general
refinement proof. Whole-language soundness and native ABI behavior remain
separate obligations. Its receipt grants no execution, adoption,
installation or deployment authority.
