# Versioned native durable job controls

This candidate adds two public routes, `hia_job_status_v1` and
`hia_job_cancel_v1`, to a separate native MCP profile. The profile advertises
the original eleven HIA routes, `request_history`, `request_archive`,
`usage_stats`, and these two controls. Its contract is
`hepta.hia.job-control.v1`.

The existing fourteen-route profile, its source files, and its catalog bytes
are unchanged. The controller's actual v26 manifest still binds its original
nineteen roles. `job-control-v1-profile.json` separately binds the additional
catalog, native service, bridge, and original manifest. This is not a claim
that the Runtime catalog of 136 tools has been replaced or that the original
full release gates have passed on this candidate.

## Operation and authority

Each route accepts exactly three fields: `tool`, `arguments`, and `operation`.
The first two contain the original HIA tool and its original arguments. The
operation contains exactly `host`, `job_id`, `request_sha256`, and a null
`report_artifact`, copied from the original accepted result. The additional
catalog contains the complete schemas.

The native service validates the new envelope, then reuses the original HIA
schema and configured host/profile admission. Startup retains the original
`allow_execute`, `allow_write`, path, executable, and native role checks. The
bridge derives the original Worker request, idempotency key, and job digest
from that authority. A missing durable registry binding is rejected before
the fresh-job path. The sealed original `hia-worker-prepare` role reconstructs
the server operation; its canonical bytes must equal the supplied operation
before the original immutable registry recheck and any observation or cancel.
Callers cannot supply a PID, executable, filesystem path, or SSH command.

The additional bridge frame has the distinct `HIAMJC01` magic. Existing
`HIAMJB01` frames keep their layout and meaning. New scalar state occupies
reviewed unused gaps; the service argument custody regions and captured
observation region do not overlap the existing transaction or transport state.

## Cancellation and terminal evidence

`hia_job_cancel_v1` invokes the original native cancellation role through the
fixed, sealed transport. The `HIAJCQ02` frame retains the one-second grace and
original fifteen-second transport budget. It includes the original job
directory, job ID, unit, request digest, and the complete sealed authority and
writer images with their hashes. The bridge accepts only the exact original
ACK shapes, original job ID, atomic identity declaration, valid supervisor
PID, and explicit unconfirmed termination. It performs no automatic retry.

A successful cancellation ACK always has `termination_confirmed: false` and
`terminal_publication_confirmed: false`. An uncertain transport or malformed
ACK is an explicit `HIA_JOB_CONTROL_OUTCOME_UNKNOWN` refusal with automatic
operation retry disabled. Even an `already_exited` ACK does not become a
terminal proof.

`hia_job_status_v1` uses the original observation role, terminal receipt
classification, and terminal publication checks. It reports terminal
publication only after those checks succeed. It always keeps
`complete_output_bytes_read` and `business_result_qualified` false. A caller
must use the original operation's result path to qualify the complete domain
result. Cancelling an MCP request, acknowledging a durable cancellation, and
proving a durable terminal publication remain three different events.

## Auditing and catalog boundaries

The original audit tool-name grammar accepts lowercase letters and
underscores. The version suffix requires an explicit exception. Separate
native audit `session`, `records`, and `archive_query` variants accept exactly
the two additional complete names before applying the unchanged original
grammar. Other names containing digits remain rejected. The candidate does
not broaden the general grammar.

The new routes use ordinary durable request admission and completion. Their
records remain observations of dispatch, with the original owner scope;
they do not become assertions of side-effect delivery. Public history and
archive queries must read the same records and preserve their complete
metadata and original retry semantics.

The Runtime and native catalogs keep distinct hashes and source scopes.
Clients can select this additional native endpoint explicitly. A future
combined dispatcher must bind a profile identifier and exact catalog hash
to each route and preserve the originating operation and state namespace.
It must not identify the two catalogs by relabeling or changing retained
bytes. Shared Runtime pagination also requires publication invalidation for
the native receipt writer; a Rust-only `save_record` hook cannot establish
that cross-writer guarantee. This candidate uses private state and does not
claim that integration.

