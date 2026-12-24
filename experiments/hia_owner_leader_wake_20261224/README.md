# Optional leader readiness wake: scoped correctness, mixed end-to-end result
Exact #1888 original owner source SHA415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea.
Candidate SHA4b26a7d10a34f242e9287732714d88ba4c6675e6708d2133e9051e54817278d0.
Original production source remains unchanged. The candidate only replaces
the finite ≤10ms leader sleep with optional pidfd/select readiness as a
wake hint. No readiness status/exit/reap authority. Unsupported optional
notification uses the original sleep or its remaining duration. A ready
hint is consumed once; existing waitid(WNOWAIT) remains the only terminal
observation. Existing observe→monotonic deadline→terminal decision order
is identical, as are all subreaper/PID identity, child enumeration,
signal/PGID, cleanup/ECHILD, original exception, event overflow, launch-file
durability and fixed deadline semantics; an additional optional descriptor
is closed exactly once, with unknown close failure fail-closed.

Independent AST comparison proves all original control source statements
unchanged except this wake operation and its optional descriptor ownership.
Exact unchanged original lifecycle suites separately pass17/17 each,
5 optional-wake model controls pass. Initial outer correctness comparison
refused because it compared actual different remaining leader PID literals
in the expected original one-nanosecond cleanup HOLD, even though both
original suites passed. Refusal and raw reports retained. Independent
readback binds each actual remaining PID explicitly to its qualification
leader with remaining count one, preserves original HOLD/deadline status;
all10 actual recorded original-suite owner observations equal after this
only role mapping (event kind multiset permits observed adoption ordering).
No successful suite rerun. Four additional actual controls per side PASS:
unsupported pidfd, event overflow with explicitly test-only bound injection,
expired deadline-before-launch, SIGTERM interruption; exact cleanup and raw
streams. Original configured event bound unchanged.

## Actual exclusive paired original CLI owner replay
Replay every59 original generated CLI native executable owner controls using
exact first #1888 retained actual ELF/stdin and expected stdout/stderr bytes,
same original child setup source and mode/arguments/environment semantics.
Original actual per-case budgets5 or15 seconds, cleanup3; one outer original
180+3 owner, ABBA full four arms, 236 actual calls, owner wall47.965s,
cleanup5.686ms ECHILD. All original/candidate status, return, observed
exit, event semantic inventory, cleanup/ECHILD and entire raw input/output
bytes exact. All236 raw stdin/stdout/stderr/owner receipt bytes independently
rehashed. Exact original raw deterministic fixture bytes are already durable
in #1902 bundle SHA4f5dc78c8eb37739345ee95ed6ac998bb154912840318fd917f37961c115d43e;
current actual full owner receipts separately retained in the split ZIP here.

Actual totals (wall s, reaped worker-tree CPU s, owner start→exit-observed s):
* A0 original: 10.537897,10.143062,6.636516.
* B1 candidate: 11.178086,11.085724,6.327608.
* B2 candidate: 12.447443,12.388990,7.052041.
* A3 original: 13.033867,12.689980,7.688526.

Candidate/original leader-observed wall ratios0.953453 and0.917216; 33/59
and39/59 owner intervals faster. Candidate total wall ratios1.060751 and
0.955008; tree CPU1.092937 and0.976281. Both pairs reduce the measured leader
interval but not robust overall wall or CPU. No causal native CPU or larger
speed claim. Ideal sample wake affects up to one original requested
10ms sleep per observed terminal (scheduler delays can exceed this); even
59 ideal wakes do not establish closing the original full cold blocker.
Current first #1888 cold FAIL and second same-exact FAIL remain.

Decision: REJECT DEFAULT ADOPTION for lack of robust end-to-end gain.
Retain explicit candidate source/patch and mixed measured result, no changes
to ordinary owner, source contract or default. No current cold, full
qualification, installed runtime or production authority. DENY_ALL.

Reproduction: create fresh projection/original/tools and candidate/tools,
copy exact original #1888 tools/hia_selfhost_process_owner.py into original,
copy owner_wake_candidate.py as candidate/tools/hia_selfhost_process_owner.py;
copy unchanged #1888 tests/test_hia_selfhost_process_owner.py into both tests/
directories. Place the accompanying scripts at projection root. Execute
qualify_owner_correctness.py with --projection and --output new dir. The
recorded first comparator refusal is retained; use readback_existing_controls.py
against the actual first report for independent exact PID role readback and
previously unexecuted additional controls. Execute paired_owner_cli.py with
--projection, --evidence <first actual #1888 qualification.evidence>, --child
<exact original tools/hia_selfhost_cli_child.py>, --output new dir.
Receipt bundle JSON pins complete split ZIP and exact every raw member digest;
raw prior fixture bytes already available in #1902. No raw evidence deletion.
