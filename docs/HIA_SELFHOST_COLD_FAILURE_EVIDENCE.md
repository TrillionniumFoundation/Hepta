# Cold qualification failure observations

The source-only cold qualification retains its existing **180 second** limit,
**3 second** cleanup limit, pass conditions, source checks, fresh processes and
complete qualification inventory. This diagnostic change does not run or accept
additional machine code. It does not turn a timeout into a pass.

`tests.test_hia_selfhost_contract.SelfhostColdReplayTests` uses a temporary output
directory. Previously, its failure assertion kept only a 4,096-byte tail of the
phase index plus the completion count. The directory was then deleted. That was
insufficient to recover which workers had completed, their recorded elapsed
times, or whether a finished worker was still awaiting evidence sealing.

`tools.hia_selfhost_failure_evidence` now captures the existing records before
that temporary directory closes. It first requires all of the original owner's
cleanup conditions: `complete`, `observed_echild` and `leader_reaped` are true,
with no remaining direct children and no cleanup errors. Otherwise it reads no
child artifact and creates no destination. A successful cold result keeps the
previous fast path and produces no failure capture.

## Explicit persistent destination

For a future requested cold test, select an absolute, nonexistent directory whose
parent already exists, outside the test's temporary output directory:

```sh
HIA_SELFHOST_COLD_FAILURE_EVIDENCE=/absolute/audit/cold-failure-r1 \
  python -B -m unittest -v \
  tests.test_hia_selfhost_contract.SelfhostColdReplayTests
```

On failure, the helper creates `SUMMARY.json` and `artifacts/` there. It refuses
to overwrite an existing destination. An output error remains a diagnostic
error attached to the original failure; it cannot change the failed outcome.
An incomplete write is left visible for investigation and is not silently
replaced by a retry.

Without this variable, the assertion includes the full bounded phase-index
document, compact worker/reference/generation observations, artifact sizes and
hashes, and bounded stdout/stderr tails. The test's temporary raw files still
disappear, so durable raw bytes require the explicit destination.

## Exact limits and meaning

| Record | Capture bound | Recorded meaning |
| --- | ---: | --- |
| Existing phase-index JSON | 65,536 bytes | Complete document only when all bytes fit and parse; existing pending/completed states remain unchanged |
| Each phase request and process receipt | 65,536 bytes each | Existing request presence and recorded worker start, completion, elapsed and archive-completion times |
| Existing B0/B1/B2/B3/M1/M2/M3 receipts | 1 MiB each | Existing source/artifact identity and available elapsed values, captured before reference payloads |
| Existing reference workers | 4 MiB each | Existing source identity, reference digest and available elapsed values |
| Original outer result, owner receipt/request and cold request | 1 MiB each | Original failed result, cleanup evidence and request/source identity |
| stdout/stderr | Last 4,096 bytes each | A declared slice when the file is larger |
| All captured source bytes | 24 MiB total | Charged before each read, including a read later rejected as changed |
| Persisted summary | 1 MiB | Larger summaries fail retention explicitly without changing qualification |
| Candidate filenames | 107 in the fixed current inventory | No recursive directory scan or report-selected file paths |

The phase index is captured first. Small seed/generation identities precede
reference payloads, so a large reference cannot consume their remaining budget.
The retained passing `fb81`/`bf5409` pair
([run 50052040842](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50052040842),
artifact `17122056526`) contains 17 reference worker records
totalling 15,983,197 bytes; the largest is 3,398,865 bytes. The separate 4 MiB
reference and 24 MiB aggregate diagnostic bounds accommodate that actual
inventory. This is a capture budget, not a change to the 180/3-second cold limits
or any native execution budget. Every candidate filename comes from the closed
qualification inventory; paths supplied inside a child report are never opened.
Each ordinary file is held while reading, with owner, type, link count and
metadata checked before and after. Symlinks and FIFOs are rejected. A truncated
capture has a slice offset and a **captured-slice** hash; it has no invented
full-file hash and is not parsed as a complete result. Missing or malformed
records remain missing or malformed. Reference workers do not currently persist
their parent process's start/completion anchors separately; this helper cannot
recover timestamps that were never written.

