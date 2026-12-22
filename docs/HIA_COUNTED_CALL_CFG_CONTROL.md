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
existing `Trace`/`Execution` witnesses and also supply the finite `Complete`
witnesses described below. This finite connection does not discharge the
general implementation-refinement obligation.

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

### Actual finite events to metered Complete

`hia_counted_observed_complete.py` exports the same four original normal
observations into the source-bound `HiaCountedMeteredControl.Complete`
relation. It reads the recorded scalar environment before and after each
instruction. It emits the concrete word-operation proof or the exact
declared-output footprint, executes the reflected leaf body in the recorded
callee environment, and checks simultaneous call arguments and returned
scalar projections. Header proofs use the recorded Boolean branch. Each
positive iteration uses the actual body and backedge; the false branch uses
the actual finish block.

The witness's tick indices come from differences between original event
positions. Every original event belongs to exactly one root entry, root
operation/terminator, or leaf entry/body/return. The leaf-call constructor
must account for the caller operation and all leaf events before the next
caller event. The root `Complete` constructor adds its original invocation
and setup terminator. The generated bridge inventory records each event,
SSA slot, total-environment completion, binding and proof declaration, and
refuses omitted or reused events. Actual tick totals are not replaced with
the source-derived formula.

The Lean environment is a total function, while a VM block has only its
currently defined SSA variables. `HiaCountedObservedComplete.lean` supplies
six small theorems for a finite list plus an explicit fallback. Defined
scalar slots contain their actual recorded natural values; Boolean values
use zero or one. Resource slots use an explicitly opaque zero projection.
The root's undefined slots initially use zero. A simultaneous call or CFG
transfer changes the destination's unbound fallback to the source's slot
zero, as required by the existing `transfer` definition. This can be
nonzero: the first header after setup inherits the public count from source
slot zero. Filling that tail arbitrarily with zero would not establish the
existing full-environment relation.

Within a block, SSA output slots extend the observed prefix. The table
lemmas prove that all other slots, including the infinite tail, remain
unchanged. Every concrete word result must equal the recorded appended
value. Simultaneous binding equalities check the complete finite argument
list and the fallback. The exporter currently requires natural-valued
recorded scalars below `2^64`; it does not silently encode negative or
floating-point scalar values.

For each of the four executions, Lean constructs a finite `Complete`
witness and applies the already proved parameterized theorem to that same
witness. Four additional diagnostics jointly establish the four Completes,
their `Execution` witnesses, cycle/tick equalities, and the corresponding
static resource Walk and normal resource discharge. The resource Walk is
still a static capability proof. Projecting resource values to zero does
not establish concrete loan identities, heap behavior or arbitrary return
permutations.

The additional `scalar_return_complete.hepta` control returns the actual
nonzero `u8` loaded by a leaf together with its two returned loans. It uses
ordinary Core admission, the same four counts, and the same normal and
one-tick-short VM invocations. Its base and period remain 15 and 19. This
ensures that the returned-scalar obligation has a nonzero observed value;
the original two resource cases remain unchanged.

Six additional kernel controls alter one concrete boundary: a call interval
loses one leaf-entry/return tick; a leaf scalar argument changes; an unbound
transfer tail is incorrectly zeroed; a subtraction result changes; the
observed scalar return changes from 19 to 20; or the root entry tick is
omitted. Each control retains the complete positive proof prefix through
the selected declaration, and every emitted error must lie in that changed
declaration. The scalar-return mutation updates the corresponding arbitrary
output footprint consistently so that its rejection must come from the
return binding. These controls do not replace any original positive or
negative gate.

This is a finite, kernel-checked bridge from retained observations to the
normal scalar/call projection. The observer, exporter, admitted source
mapping and host remain trusted. `original_vm_to_metered_complete_refinement_proved`
and general evaluator/heap refinement claims remain false. The new finite
witness claim is reported separately. The observations do not establish
all-input completion, arithmetic semantics for opaque operations, wall time
or native ABI behavior.

The [observed memory-event extension](HIA_OBSERVED_MEMORY_EVENTS.md) separately
couples every selected actual `buffer.load` and `buffer.store` to these same
finite Complete environments and the same physical heap Walk. Resource
identities use an independent Option-valued slot table, preserving this
model's opaque resource zeros. The event/operand link remains finite and
does not discharge general evaluator refinement.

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

After those original gates, all three finite Complete cases require the
original 49 theorem diagnostics plus the six table lemmas and four finite
Complete diagnostics, with the same standard-axiom allowlist and no proof
placeholders. Both complete proof files and every negative-control prefix
retain the original two MiB proof limit; the original one MiB checker-output
limit and 60-second process timeout are unchanged. The source identity now
includes the finite bridge model, exporter, qualifier, tests and additional
Core control. A failure in any added gate keeps the overall qualifier failed.

The checker uses explicit `-j1 -DElab.async=false` arguments for original and
module-replay invocations. The single worker avoids depending on host CPU
discovery, which can exceed a container's usable CPU allowance. The actual
arguments and `kernel_threads=1` are retained in process evidence; no proof
source, kernel obligation or negative control is removed by this setting.

The overall qualification budget is 900 seconds. A direct kernel invocation
receives the smaller of 60 seconds and the remaining overall allowance. Its
record includes phase, elapsed time, starting whole-gate allowance, effective
timeout, observed `raw_returncode` and a specific `timeout_reason`.

A module-replay case records its phase, starting whole-gate allowance and
whether its shared deadline is constrained by the case or whole gate. Each
actual child records its own launch, effective deadline allowance, elapsed
time, raw exit and timeout reason. Its unchanged 0.25-second I/O-to-retirement
reserve remains inside that deadline. An aggregate containing several children
has no single raw process exit; the original values remain in its unit records.

A late process exit retains its observed raw code, while its qualification
`returncode` remains null and `timed_out` remains true. Insufficient budget
before launch, I/O expiration, child-wait expiration and late retirement or
decoding are recorded at the layer that observes them. A timeout is never a
successful negative control. The final report includes available process
timings on failure; it does not treat them as a machine-code benchmark or as
complete accounting of Python/export work.

The counted gate selects fresh source-bound module replay for every local
physical, memory, return and call refusal. Each family declares an explicit,
ordered, dependency-closed model inventory. Complete cases retain the full
inventory. The retained original proof must contain every selected model body
byte for byte; a compiled copy cannot restore a missing or changed source.
Every positive basis and negative source remains complete. Replay records map
each error from its actual declaration unit to the original source location.
An error in an import, restored directive, generated closer or appended axiom
audit cannot satisfy the changed-declaration refusal condition.

Each refusal requires a completed, reaped kernel process and every original
axiom query exactly once under the original axiom allowlist. Output overflow,
decode failures, incomplete retirement and timeouts keep the gate failed.
Model compilation and all declaration units share the unchanged 900-second
whole-gate and 60-second case budgets. This path retains the same original
positive cases, negative controls and source-byte bounds.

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

The additional same-run physical buffer/loan development is documented in
[HIA_OBSERVED_RESOURCE_HEAP.md](HIA_OBSERVED_RESOURCE_HEAP.md). It separately
checks selected actual byte/loan transitions and admitted-resource checkpoint
renamings, retaining the general evaluator/heap refinement boundary above.
