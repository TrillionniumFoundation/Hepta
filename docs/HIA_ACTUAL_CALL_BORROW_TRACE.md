# Actual v8 call contexts and returned-loan correspondence

The `reference-core-v8-leaf-call-borrow-context-v1` profile connects the actual
Python Core checker's caller and callee states to the retained Lean capability
model for concrete, accepted programs. It supports sequential calls, two read
parameters that share an actual resource or root, exclusive mutable parameters,
callee temporary loans, and parameter-bound loan returns.

It is a finite static correspondence certificate. It does not assert general
soundness of the Python checker, call expander, interpreter or native backend.

## Production path

`tools/hia_capability_call_trace.py` first runs ordinary `verify_program` on
the original primitive v8 source. It invokes the production leaf-call proposer
and independent ordered-trace verifier from `hepta.hia_call_expansion`, then
ordinarily admits the actual expanded Core as well.

The exporter replays three real production checker paths:

1. The original entry function, including its actual `call` instructions.
2. Each callee body, with its declared formal types and original parameter
   origins.
3. The actual expanded entry, including explicit borrowed-return boundary
   events produced by the normal expander.

Every instruction and before/after capability record is retained. The source
bytes, canonical original Core, canonical expanded Core, expansion sites and
verification, actual callee finish states, declared `return_loans`, terminators
and source-to-expanded operation positions are preserved in the trace.

The production parameter-state expression has been extracted unchanged into
`hia_program._initial_function_capabilities`. The normal verifier and exporter
now invoke the same initializer. The `track_origins` condition, capability
comprehension, field expressions and their evaluation position are unchanged.
No rejection condition or exception handler moves into the exporter.

## Call contexts and aliasing

The retained `HiaCapabilityCalls.lean` model separates a parameter binding from
a fresh declaration. These are different relations:

| Relation | Required property |
| --- | --- |
| Formal parameter identities | Unique within the callee |
| Formal-to-actual names | May repeat for read-only bindings |
| Formal roots to actual caller roots | May repeat for read-only bindings |
| Fresh callee resource declarations | Injective, disjoint from the complete caller frame |
| Original caller declaration identities | Injective in the common expanded identity inventory |
| Expanded resource declaration identities | Injective in that same inventory |

`Ready` requires actual access to each supplied capability. A read formal can
receive a mutable actual, but a mutable formal requires a mutable actual.
Distinct formal parameters sharing an actual root must both be read-only.

The local callee trace separately retains and proves its formal types. Passing
a mutable actual to a read formal therefore does not give the callee mutable
permission.

For every callee prefix, `ContextValid` checks all of the following:

- The external formal records retain their names, roots, kinds and formal
  origins. They are not silently discarded.
- Explicit name, root and origin maps translate every local record's name,
  root, parent, kind, external flag and origin.
- The translated local records followed by the complete unchanged caller
  frame are exactly the observed expanded state.
- The recorded final body state is the last prefix.

The two external read formals can describe one physical caller root while their
local declaration identities remain distinct. A global injective renaming
would incorrectly prohibit this ordinary language feature.

## Returns and composition

`ReturnValid` binds a returned value to its exact declared parameter origin
and actual caller parent. It checks kind, mutable permission, direct-child or
forwarded-parameter shape, childlessness, a fresh caller result, and the full
result record.

A parameter forwarded directly by a v8 callee produces a fresh child at the
return boundary. The exporter retains the actual expander's explicit
`borrow.read` or `borrow.mut` event. A local direct child returned by the
callee retains its own declaration identity. These forms can occur together
in one multiple-return call.

`ReturnsValid` checks the actual normal finish: removing the returned values
leaves external formals only. The resulting caller inventory is the original
caller frame plus the exact returned resources. No temporary local capability
can disappear from the recorded body trace.

The ordinary caller summary and expanded body can insert returned capabilities
in different list orders. The certificate uses explicit `List.Perm` facts
and proved preservation of closure, uniqueness and compatibility. It does not
replace complete records with a set of names.

Sequential composition is exercised by `composed_shared.hepta`: the first
call returns two read loans; those distinct, same-root loans become the next
call's actual parameters; the second call returns their children; the caller
ends children before parents and eventually drops the owner.

## Current profile

The exporter explicitly admits:

- Primitive Core v8; two to four functions; one scalar public export.
- One block and normal return per function.
- One to eight calls in the entry to noncalling leaf functions. Every other
  function must actually be called.
