# Maintenance assessment reconstruction

Status: source and pure controls prepared for independent review. No original
maintenance study is qualified, frozen or reported as complete by this change.

## New implementation and preserved history

This is a new implementation reconstructed from the published
`cbd37fb1e55ef567304731ad6efbe789a7e0bdda` reader, runner and judge interfaces.
It is not a recovery of the two lost local files whose SHA-256 values were
`02973a3786273a275e83e858bec6bd93c06a48609a2690be4029bb80b0e6ac29`
and `d17dd8062f48836538b0dd47926fab9f504be9361e02491c0e2bb030039a8462`.
Their historical 98-test result does not validate this new implementation.

The final source in this checkpoint is 96,569 bytes, SHA-256
`f85f18103f090f6a1c81275f8664c3cc51c774d7a7234057a2b8d37e3d6bb6c8`,
Git blob `0f71e47359ac7cc490f827ac0f523dec3152b80a`. The test file is
58,958 bytes, SHA-256
`9e6df51d1f3f4e4e42e9c5ca2637bb9d69f90daa4cdf5cc2d702be1b8c0c2126`,
Git blob `dba463abbe03bb67a73f7253d4bfdb31211dca35`. Both Git blobs were
fetched in full and compared with the exact authored text.

The earlier new candidate `eabeb5012a0ab6047330b14724d7d8781f9cc6ec`
remains available as an immutable intermediate. Its 76-test result preceded
the observer-window and missing-request controls described below. It is not
the final source.

## Interfaces and authority

`assess_task(capability)` accepts only the exact live `TerminalAuditReadback`
type and returns a `TaskAssessment`. The assessment exposes `binding`,
`documents`, `result`, `costs`, `check_files()` and the judge authentication
callback. A serialized dictionary, a subclass with the same name, and the
separate `TaskCostReadback` type do not grant private assessment authority.

Conversion reads the original complete registration, four original submitted
arms, four registered builds, six check families, original native observations,
transition receipts, provider usage, owner receipts and source inventory. It
does not create replacement images. The original retain and candidate.1/2/3
domain, actual ABBA calls, raw native input/output, original adoption/replay/
rollback chain, and three actual learner loaded observations must join.
Missing evidence produces an UNSETTLED assessment.

The callback performs the conversion again before creating the judge's
`ReadbackAuthentication`. It compares the exact registration bytes, evidence
bytes, receipt inventory and verifier source against the judge request and the
first conversion. JSON success flags do not substitute for those reads.
Physical or source failures are sticky. The existing judge is unchanged.

Support files that the original reader did not directly capture are admitted
only through the complete, captured support manifest and its fixed package
inventory. Their original physical identities and full bytes are read again
under the original read-only observer deadline. These reads are measured.
The code cannot turn an arbitrary bridge dictionary into a new reference.
The new assessment source itself must be included in the frozen study source
inventory before a future actual assessment can authenticate.

Pure helpers for projection, counters, interval arithmetic and merging do not
authenticate their arguments. Unit fixtures using these helpers are neutral
data. Mocked aggregate routing is explicitly marked and returns no private
or complete-study authority.

## Cost accounting boundary

`aggregate_study(plan_raw, *, plan_sha256, assessments=(), cost_readbacks=())`
keeps the original 40-cell denominator: two calibration tasks and eight
held-out tasks, each with all four arms. It reports calibration-inclusive and
held-out-only scopes separately; those alternative scopes must not be added.
Failed, unknown, missing and unjoinable records remain in the denominator.

The cost-only path accepts exact live `TaskCostReadback` objects. A task with
three closed arms and a fourth unknown arm retains the three closed costs and
the fourth arm's actual settled prefix. Original plan, cell ID and owner
request SHA identify a merge. Missing request SHA is never filled in. When
identity or immutable receipt contents conflict, the full competing rows are
retained under `unjoined_originals` and task-level conflict inventories. That
arm remains UNSETTLED, while unrelated known arms remain available. A later
record cannot silently resolve the conflict by overwriting an earlier one.
The strict pure merge mode still raises on a conflict.

Only complete settled provider turns contribute known tokens. All five
original counters are retained, and the shared judge's `model_usage_tokens`
computes the charge as input plus output. Cache and reasoning details are
already included in their parent counters. An attempted turn with ambiguous
all-zero terminal usage remains unknown. An empty, closed inventory with no
attempt can be zero. Growing stream snapshots remain captured prefixes;
they do not acquire EOF or usage-settlement authority.