## Reproduction and actual evidence

`generate_hia_mcp_job_control_v1.py` authors ten independent policy sources:
seven service/bridge sources and three audit sources. It checks every exact
original authoring site before changing it. The original modules remain the
source of the reused policies.

`build_hia_mcp_job_control_v1_audit_seed.py` and
`build_hia_mcp_job_control_v1_seed.py` construct the actual native audit,
service, bridge, and all nineteen original roles through the retained native
assembly, projector, backend, and packer roots. They retain complete source
and image hashes, original native invocation budgets, full packer readback,
and malformed-input refusals. Original MCP wire and schema roles use the
role-specific `mcp_stdio_packer` modes from the full original producer; the
Worker preparation role retains its original generic filter ABI. Schema
roles require the original 72-byte role/catalog workspace header. These
development constructions do not qualify a whole cold build or an installed
Worker.

`qualify_hia_mcp_job_control_v1_components.py` executes the actual native
policy images. The current component observation has 32 policy controls and
33 exact audit-name controls passing. It does not substitute for public
execution. The first public observation with the old audit images actually
failed at request admission; that failure is retained. After the precise
three-component audit fix, the real ROG endpoint passed all 19 public
admission controls in 4.269068334 seconds, including its actual sixteen-route
catalog, strict input refusals, and missing-binding refusals. No jobs were
published in that observation. The report SHA-256 is
`2080ea8b5b4e6a36bca477dd5798adb13e7ff964abe414b7b82a3b46365c5066`.

The first actual lifecycle attempt did publish one private job, then failed
at the response schema helper because the development builder had used a
generic filter in place of that role-specific stdio ABI. Its raw public
`-32603`, full durable inventory, and eventual original 120-second timeout
remain retained failures; no cancellation was requested in that attempt.
A subsequent diagnostic reused exactly the same request binding and proved
that no second job was published. The captured 679-byte helper request
reproduces exit 2 with the old wrapper and returns the original valid status
with the correct native stdio wrapper. Five additional refusal controls retain the
unsealed-input, short-header, malformed-JSON, role and catalog refusals.

With those original stdio adapters, the next actual admission run passed all
19 controls. Its lifecycle run then reached a real accepted job, public
status, and complete original owner/child/sealed-image bindings. The first
deliberately mismatched cancellation correctly returned
`HIA_JOB_OPERATION_MISMATCH`, but its audit record remained `unknown` because
the original response classifier did not recognize this new route's refused
outcome. This is retained as a failed lifecycle observation. Its observer
cleanup used only the already proved private pidfds; the independent native
receipt and witness confirm SIGTERM and reaping, with no public cancellation
request file. That cleanup is not a public-cancellation success.

The separate route response variant now classifies only three exact,
pre-effect refusals as failed dispatch: missing binding, operation mismatch,
and unsupported transport. The response must carry the exact versioned
contract, rejected status, and `automatic_operation_retry: false`.
`HIA_JOB_CONTROL_OUTCOME_UNKNOWN`, unfamiliar codes, malformed fields, and
other contracts remain unknown. Completed dispatch still proves neither
business success nor process termination. The original route classifier is
unchanged. `qualify_hia_mcp_job_control_v1_audit_completion.py` executes the
complete native response and JSON images: 34 new-route controls plus 80
original-role comparisons pass, and the old response image reproduces the
actual unknown-state defect. These controls do not replace actual audit
publication, public cancellation, or recovery acceptance.

The next real lifecycle run passed the three mismatched-operation refusals
with the correct failed audit records, but its valid cancellation returned
`HIA_JOB_CONTROL_OUTCOME_UNKNOWN`. The native entry frame incorrectly selected
operation 2, which belongs to observation. The original entry reserves
operation 3 for `HIAJCQ02` cancellation. Ten actual entry probes retained the
operation-2 refusal, admitted the correct operation-3 payload through a
sealed native probe, and preserved malformed-input refusals. The generator
fix changes exactly the cancellation operation word from 2 to 3.

