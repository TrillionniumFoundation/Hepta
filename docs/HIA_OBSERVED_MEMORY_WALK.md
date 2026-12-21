# Memory-event physical prefixes

`formal/selected/HiaObservedMemoryWalk.lean` adds explicit physical-prefix obligations to the selected memory-event model.

`PhysicalAnchored initial actions occurrence` requires a physical `Walk` from the same initial state through `actions.take occurrence.effect` to the occurrence's before-state, and through `actions.take (occurrence.effect + 1)` to its after-state. Together with `Occurrence.Valid`, this records both the selected action's operands and its exact ordinal in the ordered physical action list.

`anchored_of_coupled` derives the after-prefix from an existing before-prefix and the checked memory step. `AllAnchored` composes these obligations without dropping occurrence order. `every_memory_event_anchored` combines the original exact event coverage, per-event coupling and these physical prefixes. Before/after safety follows from the same initial physical safety premise.

`prefix_of_next_take` permits a descending sequence of named equalities for the existing snoc action lists: a checked next prefix and the current prefix length determine the current exact prefix. This supports linear proof construction instead of repeatedly reducing the full preceding action history.

## Recorded validation

The final model was checked by the repository-pinned Lean 4.19.0 binary (SHA256 `92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023`). Its exact source SHA256 is `711715fcc0bfb322f04855d3b82ef8c87684db113285f03faa786ba4d3c1c065`. All nine existing dependency modules were rebuilt from their exact sources with that kernel. The final module passed in 19.578 seconds and all eleven theorem axiom reports passed in 24.083 seconds, each under the existing 60-second bound. Reported dependencies are only `propext` and `Quot.sound`; no `sorryAx` or additional axiom was introduced.

The initial combined dependency/model check timed out at 60 seconds; the first separate model check found the reserved identifier `prefix`, which was corrected. These attempts do not count as passes.

## Integration state

The finite exporter now supplies the exact original `walk_i` and a named equality from the same final action list to that prefix for every memory occurrence. Length equalities and descending take equalities are shared across the sample. `AllAnchored` is included in the finite `Complete`/`Walk` conclusion, and a new refusal control substitutes the next physical Walk prefix while retaining the original occurrence and action list. All original cases and refusal controls remain mandatory.

The endpoint extension applies `HiaObservedMemoryEndpoints.endpoint_uniqueness_from_safe_initial` to the same original initial-safety and `AllAnchored` witnesses. Every listed occurrence retains its two existing prefix walks and has the only possible before/after endpoints under the selected physical relation. This is a new aggregate over the same list; the original event coverage, coupling and `Complete`/`Walk` theorem remain unchanged.

The preceding R6 development qualification completed all three cases, twelve original samples and 25 mandatory refusals in 270.193 seconds. Each complete case retained all 120 original queries and shared one original 60-second deadline across its declaration modules and final audit. The endpoint extension requires its own complete run with all 120 queries plus 15 new queries; an earlier result cannot qualify changed source. The exact-head CI gate remains separate. These models do not prove general evaluator, checker, ABI, or machine-code refinement and grant no execution authority.
