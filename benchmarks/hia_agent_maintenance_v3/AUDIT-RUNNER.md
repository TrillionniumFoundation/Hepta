# Independent audit execution entry (draft)

This source checkpoint adds an executable audit owner and a separate private
input publisher. It does not freeze maintenance tasks, certify an installed
parent, run a provider, or establish any maintenance benefit. The current
protocol remains a draft. Its parent selector must be replaced only after the
complete new common candidate actually passes.

The learner plan commits the SHA-256 of a complete ten-task private manifest.
That manifest contains the original two calibration and eight heldout public
task hashes and each complete private bundle's extent and hash. It contains no
private paths or private answers. All four arms receive the same public task
bytes and retain their original 180-second, three-turn and 32,768-token limits.

## One audit namespace and original owner

The audit output is always `PLAN.output_root/audits/TASK_ID`. Creating that
directory consumes the task's one original audit attempt, including failures
before dispatch. An existing directory cannot be renamed or replaced to get
another attempt. The audit identity is deterministically derived from the
task id. The launcher executes captured study source under the unchanged
`hia_selfhost_process_owner.py` 180-second work and three-second cleanup owner.

The child admits the complete study, the actual qualified parent and the same
installed support using that original absolute deadline. It then physically
reads all four original submissions and their process, provider usage, native,
MCP, source and full object evidence. Unknown effects, incomplete usage or an
unclosed original request prevent private input admission.

The launch command receives only a file containing the immutable public
manifest's file reference. It never receives a private bundle:

```sh
python -I -B /absolute/study/tools/hia_maintenance_audit_runner.py launch \
  --plan /absolute/PLAN.json --plan-sha256 ORIGINAL_PLAN_SHA256 \
  --task-id ORIGINAL_TASK_ID \
  --commitment-reference /absolute/COMMITMENT-REFERENCE.json
```

## Separate committed private input publication

The one expected private input path must be absent before the four-submission
read and again immediately before the child writes `PRIVATE-INPUT-READY.json`.
This is a check of that exact input namespace, not a claim about every file on
the host. Private task material must remain outside learner access until all
four original submissions close.

After the original ready record exists, the external controller invokes the
publisher once and supplies only that task's committed bundle on stdin:

```sh
python -I -B /absolute/study/tools/hia_maintenance_audit_runner.py publish \
  --plan /absolute/PLAN.json --plan-sha256 ORIGINAL_PLAN_SHA256 \
  --task-id ORIGINAL_TASK_ID --launch-sha256 ORIGINAL_LAUNCH_SHA256
```

Before reading any stdin byte, this process reopens the actual original owner
request and checks the live launcher, supervisor and child through `/proc`,
including their start identities, parent chain and complete captured argv.
It re-admits the same source/parent/support and independently rereads the four
submissions. Their complete binding must match the ready record exactly. It
then accepts the exact bounded committed bytes and EOF. Those complete bytes
are staged only after admission. A separate worker repeats the source, parent,
support and four-submission admission before reading that staged input. Linux
`renameat2(RENAME_NOREPLACE)` exposes the complete immutable file atomically;
an existing file or symlink is never overwritten.

The worker runs under the unchanged original process supervisor. Its integer
deadline is the current audit's original absolute deadline; it receives only
the time remaining and the original three-second cleanup allowance. The
adapter never creates a new 180-second interval. `publisher-owner/` consumes
the single publication attempt, including failure before worker dispatch.
The retained original request, supervisor receipt, real supervisor wait result,
worker identity and worker result must agree. A worker's result file alone is
insufficient to establish terminal publication. `PUBLISHER-OWNER-RESULT.json`
is written only after that reconciliation, and keeps unresolved effects
unknown with no automatic retry.

Publication retains its preparation, launch, worker and owner result records.
All readiness, transfer, readback and publication time is retained. Recorded
intersection with the original *allowed* work and cleanup windows does not
assert intersection with the actual owner lifetime. A terminal reader must
use the actual original owner endpoint and count any outside wall time without
adding overlapping intervals twice. Worker serialization is covered by its
actual supervisor. The outer launcher's final receipt serialization remains
outside its internal endpoint and requires the original external caller's
terminal receipt for complete economic accounting.

## Scope of the produced evidence

The producer imports the entire registered domain through the same real MCP,
retains complete Core/object/final bytes, invokes the independent native loaded
observer, performs the original chronological ABBA workloads and records actual
adoption, restart, original-request replay, rollback and use. Its original
native allowance remains cumulative ten seconds and 512 MiB. No expired
interval or unresolved operation receives a new key or a replacement budget.

`completed` means that this producer returned its observations and its original
owner closed. It is not an independent certification. All producer and launcher
outputs keep `evidence_authenticated=false`, `qualified_task_label=UNSETTLED`
and `whole_study_qualified=false`. A separately source-bound terminal reader
must check the complete retained publication and execution chains before a
judge can authenticate a task result. The terminal reader, judge conversion
and full-cost aggregation are being integrated separately in this draft;
their component controls do not establish a successful maintenance study.

A generic `KnownRejection` can contain an unknown proof or inconclusive public
measurement. The current producer conservatively leaves such an audit
unsettled. A later precise refusal adapter must establish an actual complete
semantic or ABI counterexample; it cannot label every rejected operation
nonbeneficial or fabricate a final image for a refused variant.

The component controls use explicit neutral fixtures. Audit entry controls
execute the original supervisor around a source admission refusal. Publication
owner controls execute harmless Python children to check a real successful
exit, unchanged deadline, timeout, descendant cleanup, and refusal to replace
an original attempt. They prove no successful parent, private publication,
provider run, private task or model comparison.
