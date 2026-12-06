# Original-installation MCP adapter for production cells

This independent component admits Runtime `f6bfebbd3d69686d44c6914d5bf6587f66bb1369`
(tree `d7609b2323df06536f2a377127a91d26f5180ec3`) and Hepta
`411a4d71180e28af61da57d07e668673f335c651`
(tree `0d027632a4f016272a422d98f392b1a02e9f54bf`). It does not modify either frozen tree,
the installed service, an existing configuration, the 120-second Worker, or an
earlier qualification report. Actual installed-parent admission and production
trials remain pending until their original complete acceptance evidence exists.

## Bootstrap and interface

The coordinator must be a fresh non-root Linux x86-64 process invoked with
`python -I -B`. Load this file under an external private module name using its
complete admitted source buffer. Call `admit_parent` **before** importing any
`hepta` or `tools` module. The unchanged R7 `prepare_source_imports` refuses prior
repository imports and cache/extension shadows; the new component preserves that
boundary. Subsequent common-library imports resolve only to the admitted D411
source. New provider, task and policy observers can be compiled under separate
private module names after that admission.

```python
parent = adapter.admit_parent(
    runtime_root, hepta_root, parent_report, parent_sha256, parent_output,
    expected_runtime_source=adapter.RUNTIME,
    expected_hepta_source=adapter.HEPTA,
)
client = parent.open_cell(cell_output, absolute_deadline_ns, max_calls=192)
try:
    session = Session(ToolClient(client.call))
    # The coordinator uses its registered task and policies through session.
finally:
    terminal = client.close(failed=cell_failed)
```

`admit_parent` returns a `ParentBinding` only after the unchanged R7 readers have
validated the full parent, source tuple and import inventory, all three catalogs,
complete package bytes and member inventory, actual depot bytes/modes, original
cold generation inputs/compiler, nineteen installed controller roles, actual
mode-8 producer command/stdout/trace, Worker image, profile and capsule. The
publisher-aware package reader remains in use; a caller's hash or `PASS` field is
insufficient.

Useful fields are `parent.depot`, `parent.installation`, `parent.binding` (the
nineteen-role binding), `parent.admission` (the original complete mode-8 result),
`parent.catalog_sha`, `parent.report['sources']` and
`parent.report['parent']` (`path`, `bytes`, `sha256`). The original package is
`parent.admission['package']`. `parent.unchanged()` rereads captured physical
inputs and source identities. `parent.keep` retains full physical bytes and can
re-admit the original release package with its `package_sha256` argument.

Each `open_cell` takes a create-only output outside the original inputs, an
already fixed monotonic absolute deadline no more than 180 seconds away, and an
exact integer call bound of 1–192. It copies the admitted config and changes only
`state_dir`, then invokes the original `bind_runtime_config`. It accepts no
caller-supplied service command, environment, SSH destination or Worker budget.

The client exposes:

- `namespace`, `request_prefix`, `target_slot`, and `catalog_sha` for the one
  private cell. Adoption and rollback are restricted to that slot.
- `list_tools()`: actual MCP discovery, with exactly the eleven registered names
  and typed equality of each advertised input/output schema to the admitted
  catalog.
- `call(tool, args)`: the original typed HIA envelope. Each actual tool RPC,
  including each `accepted` observation, consumes the original allowance.
  An accepted operation is observed only with the identical original tool,
  body and request key. The work deadline never resets.
- `protocol_records`: complete immutable copies of rows containing `request`,
  `started_ns`, `absolute_deadline_ns`, `outcome`, and all response frames in
  `responses`. Dispatched or partially written requests begin as `UNKNOWN`.
  Errors after dispatch poison the transport; a new RPC cannot resume it.
- `close(failed=False)`: original proxy raw capture, owned-process proof, original
  native-job observation/cancellation and final input checks. The successful
  status is `CLOSED_ACTUAL_MCP_AND_ORIGINAL_JOBS`; incomplete or failed outcomes
  remain `CLOSED_FAILED_OR_UNKNOWN`.

## Ownership and costs

The original R7 stdio proxy retains raw bytes before validation. Its unchanged
catalog, request-key and private-slot guards remain active. The new coordinator
uses nonblocking reads/writes under the one cell deadline.

The proxy is owned by the **unchanged** R7 `_OWNED_COMMAND_PROGRAM`. A dedicated
subreaper uses pidfds and verifies `waitpid` ECHILD, including adopted `setsid`
descendants. Construction retains the owner handle, cancellation pipe and receipt
before setting pipe modes. Any post-spawn construction failure triggers bounded
original cleanup and records the owned-subtree result.

Cleanup has its own fixed 30-second deadline and separate measured cost. It does
not extend the cell's work or the Worker's 120 seconds. The original owner's
10-second TERM and 10-second KILL phases remain unchanged. Unknown cleanup cannot
be converted into a terminal claim by calling `close` again. The record explicitly
requires outer-owner proof if the original owner has not confirmed ECHILD.
Original native jobs are selected from the cell's actual state, independently
validated against the admitted installation, and only their original identities
are observed or cancelled. Unreconciled jobs remain unknown.

## Component verification and its limits

The final 17 controls ran in **4.751 seconds**. They used actual pipes, the exact
public R7 proxy and the exact original R7 owner, with a clearly designated test
server. They cover discovery/schema drift, identical accepted replay, actual call
counting, the fixed deadline, namespace refusals, Boolean response IDs, post-spawn
constructor failure, a partial 17-byte write and subsequent freeze, initialization
timeout, and an asynchronous parent exit retaining a detached descendant.
The owner receipts establish ECHILD for the control subprocesses.

These controls do not use a common installed HIA parent, invoke models, perform a
production maintenance task, or establish NDU advantage. They are component
controls only. The actual parent/package/production campaign remains a separate
gate.

The first revised run retained two test-assumption errors: the detached descendant
kept stdout open, yielding the original timeout rather than immediate EOF; and an
80 ms initialization deadline could cancel before the proxy produced its own
receipt. The independent original owner still closed. The tests now require that
owner proof without increasing either deadline. The original failed run is kept
as `controls-v2.stderr` / `CONTROL-V2.json`; it is not relabeled as a pass.

The external-input component control script is deliberately published at
`tools/qualification_controls/test_hia_production_mcp.py`, outside the normal
repository `tests/` suite. Its required Runtime source is a separate admitted
checkout; no frozen helper directory is added to Hepta. To run it from an
integrated checkout, explicitly select this source file and the exact R7 helper
source root. The three helper files have fixed complete
byte hashes in the test. An optional create-only retained-record directory keeps
every actual test pipe/owner record.

```sh
HIA_PRODUCTION_ADAPTER_SOURCE=/absolute/Hepta/tools/hia_production_mcp.py \
HIA_PRODUCTION_TEST_RUNTIME=/absolute/exact-R7-runtime \
HIA_PRODUCTION_COMPONENT_RECORDS=/absolute/new-control-records \
python3 -I -B /absolute/Hepta/tools/qualification_controls/test_hia_production_mcp.py
```

This module handles installation custody and the eleven-tool transport only.
Native policy ranking and goal proof run in separately bound, owned subprocesses;
they must obtain their real assets from the same admitted package or retain an
explicit, independently derived component scope.

The publication-layout correction does not change the adapter or control-script
bytes. The 17 controls remain attributed to their original explicit execution
path and source pins; moving the identical script and updating this documented
command is not a second control execution. The handoff records the original and
new publication paths and byte identity.
