# Complete-pipeline Core object source export

## Source contract and qualification scope

This source-export interface was first reviewed against Hepta
5be8e3072c78153abc8f4177ad27455a3e435e57 and composed with the later source
repairs. Every changed source identity requires official metadata generation
and a matching-source qualified compiler. This document defines the interface
and validation requirements; current revision-specific results are recorded in
[the current audit](CURRENT.md), without transferring older qualifications.

The direct source-export function is
`hepta.hia_core_api.build_core_pipeline_object`. The same producer is also
available through ordinary `build_core` and the hosted `hia build` command as
the explicit `complete-pipeline-source-object` backend. `build_profiles()`,
`hia capabilities` and the route inventory describe that sixth selection,
including its new-directory output contract and required operator manifest pin.
The existing five backend selections keep their contracts.

This remains a source-export route. This API/CLI selector does not select an
Agent or installed Worker producer. The separately configured Agent source
route and its six-field selection are documented in
[the Agent source contract](HIA_COMPLETE_PIPELINE_AGENT_SOURCE_V1.md). An
active Worker helper scope still refuses this API/CLI route even when
the scope has no selected helper. Native CLI control/format sources recognize
the selector and matching errors, but an operator-selected native CLI helper
cannot inherit this source-only producer. The separately qualified fixed-f0
compiler route is unchanged.

The initial author checkpoint contained static and AST review only. AST parsing
is not a test result. The test module separates Source controls from one
explicitly selected Native integration entry. Their definitions below are not
evidence that either gate passed on any particular revision.

## Interface

```python
from hepta.hia_core_api import build_core_pipeline_object

object_path = build_core_pipeline_object(
    primitive_core,
    "/absolute/owned/new-output-directory",
    source_root="/absolute/exact/source-export",
    manifest="/absolute/operator-pipeline/build.json",
    manifest_sha256="<operator-provided 64 lowercase hexadecimal digits>",
    timeout_seconds=20,
)
```

Success returns the new directory's `core.o` path, alongside the complete
`workspace.receipt.json`. This is the existing two-output pipeline
directory contract, not the old API's single-file destination.

The ordinary API selects the same producer and returns a small dispatch result
with the object path and full receipt path. It does not adapt the pipeline
receipt into the older selfhost receipt schema:

```python
from hepta.hia_core_api import build_core

result = build_core(
    primitive_core,
    "/absolute/owned/new-output-directory",
    backend="complete-pipeline-source-object",
    manifest="/absolute/operator-pipeline/build.json",
    manifest_sha256="<operator-provided 64 lowercase hexadecimal digits>",
    timeout_seconds=20,
)
# result["output"]: .../core.o
# result["receipt"]: .../workspace.receipt.json
```

The hosted CLI accepts ordinary HIA assembly or standalone Core JSON:

```text
hia build input.core.json \
  --backend complete-pipeline-source-object \
  --output /absolute/owned/new-output-directory \
  --selfhost-manifest /absolute/operator-pipeline/build.json \
  --selfhost-manifest-sha256 <operator-provided-sha256>
```

Both ordinary entries bind the source root to the exact export containing the
loaded Hepta package. They keep the independent manifest pin, explicit primitive-v8/v9
admission, source/loaded-module checks and complete two-file publication.
A source export and a newly qualified matching-source complete pipeline bundle
are required; selecting this backend never repairs or builds that bundle.


Only Linux x86-64 ELF64 relocatable objects are admitted. A different target,
shared output, linker, machine plan, foreign-buffer export or another observed
producer/helper selection refuses. The ordinary hosted verifier checks
primitive Core v8 or v9 and preserves the exact input schema in the workspace
and source receipt. Composite/structured inputs do not become a new native
language profile. The unchanged compiler retains its own operation, function,
block, byte and arena limits; hosted admission does not imply native acceptance.

The wrapper retains every admitted function and call, including private and
unreachable functions, and forms one closed workspace with no imports. Public
scalar names come from actual Core exports/entrypoints under the existing
one-to-128-export and scalar ABI restrictions. No filesystem import discovery,
package resolution or automatic compiler build/repair occurs. Native workspace
processing continues to perform its independent mandatory primitive admission.
Explicit Core export order is preserved in the workspace and receipt context;
only an implicit scalar inventory is sorted. All functions remain in the input
order, and duplicate explicit exports still fail ordinary Core admission.

The v9 addition exposes the word-memory instructions already accepted by the
same native workspace materializer, admission owner, frontend and compiler.
It retains the v8 route and its scalar external ABI. Internal functions may
use admitted byte-buffer loans and v9 word loads/stores; a caller must still
submit the explicit v9 schema. The wrapper never upgrades a v8 document or
rewrites its operations. This does not add caller-partitioned workspaces to
the API or change the installed module-compiler selector.

## Time, identities and output acceptance

Each public API entry records its start before lazily importing the producer;
ordinary build selection is charged to that same deadline. Its
finite positive timeout is at most twenty seconds. The same absolute deadline
covers hosted admission, framing, manifest/source checks, the sealed compiler,
object inspection, both publications, readback and final closes. The low-level
entry additionally caps it by its unchanged local twenty seconds. There is no
fresh allowance after preparation. Cooperative Python deadline checks do not
make individual Python operations asynchronously preemptible.

