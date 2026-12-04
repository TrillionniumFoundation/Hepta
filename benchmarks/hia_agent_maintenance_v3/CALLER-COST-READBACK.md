# Joining original caller terminals to maintenance costs

Status: implementation and narrow pure controls prepared for independent review.
This change extends observed cost coverage. It does not qualify a parent,
authenticate a private study result or settle whole-study economic cost.

## Source and actual verification

The base is published commit
ed7c814f4febfee4567248d16e8a74f80ca3d2d9. Its four assessment artifacts, the
130b9 caller primitive and all imported dependencies remain unchanged.

The new module is tools/hia_maintenance_caller_costs.py:

- 35,184 bytes.
- SHA-256: 203d7a4cf1929156e3246aef0c29751e8e02e06d7be1ff86d47ec3e62a04d07c.
- Git blob: 65ed70ad09b80aec4d98b817376113199c57e685.

The new tests are tests/test_hia_maintenance_caller_costs.py:

- 20,217 bytes.
- SHA-256: 6b96c0bb8e63b2f60f2aa1a4198ff018fa384cd68eea522bd0457a543e998dd6.
- Git blob: 7a8dc89484899e274935fd637c3d447b40f12634.

Both full Git blobs were fetched and compared before execution. A private
desktop namespace received the exact bytes, checked every Git blob identity,
and later returned the complete source text unchanged.

The first actual control run passed all 20 tests in 0.040 seconds. The outer
process interval was 1,436,244,080 ns. All 27 source files were identical before
and after. Durable job 1a2407caecc-e37d-8da7 reported exit 0, no timeout,
confirmed terminal publication and complete stdout/stderr EOF. The complete
original control record is 14,842 bytes, SHA-256
122c058a392b01fc9f412f72ac489aae0f93104f1a565ef1441dd39b364af574.

Only the new pure controls ran. The earlier 84-test assessment and 18-test
caller suites were not rerun or combined into a new larger passing claim.
No fixture child process, candidate image, provider or private maintenance
task was executed. There is no positive actual whole-capability join fixture.

## Interface

read_caller_cost(measurement, target, *, expected_request_sha256, role,
arm=None, observer_interval) returns a live CallerCostReadback.

- measurement must be the exact original TerminalCallerMeasurement object,
  still in its original observing process.
- target must be an actual TaskAssessment, TaskCostReadback or
  TerminalAuditReadback. A TaskAssessment supplies its original underlying
  terminal readback; no new private judging occurs.
- role is learner, audit or publisher. A learner also names its original arm.
- expected_request_sha256 identifies the original measurement request.
- observer_interval is a bounded, already selected read-only observation
  window. Existing target capabilities retain their own deadline checks.

CallerCostReadback exposes binding, document, costs and check_files().
Rechecking reads the same original evidence again and fails stickily when
its identity, bytes, host/boot or source changes. It never starts another
caller, polls an arbitrary PID, replays a task or mints ReadbackAuthentication.

aggregate_with_callers(plan_raw, *, plan_sha256, assessments=(),
cost_readbacks=(), caller_readbacks=()) calls the unchanged assessment
aggregator, then extends its observed interval unions. A joined capability's
actual target must also be in that same aggregate inventory. This prevents a
caller observation from introducing another task or a replacement plan.

The internal projection and arithmetic helpers are pure data functions.
Their dictionary outputs confer no physical, private or cleanup authority.
The tests call them with explicitly neutral data and use explicitly mocked
cost-only routing where needed. The public live readers retain exact type,
source and full-byte gates.

## Original evidence that must agree

The join reads all original measurement REQUEST, LAUNCH and TERMINAL bytes,
the complete plan, captured caller source, executable, stdout/stderr, and all
present declared outputs through the live measurement capability. The terminal
file must equal the capability's original measured document.

The two waits must name the same original direct child. waitid status,
waitpid status and return code must agree. The interval ends at the actual
waitpid observation, after the original child's final serialization and exit.
It is an observation endpoint, not a guessed exact kernel exit instant.
A failed or signalled caller still consumed this observed interval.

The task's original launcher must match pid, ppid and start_ticks, not just
a numeric PID. Its creation, original owner request start and any completely
observed original cleanup must fit inside the measured caller interval. The
task and caller must use the same exact plan reference and bytes, original
study inventory, monotonic host identity and boot identity.

Only existing isolated, frozen CLI entry points are recognized: the learner
runner and audit runner launch/publish modes. The original argv must retain
the selected plan, cell/task ID and, for publication, original audit launch
SHA. Arbitrary inline code or a substituted script does not gain a join.

The new join module, the original caller primitive, and the captured CLI
source must belong to the complete frozen study inventory, execute from its
exact paths and match its full source pins. The existing assessment source
gate and target capability rechecks continue to validate the other original
source, parent and support dependencies. Before any future actual use, the
new module must therefore be included in the original study source freeze.