- Scalar and borrowed-view callee interfaces, with at least one returned loan
  per callee.
- `const`, `int.add.wrap`, `int.sub.wrap`, `buffer.new`, `borrow.read`,
  `borrow.mut`, `loan.end`, `owner.drop`, `buffer.load`, `buffer.store`
  and `buffer.len`.
- At most 128 expanded operations, 128 global resource declaration identities,
  and 16 live capabilities.

An accepted program outside these restrictions is refused by this profile.
Owner or chain interfaces, recursion, nested callee calls, CFG edges, loops,
other opcodes and native checker selections are not silently projected away.
The production expansion must itself pass ordinary Core admission and the
independent ordered-trace check.

CFG and loop-back correspondence remain a separate profile described in
`HIA_ACTUAL_CFG_BORROW_TRACE.md`. This call profile does not yet compose the
two into a single looping interprocedural certificate.

## Retained programs

| Source | Calls | Original ops | Expanded ops | Returned loans | Normal VM observations |
| --- | ---: | ---: | ---: | ---: | --- |
| `aliased_shared_mixed.hepta` | 1 | 13 | 19 | 2 | Input 7 gives 14; 4 loans start and end |
| `composed_shared.hepta` | 2 | 16 | 28 | 4 | Input 7 gives 14; 7 loans start and end |
| `mutable_swapped.hepta` | 1 | 21 | 25 | 2 | Result 28; 5 loans start and end |

The first two also execute at inputs 0 and 253. The original and actual expanded
programs agree on the expected results and balanced resource counts in these
normal interpreter observations. These tests are distinct from the static
Lean theorem and do not prove heap execution for all inputs or failures.

Each concrete proof input prints the axiom dependencies of exactly eight final
theorems:

- `actual_call_world_prefix_safe`
- `actual_original_caller_prefix_safe`
- `actual_callee_prefix_safe`
- `actual_call_contexts_valid`
- `actual_call_returns_and_finishes_valid`
- `actual_call_declaration_ids_unique`
- `actual_call_access_exclusive`
- `actual_entry_resources_discharged`

The accepted standard logical dependencies are `propext`, `Quot.sound` and
`Classical.choice`. Missing or duplicate final theorem diagnostics,
`sorryAx`, additional axioms and kernel errors fail qualification.

## Qualification and source identity

Run the normal controls and pinned proof qualification in a clean checkout:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_capability_call_trace
python -B tools/qualify_hia_capability_call_trace.py \
  --lean "$HIA_PINNED_LEAN" \
  --expected-head "$HIA_EXPECTED_HEAD" \
  --output-directory "$HIA_CALL_PROOF_OUTPUT"
```

`HIA_EXPECTED_HEAD` is the full commit being reviewed. Both checkout checks
require the complete call qualifier source inventory to belong to that exact,
clean tree. Qualification binds all Core admission sources, the shared
production initializer, the leaf expander and its checker-identity closure, the
retained models, exporters, qualifier, toolchain lock, Lean binary, support
files and original inputs. Sources, toolchain support, proof input and original
Core bytes are checked again after replay.

The formal workflow retains the source, canonical and expanded Core, complete
checker trace, generated Lean, raw process output and report. Every claimed
property starts false and becomes true only after all requested cases pass.
A missing kernel or interrupted proof cannot leave a passing receipt.

`HiaCapabilityCalls` is included in the original complete-model inventory and
pinned by its reviewed source hash. The prior seven models and all their
theorems remain. The inventory now has eight models and 119 retained generic
theorems; the original changed-kind negative kernel control remains required.

## Exact boundary

Closure, unique declaration identity, compatibility, local access exclusion,
observed context projection and the recorded normal borrowed returns are
proved for these captured checker states. The implementation that obtains and
translates those states is source-bound and independently re-observed before
rendering, but is not itself universally verified.

Scalar arithmetic, concrete heap bytes, allocation success, initialization,
bounds, runtime traps, recursive stack behavior, loop iteration, termination,
native instructions, OS/ABI behavior and concurrency are not established by
this certificate. The leaf-expansion profile separately excludes VM fuel and
call-depth budget equivalence. The pinned Lean environment, trusted Python
process and host remain in the trusted computing base.

The resulting receipt grants no execution, loading, installation or adoption
authority.