Every task's shared audit cost is allocated equally to all four planned arms,
including an arm whose own records cannot yet be joined. Shared preparation
is retained and quartered once in each alternative reporting scope. Reported
runner costs, phase costs, native reconciliation, publisher prefixes,
preparation, and read-only observation records remain inspectable separately.
Reported component sums are not labeled a complete economic total.

Observed wall coverage uses actual monotonic start and end samples, grouped by
the original host and boot. Nested owner, audit, publisher, physical-read,
conversion and authentication spans form a union rather than an additive sum.
A shared-only interval allocates one quarter to each arm. An interval already
covered by the same original learner owner is not charged again as shared
work. Conflicting overlapping learner owners or changed interval endpoints
remain unresolved with their original records retained.

The caller-declared read-only `origin_ns` is a limit boundary, not a measured
start. Only recorded read operations and internally sampled assessment spans
enter observed coverage. The interval before the first actual operation,
unrecorded caller work between operations, aggregation work outside those
samples, and the final serialization/terminal tail are not invented or set to
zero. Failed sampled operations still consumed time and are retained.

This module does not yet accept or join the separately implemented direct-child
caller terminal capability to a complete study coverage inventory. Its whole
economic status therefore remains UNSETTLED. Complete wall cost, billed money
and CPU cost remain null. A deadline or a `/proc` absence observation never
supplies a precise original exit endpoint. A direct caller exit also does not
replace the original descendant cleanup/ECHILD contract.

The original 180-second work plus 3-second cleanup, 32,768-token, three-turn,
10-second cumulative native, 512-MiB native and 192-MCP limits are unchanged.
No additional model turn, replacement task key or renewed business allowance
is introduced. The existing four-block ABBA requirement and strict plus/minus
one-millisecond decision boundaries remain in the unchanged pure judge.

## SafeCore scope retained

Original validation claims, source statements and unproved obligations are
read and retained. They do not become a complete hardware or whole-language
proof. The five original scope boundaries are:

| Original obligation | Status retained |
| --- | --- |
| Complete x86 hardware refinement | Unproved |
| Whole HIA language refinement | Unproved |
| Foreign pointer provenance and liveness | Assumed |
| Concurrency, signals, faults and side channels | Unproved |
| Execution authorization | Not granted |

The observer does not authorize future execution. A generic `KnownRejection`
does not certify refusal. The currently implemented refusal projection
requires an actual completed u32 semantic counterexample in the original
physical evidence. A malformed ABI or a generic ABI checking failure remains
unknown; this module does not invent a typed ABI counterexample from it.

## Actual verification and limitations

The final complete pure-control run passed all 84 tests in 0.031 seconds
(outer process interval 306,993,904 ns). All 23 checked files were byte-stable
before and after: the 21 imported published dependencies and the two new
files. The 21 dependency Git blob and SHA-256 pins matched the captured
baseline inventory. The complete stdout, stderr, command and pins are in
`ASSESSMENT-CONTROL-EVIDENCE.json`.

The controls cover actual-file custody for neutral support components,
projection of complete native pump bytes, native NULL versus caller tie
policy, typed semantic refusal, original owner endpoints, recovery ordering
and receipt joins, unknown usage and growing snapshots, fixed denominators,
same-original merge rules, sampled interval unions, and authentication
rejection boundaries. The tests do not create a successful ParentAdmission,
run a provider, execute a candidate image or authenticate a complete original
TerminalAuditReadback.

The evidence preserves the following actual first failures and subsequent
verification; none was overwritten by a later passing output:

1. The known-phase prefix could exceed a claimed terminal inventory. The
   original one-test control failed; the added coverage check passed in the
   subsequent 75-test run and the final 84-test run.
2. A declared observer origin and gaps were counted as observed work: the
   original control measured 110 instead of the actual 20 units. At the same
   time a missing request identity caused the aggregate to throw and lose
   other known arms. The exact two controls first produced one failure and
   one error, then both passed after the narrow changes.
3. Reversing the merge order could reinstate an already-conflicted interval.
   The first extended seven-test run produced six passes and one failure.
   The sticky conflict correction is covered by the final 84-test run.

Earlier 17-, 53-, 74-, 75- and 76-test stage records are preserved with their
own source pins. An intermediate authoring write ran out of workspace space;
its incomplete 77,824-byte prefix and error metadata are preserved as an
incomplete artifact, not as a complete module or a successful test result.

There is still no successful actual whole `TerminalAuditReadback` fixture for
this reconstructed converter, no qualified parent and no actual private
maintenance study. A historical loaded-native component report could not be
found in the retained workspace during the limited read-only search; it was
not guessed, recreated or rerun. Source/schema review and these pure controls
are the current evidence boundary. Whole-path physical integration and the
external caller cost join remain open obligations.