The copied files are diagnosis, not execution or adoption authority. Their new
inodes do not preserve the original physical storage custody. This change also
does not reconstruct historical raw files that were already deleted, explain
the cause of an earlier timeout, or establish a new full cold pass.

## Local verification without cold execution

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_failure_evidence
python -B tools/generate_hia_selfhost_contract.py --check
```

The synthetic suite verifies temporary-directory survival, actual unchanged
phase states and timing fields, no reads before ECHILD/cleanup, successful-result
behavior, refusal to overwrite, exact and exceeded size boundaries, aggregate
capture limits, explicit log slices, malformed/missing records, fixed path
selection, and symlink/FIFO refusal. It invokes no HIA artifact, compiler,
solver, or full cold qualification. The ordinary source CI gate includes it.

## Preserve keyword references while removing duplicate admission

The keyword reference fixture keeps only immutable assembly source text for its
batch wrappers. Each invocation parses a fresh construction document and passes
it to the unchanged public Core VM, which performs its complete verification
before execution. The existing `_execute_reference_assembly` path preserves the
public assembler's syntax/Core refusal on invalid input and the VM's original
entry/runtime refusal on valid Core. No verified program or admission result is
reused between invocations.

The full independent payload captured at
`60fa2402cde1de0e086be68bc691d043c96ac1b3` has SHA-256
`3eee4fd7d718d6cb9cd057c578f0870ec49889812c5dc703bacd3d8bafb12fc4`.
The existing keyword test checks that complete payload, including all 630 input
cases, 40 scalar batches, 22 native banks, original source bytes, canonical
program hashes, results, steps and resource observations. It also observes a
fresh public VM admission for every batch, long input and native bank. The
separate fixture-boundary tests preserve the original traps and refusal order.

This change removes repeated fixture verification before VM verification. The
full cold inventory, two reference workers, 180-second deadline and native
qualification remain required. A matching reference payload alone does not
qualify a cold replay or authorize the use of a partially generated compiler.

## Exact fresh source inventory traversal cost

The exact #1466 physical AI MAX cold evidence (#1471) failed at the fixed
qualification deadline. All 38 actual individual worker reports existed
with PASS, but the parent had admitted 36: the two explicit-trap archive
seals were incomplete. The final nested qualification report was absent.
This remains a failure, not an earlier qualified result. The separate
#1473 candidate retained every worker/archive control while accelerating
selected independent top-level fresh native observations.

Repeated source snapshot operations are also part of that original gate.
The finite traversal optimization records lexical POSIX-relative source
names while performing the same actual directory enumeration. It avoids
recreating a pathlib object and calling relative_to for every matched
entry. The two fixed single-name POSIX glob patterns use exact suffix
comparison; all other patterns/platforms retain Path.match and the
original path conversion. Matching symlink leaves and matching directory
names retain the original selection; directory symlinks are not traversed.
All recursive entry classifications and directory scan errors still
propagate. No file bytes, independent metadata observations, source
members, immutable source snapshots or archive checks are skipped or
cached, and the original deadlines remain unchanged.

In a local paired disposable benchmark, the literal prior #1473 traversal
functions were independently executed against the exact same current
source/contract bytes. The actual implemented path traversal returned the
same 2205 ordered member names; each complete snapshot returned identical
raw source hashes, generated contract and independently observed metadata.
Measured median over 50 paired path inventories: 88.061 to 4.172 ms
(50/50 faster). Over 24 paired metadata observations: 119.818 to 28.146 ms
(24/24 faster). Over 24 paired full validated snapshots: 441.458 to
167.237 ms (24/24 faster, paired median gain 274.746 ms), total observed
11.867 to 4.401 seconds. These are local paired source operations, not
a new physical cold pass or a general performance guarantee.

The full original source validation tests (including error propagation,
immutable snapshot mutation, changed source contract and path set refusal,
matching leaf links and directory behavior) remain required. A fresh exact
source cold qualification is still required on the resulting source tree.