An independent operator SHA256 binds the entire bounded manifest before its
fields can authorize a compiler read. Existing manifest/source/image checks,
the initial current-source read and two later full rechecks remain. The exact
canonical source export must contain the loaded wrapper and tools namespace.
Critical control modules and every transitively loaded Hepta/tools Python
module must originate there and belong to the current source authority.
These are observations in a trusted Python process, not bytecode attestation or
protection against monkeypatching. New hepta Python code is automatically in
the existing authority; the new test and this document are explicitly
registered. Any source change requires a fresh official SUPPORT generation.

Before publication, the original capture must bind full stdin write/hash,
complete stdout/hash/length, empty stderr, zero exit and leader reap. The
receipt preserves that complete original capture dictionary. The existing
object parser checks structure, exact defined exports and imports limited to
the unchanged `calloc`/`free` allowance. These are format/inventory checks,
not source-to-machine semantic proof.

The receipt retains the admitted operator manifest, actual symbol inventory,
wrapper context and registered hashes for the observed loaded product sources.
Its nested scope says hosted Core admission and workspace framing occurred.
The old no-host-payload flag applies only to the inner native pipeline.

Native rc 2 and 3 retain the original Core-refusal/capacity exception mapping.
Timeout/capture/output-limit first causes are not replaced by later exit codes.
On a source-wrapper failure an available original observation is retained as
`exception.pipeline_capture`; a missing observation remains missing.
Partial flags and retained-byte counts are never changed into complete reads.
The old runner does not preserve raw failed stdout/stderr bodies in this
exception interface. Capture hashes and counts are not called raw streams.

## Unchanged trust and failure limits

The original custody code owns both publications and withdraws its own links
after observed failure. It does not add crash recovery, two-file atomic
visibility, atomic conditional unlink against same-UID replacement, or a lock
against another thread changing environment selection. The syscall-only
compiler's no-fork assumption and original leader/process-group cleanup are not
upgraded to all-descendant ECHILD proof.

The pipeline retains its own 1 MiB manifest, 4,198,400-byte image, 8 MiB input,
1 MiB object stdout and 64 KiB stderr caps. The old public selfhost entry retains
its 16 KiB manifest and 1 MiB image limits. No fallback or automatic budget
increase is added.

A successful receipt is not a Lean kernel result, machine-refinement proof,
installed-worker qualification or execution authorization. The returned object
is not loaded or executed. Agent/MCP and installed-package interfaces remain
outside this source-export route.

## Frozen validation entries, not results

The Source selector is:

```text
tests.test_hia_complete_pipeline_source.CompletePipelineSourceTests
```

The Source methods cover deadline-before-import and all explicit profiles;
ordinary API/CLI dispatch, complete-receipt retention and inherited-scope refusal;
closed selection and pins; actual Core framing/detachment; hosted refusals and
framing limits; source origin/authority; original capture and object inventory
before publication; deadline/rollback; first-cause/partial-capture preservation;
unchanged legacy receipts/caps; explicit export order without mutation; and
both v9 word-memory byte orders through the ordinary API with private calls
and the exact schema retained.

They explicitly substitute the process edge and authority lookup. Actual
hosted Core verification, byte-only object parsing, bounded file operations and
kernel descriptor sealing remain real. No ELF, VM, Lean, solver or native
compiler is executed. The existing Source job explicitly selects only this
Source class alongside the original pipeline controls.

The separate Native integration entry is:

```text
tests.test_hia_complete_pipeline_source.CompletePipelineNativeTests.test_actual_cold_bound_public_object_and_complete_capture
```

It requires the existing `HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT` and a new
`HEPTA_HIA_COMPLETE_PIPELINE_SOURCE_EVIDENCE` directory. Missing inputs
fail explicitly. It calls the unchanged public builder with complete
matching-source cold checks, builds the actual four-stage image bundle, then
calls the public API with a separately captured manifest SHA. It preserves Core,
workspace/context, builder outputs, original capture, object, receipt, source
joins and terminal result. The returned object is never executed. The Source
class selector does not select this method. The existing Native workspace step
adds this Native class after its three unchanged original selectors and supplies
the evidence directory; the existing always-upload step retains it.

Qualifying a concrete revision requires actual execution on officially
generated and freshly qualified matching source. Old R2 Source9, historical
Native jobs and other producer results cannot substitute for that execution.


## Ordinary-route validation

The existing Source selector exercises the ordinary API and hosted CLI through
real admission, framing, sealed descriptor custody, ELF inventory and two-file
publication with an explicitly controlled child-process observation. These
controls are not native-execution evidence.

The existing Native integration entry additionally builds through both ordinary
routes from the same fresh cold-bound pipeline bundle. It requires identical
object bytes and independently retained full receipts, records each original
capture in `native-result.json`, and preserves the source/manifest/compiler
identity rechecks. It has no skip or stale-cold fallback. Adding this check is
not itself a passing current-revision native qualification.

The v9 cases use the same loan-carrying private-call fixture as the Source
controls. Each case compares ordinary API and CLI object bytes with an actual
direct invocation of the existing complete native workspace pipeline, and
retains the versioned workspace, original captures and complete receipts.
The outputs remain unexecuted objects; this gate does not claim their runtime
semantics or full machine refinement.