`qualify_hia_mcp_job_control_v1_entry_frame.py` independently executes the
actual bridge flat image up to the original transport boundary. It performs
the requested reads against held native product descriptors and compares
the entire resulting wire with the original entry, cancellation and status
frame authors. Five controls pass, including the retained wrong-operation
frame, complete and fragmented reads of the corrected cancellation frame,
and byte-identical original status frames. The 971,050-byte corrected fixture
frame has SHA-256
`317af42361ba96e32761e63436e602f86b61d56cb6ddf6250d23b0756ff5ee6b`.
These controls execute no transport or job cancellation.

With that correction, the fifth actual admission observation passed all
19 controls in 4.598523060 seconds. The fourth actual lifecycle observation
then passed both `public-cancel` and
`public-status-cancel-after-mcp-crash` in 18.834362319 seconds. It published
exactly two private jobs. Both independent original terminal receipts report
`cancelled: true`, `timed_out: false`, exit code -15, complete durable output,
matching cancellation request and witness, and a native reaped-child receipt.
The second case killed only the held pidfd of its private MCP leader, then
recovered and cancelled the same job after restarting the endpoint. All 15
actual request audit publications and their current-owner history/archive
views agreed. The observer performed no failure-cleanup signals.

The complete admission report has SHA-256
`ce613668c3eb9804c3fff204d96698d3f81073c39882990f87b6810885c7b9ce`.
The 4,831-byte lifecycle summary has SHA-256
`31f0671cc07c9da1775f9de3fc3becd609fa0785fd05382cb4d5b2205f402ca0`;
its complete 87,191-byte lifecycle record has SHA-256
`1dc99fc8c58f1413723bcf747bfb104a74cc174bb517cffb44fb655b3a43308d`.
The three preceding lifecycle failures remain failures. This passing result
qualifies the separate sixteen-route public control component with a private
native pause workload. It does not qualify an installed HIA Worker, the
original fourteen-route release, or a combined Runtime/native catalog.

`qualify_hia_mcp_job_control_v1_lifecycle.py` is the separate actual lifecycle
observer. It requires that exact admission profile and rechecks all selected
role bytes. Its private native pause workload deliberately produces no
business result. It exercises public submission, status, operation mismatch
refusal, public cancellation, an exact pidfd-bound private MCP crash, and
recovery of the same durable job after restart. It keeps the original
fifteen-second call budget and checks its separate thirty-second terminal
gate again after complete evidence collection.

The lifecycle observer independently reads the original launch request,
Worker stdin, owner intent, started and child identities, cancellation
receipt, terminal receipt and witness, and native 128-byte process receipt.
The accepted request digest, exact arguments, job digest, launch nonce,
supervisor identity, original child PID, SIGTERM outcome, and reaped state
must agree. The receipt must prove cancellation rather than timeout. All
critical JSON is parsed from the same bytes read through held, no-symlink
directory and file descriptors. Original native owners run sealed memfd
images. The observer binds both original owner and child receipts to held
pidfds, reads each fixed `/proc/<proved PID>/exe` kernel handle completely,
and requires the selected source bytes, immutable seals, current executable
inode, parent/child relation and process start identity to agree. Full public transcripts and exact before
and after job inventories are retained, including failures. Only previously
proved private process pidfds may be signalled during observer cleanup.

The lifecycle observer also attributes exactly one actual audit record to
each public HIA request, checks the exact four-field v11 archive anchor and equal hot/archive bytes, and compares
the complete current-owner public history and archive views with those
records. Its actual terminal result is recorded separately from component
controls, the original fourteen-route tests, full installed Worker
acceptance, and whole cold qualification.
