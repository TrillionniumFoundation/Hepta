# Selected physical heap models in CI

The selected heap-model job connects the checked physical prefix and
determinism models to a reproducible, exact-head CI gate. The existing formal
job and its finite observation gates retain all original steps and limits.

`tools/qualify_hia_selected_heap_models.py` replays twelve reviewed source
models and all 195 declared theorems. The dependency closure includes capability
renaming, lifecycle, borrowing, calls, call/CFG composition, physical resource
heaps, counted loop/control bindings, memory-event coupling, physical prefixes
endpoint determinism and whole-list endpoint uniqueness. Every input has an explicit reviewed SHA256.

The runner expands those exact sources into one Lean file with only the pinned
standard `Lean.Elab.Tactic.Omega` import. No project `.olean` cache enters this
replay. The pinned Lean executable and standard-library support files are
hashed before and after the run. The checkout must match the exact event head,
including every tracked Git blob and executable mode; a same-tree synthetic
merge does not substitute for that commit.

The positive run prints and validates the axiom dependencies of every theorem.
Only the existing standard axiom allowlist is admitted. Missing, duplicate or
placeholder-bearing positive results fail. Three separate semantic controls remove the suspended-parent access guard,
shift the before-state prefix by one action, and shift the unique before-endpoint
claim forward by one action. Each must reach the kernel, fail, and invalidate
its designated theorem while preserving the complete 195-theorem output inventory.

Each kernel invocation retains the original 60-second timeout and 1-MiB output
limit. Generated source is bounded at 2 MiB. The separate CI job has the same
15-minute bound as the original formal job. It uploads positive and negative
evidence even when qualification fails.

An exclusively created output directory receives a rejected-by-default report
before preflight checks. A missing checker, changed model or wrong checkout is
therefore retained as a concrete refusal. Kernel timeouts retain bounded partial
stdout/stderr and remain failures with no exit-code success inference; combined
partial-output retention cannot exceed the original 1-MiB limit.

This establishes fresh kernel replay of this selected abstract-model closure.
The original three-case/twelve-sample observation gate, the general Python
checker-to-model correspondence and machine/hardware refinement keep their
own acceptance criteria. The new report explicitly records those scopes as
unqualified; it does not grant execution or deployment authority.
