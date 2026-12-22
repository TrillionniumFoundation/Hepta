# Bounded checked release acceptance

`hia-checked-release-v1` names the existing proof-and-load acceptance chain for
an explicitly installed checked scalar execution owner. It is discovered through
the current twelve-tool interface and selected with an ordinary
`hepta.hia.agent.objective.v1` artifact. It adds no transport or tool argument.

## Discover and select

Read `hia_describe(section="manifest")`, then read the issued manifest with
`hia_read`. Its `resources.checked_release` describes availability and the exact
installed compiler, backend, execution and validation profiles. When an existing
checked scalar-call or selfhost scalar execution owner is selected by the
operator, `resources.checked_release_objective` is the immutable objective
artifact to pass directly to `hia_context.objective`.

The context manifest records `acceptance_profile`, equal to the manifest's
`profiles.checked_release`. A custom objective can select the same requirements
while retaining its own metric and cost policy. The required claims are:

1. `core_admission` for the actual candidate Core.
2. `behavior_equivalence` against the actual evaluation baseline, including an
   unchanged program's reflexive relation.
3. `lowering_refinement` for the exact final candidate artifact and its build
   receipt, using the installed independent machine checker.

Conditional preservation of a machine plan does not satisfy the third claim.
Evaluation independently rechecks both exact images and observes their loaded
RX bytes before and after the original calls. Adoption consumes the original
query, process and load observations before changing a slot. Subsequent leased
calls repeat their own proof and loading checks.

Missing, unknown, unsupported, refuted, stale or mismatched evidence cannot
satisfy a required claim. An objective cannot activate a compiler backend,
execution owner or previously unavailable target. Object-only development
profiles continue to reject evaluation, adoption and target execution.

## Qualification

The native CI gate runs `tests.test_hia_agent_checked_release`. It exercises
actual independent proofs and native evaluation, and removes each required
claim, proof query, process observation and before/after loaded-byte observation
through the real tool entry points. A candidate that differs outside its sample
workload is rejected by the baseline-equivalence requirement even when its
machine refinement is proved.

The Runtime scalar-call MCP observer adds a separate discovery and context
selection scene while retaining its original repeated-call and depth-four
execution scenes. Local Worker tests and a changed workflow are not evidence of
a completed Rust MCP/SSH run; that run must retain its own exact source pair and
original responses.

## Scope

Acceptance applies to the finite domain of the installed execution and
validation profiles. The independent checker, loader, operating system and
hardware remain explicit assumptions. This profile establishes neither
whole-language soundness nor absolute safety, and makes no claim of universal
performance superiority over another language.
