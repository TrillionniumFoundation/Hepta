# Actual CFG and loop-back borrow checker replay

The explicit `reference-core-cfg-borrow-trace-v1` profile extends concrete
checker correspondence to multiple blocks, branch joins and loop back edges.
It calls the production `verify_program`, replays every actual
`_BlockCheck.instruction` and `finish`, and records the result of every actual
`_BlockCheck.transfer`. The model proof consumes those retained states and
edges.

This profile remains a proof about the static checker graph. Branch values,
loop arithmetic, termination, runtime heap contents and machine execution are
separate subjects.

## Admitted source domain

The source must be explicit primitive v6 with one scalar-interface function,
2–8 reachable blocks, 1–128 instructions, no more than 64 block-scoped resource
names and 16 live capabilities. Resources are local buffers and their read or
mutable loans. The straight-line borrow profile's operations are supported,
plus `compare.lt` for a normal loop condition. Terminators are `jump`,
`branch` and scalar `ret`.

Calls, external/resource-bearing interfaces, chains, native helper selections
and unlisted operations are explicitly refused. Every local capability must
cross an edge or be discharged by a checked instruction. The recorded resource
order must also be preserved by the edge. An otherwise valid Core program
whose edge changes that list order is outside this version's proof profile;
it is not silently reordered or projected away.

## Implementation and model connection

The trace binds original source bytes and canonical accepted Core to all of
the following:

- Every block parameter state, instruction, before/after resource state and
  terminator.
- Every outgoing edge returned by the production CFG parser, with its complete
  actual `transfer` result.
- The finite numeric map from source resource names to target parameter names.
- Predecessor equality at joins and the already-recorded incoming state at
  revisited blocks.

Each original capability name is represented by a unique block-scoped numeric
identity. Roots and parents use the same map; kind, external status and origin
are preserved. All capabilities in this profile are local, so the model's
projection keeps every capability.

Lean's renaming model requires a total injective function on natural numbers,
whereas the actual checker produces a finite injective name map. The exporter
extends that concrete finite injection to a permutation: each open path is
closed into a cycle, cycles are expressed as swaps, and the kernel proves the
resulting total function injective. The kernel then checks that applying this
function to the complete source state gives the exact retained target state.
The swap lemmas are only supporting facts; every actual edge has its own
`Transfer` theorem.

The renderer re-captures the original accepted Core and requires the complete
trace to match before generating proof text. The original three capability
model files retain their exact reviewed blob identities.

## Final checked propositions

| Theorem | Claim |
| --- | --- |
| `actual_cfg_prefix_safe` | Every recorded block prefix is closed, has unique names, and satisfies capability compatibility. |
| `actual_cfg_edges_refine` | Every recorded actual CFG transfer is a step of the existing formal `Transfer` relation. |
| `actual_cfg_access_exclusive` | Distinct accessible views sharing a root cannot include a mutable view. |
| `actual_cfg_normal_returns_discharged` | Every recorded normal-return state has no remaining local capabilities. |

A spanning path from the real empty entry state supplies each block's initial
model trace. All remaining edges, including joins and back edges, are checked
independently against the already recorded target state. No edge is omitted
because its target was previously visited.

## Normal source examples

| Example | Blocks | Instructions | Edges | Purpose |
| --- | ---: | ---: | ---: | --- |
| `diamond_shared.core.json` | 4 | 10 | 4 | Two read loans follow both branches and rejoin with the same complete resource graph. |
| `loop_reborrow.core.json` | 4 | 18 | 4 | An owner and mutable loan cross a loop; each body creates two shared children, ends them, restores mutable access and returns to the original header resource state. |

The tests execute both diamond choices and loop counts 0, 1 and 3 using the
real Core interpreter. Both diamond paths return 0; each selected loop
invocation returns 7. Every run finishes with zero live owners, local loans
and bytes. These finite runs are separate evidence and do not prove arbitrary
iteration behavior or native refinement.

## Reproduce

From a clean checkout with the pinned Lean installation:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_capability_cfg_trace
python -B tools/qualify_hia_capability_cfg_trace.py \
  --expected-head "$(git rev-parse HEAD)" \
  --lean /absolute/path/to/lean-4.19.0-linux/bin/lean \
  --output-directory /absolute/path/to/new-cfg-borrow-evidence
```

An explicit `--core` input may be repeated up to sixteen times.
The ordinary formal workflow runs this gate after the straight-line borrow
gate and retains process output, sources, canonical Core, complete traces,
generated Lean, source identities, raw checkout identity and toolchain
identities. Only the exact four final theorem names and standard allowed
Lean axioms are accepted. Missing tools, unsupported inputs, omitted
theorems, a placeholder, a changed source/toolchain or a failed kernel process
leave a failed receipt.

## Remaining boundaries

This does not universally prove the Python checker or exporter. It establishes
a checked correspondence for the retained concrete static traces, under a
fresh trusted Python process and observed immutable source/toolchain files.
A hostile interpreter, filesystem, kernel or host is outside that observation.

Loop execution requires additional scalar control-flow semantics and a progress
or termination argument. Resource-bearing calls require callee contracts,
caller-frame correspondence and permitted alias relations. Heap bytes, bounds,
initialization, traps, final machine bytes, ABI behavior and concurrency are
not established by these static capability theorems. A saved report grants no
execution, installation or adoption authority.