## Endpoints the current interfaces can close

| Component | Required original association | What becomes known |
| --- | --- | --- |
| Learner launcher | Original immutable LAUNCH, cell/arm, exact launcher identity, plan/source and live caller request | Measured caller start through actual terminal wait, including final serialization |
| Unknown learner prefix | The same immutable LAUNCH and actual direct-caller identity | Caller interval only; missing owner request, usage or effects stay unknown |
| Audit launcher | Original audit LAUNCH and runner originals, including its independent owner request/receipt | The audit caller's actual terminal endpoint |
| Publisher launcher | Original preparation/terminal chain, publisher owner, exact launcher identity and original audit launch | The publisher caller endpoint if a legitimate actual measurement capability exists |
| Post-terminal measurement work | Internally sampled original prefix and same-ID read operations | Observed measurement work, without a fabricated final tail |
| Join/readback work | Internal start/end samples around the actual complete read | Observed read-only work, including failed sampled attempts |

For a learner with no verified original owner request, the cell's request
field remains absent. The separately authenticated measurement request may
identify that observed caller interval for allocation; the report explicitly
marks this distinction. It does not replace the cell key or assert an owner
request that was never observed.

## Descendant cleanup remains separate

A direct child's wait and both pipe EOFs do not establish descendant cleanup.
The original ECHILD owner contract is separately reread and checked using the
unchanged runner complete_owner logic, or the fixed-deadline publication
owner contract. The original cleanup receipt and request must still match
the actual task capability.

The report distinguishes original_descendant_owner_closed from the direct
caller terminal observation. A closed original owner can satisfy that
specific cleanup obligation; an unknown owner remains unknown even after
the launcher exits. No caller observation extends 180 seconds of work plus
3 seconds of cleanup, 32,768 tokens, three turns, 10 seconds/512 MiB of native
work, or 192 MCP calls.

## Cost allocation and remaining coverage

The direct caller interval includes the measurement request's actual
preparation before spawn and ends at the actual waitpid observation. Its
allocation follows the original component: the learner arm for a learner
caller, or shared task cost for an audit/publication caller.

Post-caller measurement prefixes and later read-only observation spans are
retained separately as task-shared costs. All intervals join the original
same-host/boot union. Nested owner work, caller work and observer operations
are charged once. Shared-only coverage is divided by four. Repeated
observations of the same episode do not double count.

The original 40 cells, alternative calibration-inclusive/heldout-only scopes,
original model usage and failed/unknown/unjoined records remain unchanged.
A conflicting target join for the same measured request preserves both full
rows and admits neither as a resolved caller endpoint. Changed interval
endpoints likewise remain in an unjoined inventory instead of latest-wins.

Only the particular original caller-tail obligation is removed when its
actual endpoint joins. The following remain open:

1. The shared-preparation ledger records measured wall and usage, but does
   not provide the independently reconciled host/boot/start/end coverage
   needed to union every original preparation receipt.
2. The external caller that performs read_audit/assessment still lacks an
   existing original launcher/process association in those result interfaces.
   This module does not invent one from its serialized result.
3. There is no actual complete whole-study coverage inventory joining all
   40 original cells, preparation, audit, publisher and observer work.
4. The measurement primitive and this join have final serialization/return
   tails beyond their last internally sampled operations. They are explicit
   unknowns, not zero, and are not addressed by recursively wrapping observers.
5. The original caller primitive fixes stdin to DEVNULL. It cannot directly
   supply successful private input to the publisher CLI. This module reads
   existing actual capabilities only and does not add an input channel or
   permission to publish. A successful publisher whole-path remains untested
   and is not currently furnished by this primitive/CLI combination.

The economic status therefore remains UNSETTLED. Complete economic wall,
billed money and CPU cost stay null, and whole_study_qualified stays false.
A declared deadline, allowed budget or /proc absence never fills an endpoint.

## Reproducibility and execution history

The original source base, all 27 before/after pins, complete first control
stdout/stderr and original runtime receipts are in
CALLER-COST-CONTROL-EVIDENCE.json. Exact source-preparation and control
requests were saved before dispatch, with stable request keys, and their full
Git blobs were read back. Source preparation used separate create-only
operations; the control job was not replayed.

One preparation invocation was explicitly rejected before job creation
because python3 was not an absolute executable path. The corrected request
used /usr/bin/python3 with the same operation key; the rejected original and
corrected complete request are retained. This was not an uncertain business
request or a replacement study attempt.

The transient executor lost an earlier unpersisted 35,315-byte draft after
its AST check, before any control run. Only its observed pin remains:
3c8cee8b53c348bc4a4f27179f78aa06ec0afdbff3acdf3296d34d43b4d3453c.
The current complete 35,184-byte module has a new revision and new hash; it
is not represented as recovery of that draft. The published ed7c artifacts
were restored from their complete Git blobs and remained unchanged.
