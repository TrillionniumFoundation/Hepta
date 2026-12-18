# Complete-pipeline Core object source export

## Source contract and qualification scope

This source-export interface was first reviewed against Hepta
5be8e3072c78153abc8f4177ad27455a3e435e57 and composed with the later source
repairs. Every changed source identity requires official metadata generation
and a matching-source qualified compiler. This document defines the interface
and validation requirements; current revision-specific results are recorded in
[the current audit](CURRENT.md), without transferring older qualifications.

The new public function is `hepta.hia_core_api.build_core_pipeline_object`.
It is an explicit source-export entry. The existing five `build_profiles()`
descriptors, `build_core` dispatch, CLI, Agent tool schemas, installed
worker routes and Rust selectors stay unchanged. It is not a sixth advertised
build profile or an alias for the separately qualified fixed-f0 compiler route.

The initial author checkpoint contained static and AST review only. AST parsing
is not a test result. The test module separates ten Source controls from one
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

Only Linux x86-64 ELF64 relocatable objects are admitted. A different target,
shared output, linker, machine plan, foreign-buffer export or another observed
producer/helper selection refuses. The ordinary hosted verifier checks
primitive Core v8. Composite/structured inputs do not become a new native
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

## Time, identities and output acceptance

The public call records its start before lazily importing the producer. Its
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
is not loaded or executed. Agent/MCP and installed-package interfaces are
outside this source-only patch.

## Frozen validation entries, not results

The Source selector is:

```text
tests.test_hia_complete_pipeline_source.CompletePipelineSourceTests
```

Its ten methods cover deadline-before-import and five-profile compatibility;
closed selection and pins; actual Core framing/detachment; hosted refusals and
framing limits; source origin/authority; original capture and object inventory
before publication; deadline/rollback; first-cause/partial-capture preservation;
unchanged legacy receipts/caps; and explicit export order without mutation.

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

