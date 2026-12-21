# Balanced callee branches in counted VM observations

The separate `reference-core-v8-balanced-branch-callee-counted-call-cfg-control-v1`
profile connects an ordinary accepted Core v8 program to finite proofs of its
original VM events. The published linear and nested profiles retain their
existing boundaries and qualification gates.

## Source boundary

The caller keeps the existing counted-loop shape. A callee has an acyclic CFG
with at most one Boolean branch. Every declared block and both original branch
arms must be reachable from the entry; block arguments retain their simultaneous
typed order. Calls form an acyclic graph and return declared borrowed views.
The original limits of four functions, eight blocks per selected function,
eight call sites and 128 source operations remain in effect.

Equal costs of the two callee arms are an additional qualification condition of
this profile. The ordinary checker still accepts well-typed unequal-cost
branches. The profile reports the function, block and each arm's computed cost
when it refuses such a program. The two-arm check includes all nested call,
entry, operation and terminator costs.

## Model and observed execution

`HiaBranchCalleeMeteredControl.Frame.branch` contains both original source arms.
`FrameRun.branchTrue` requires the observed condition to equal one;
`FrameRun.branchFalse` requires zero. Each constructor transfers the arguments
of its selected edge simultaneously from the post-operation environment and
charges one original terminator tick. Execution follows only that selected arm.
The unselected arm contributes to the source balance check and contributes no
execution ticks.

`Aligned` checks the balance predicate throughout the reflected program,
including unselected nested source arms. The generic `frame_ticks` and
`complete_ticks` theorems then retain the existing counted cost equation under
their explicit normal-execution and input-range premises.

The finite exporter consumes every original frame and event once. Its callee
proofs bind the observed guard, selected target, total environment transfer,
original return values, and call-entry/return ticks. The same-run physical Walk,
call contracts, memory occurrences and unique physical endpoints are required
alongside this scalar projection. Physical loan identity remains essential:
two loan parameters can have identical scalar projections while referring to
different live parent capabilities.

## Qualification obligations

The three fixtures cover shared and mutable returned loans through two call
levels. Each retains the four counts `0, 1, 3, 17`; counts three and seventeen
exercise both actual callee arms. One arm swaps the inner call's two loan
arguments and restores its declared outer return order. Every sample also
retains ordinary and observed one-tick-short refusal checks.

The new gate requires three complete four-sample proofs, all 228 axiom queries
per proof, and 34 concrete rejection controls. These include both guard values,
both wrong selected edges, an extra instruction in the unselected source arm,
an omitted branch tick, wrong edge transfers, and physical origin swaps at both
call levels on each actual arm. The rejection reports identify the original
changed declaration and its observed Lean error lines.

The original 900-second gate budget, shared 60-second deadline per complete
case, 2 MiB full-source limit and 1 MiB output limit remain. Common models are
cold-compiled by the fixed Lean toolchain within the same gate; every original
case declaration and axiom query remains mandatory. Additional positive
subsets used to localize negative controls do not establish completed-program
claims.

This selected profile and its finite witnesses leave general Python checker
and evaluator refinement, recursive callees, callee loops, unequal-cost branch
accounting, native ABI behavior and installation qualification open. A prepared
observation or generated source never sets `kernel_checked` or authorizes
execution. Qualification requires the original entry point against the actual
published Git head.
