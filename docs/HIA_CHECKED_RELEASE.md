# Bounded checked release acceptance

`hia-checked-release-v1` names the existing proof-and-load acceptance chain for
an explicitly installed checked execution owner. It is discovered through
the current twelve-tool interface and selected with an ordinary
`hepta.hia.agent.objective.v1` artifact. It adds no transport or tool argument.

## Discover and select

Read `hia_describe(section="manifest")`, then read the issued manifest with
`hia_read`. Its `resources.checked_release` describes availability and the exact
installed compiler, backend, execution and validation profiles. When an existing
checked scalar-call, selfhost scalar or borrowed-word execution owner is selected by the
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

## Explicit borrowed-word release

The default Worker and existing scalar profiles do not enable this execution
mode. Select one profile on the Worker command line with
`--borrowed-word-execution-profile`. Both `--borrowed-word-encoding-manifest`
and `--borrowed-word-encoding-manifest-sha256` are required. Use the manifest
and its independently recorded digest from the checked machine encoding build.
Do not select another operator, helper or ambient manifest.

| Execution profile | Native verification profile | Admitted ranges |
| --- | --- | --- |
| `borrowed-word-loaded-execution-v1` | `validation_borrowed_word` | One |
| `borrowed-ranges-loaded-execution-v1` | `validation_borrowed_ranges` | Two |

Use the selected Worker's `resources.examples` and freeze the exact example
Core as `baseline_program` with its workload.v2, export extent and checked
release objective. Import the same Core and request both `core_admission`
and `behavior_equivalence` against that actual baseline. Emit a canonical
shared artifact. Request `lowering_refinement` for the exact artifact and
build receipt using `resources.checked_release.native_validation_profile`
from the decoded release description. Evaluate with the original receipts,
then submit that same receipt list and evaluation to conditional adoption.

This execution subset requires one primitive v9 function, one explicit foreign
export, a word access, a packed u32 result and only u64 or usize scalar arguments.
Only identical frozen Core and returning cases are eligible. Three ranges remain
available for independent artifact validation outside this execution subset.
The multi-range model retains its full overlap rules. Execution uses separate
owned snapshots for every range, with no external pointer input. A future call
whose reference outcome traps is refused before candidate loading.

Each native child independently checks the supplied object and final ELF
before loading and repeats the five obligations before and after invocation.
Both live observations bind the sealed image, resolved entry and complete RX
segment. The full RAX, final caller bytes and post-exit snapshots must agree
with the VM. Every future leased call repeats these checks under its existing
budget. A timeout or incomplete result grants no release authority.

Run `tools/qualify_hia_agent_borrowed_execution.py` from a clean checkout with
the three Worker options above, `--expected-head` set to the full checkout
commit, and `--output` naming a fresh private directory. The gate retains Worker
requests and responses, tests omission of native proof, exact replay,
conditional adoption, rollback with a live lease, recovery, fresh execution
and release. This local Worker gate makes no claim about Rust MCP or SSH.
