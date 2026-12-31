# HIA function-shape diagnostics from the native producer

This explicit component moves function-declaration refusal diagnostics into
HIA. The native producer selects the first reason at the original refusal
branch and records its actual function, block, definition positions and
message parameters. The host consumer validates and renders that record; it
does not parse the submitted JSON again or run the reference verifier to
discover why the native producer refused it.

The scope is **function shape**. A successful result does not admit instruction
semantics, complete body resource flow, program exports, module composition,
execution or adoption. Whole-Core admission remains a separate obligation.
The existing status-only image and default selectors retain their behavior.

## Sources and explicit API

| File | Responsibility |
| --- | --- |
| `examples/hia_bootstrap/core_admission_result.hepta` | HIA parser, declaration policy and refusal-local result production |
| `tools/generate_hia_core_admission_result.py` | Development-time author transformation with exact single-use anchors in the retained function-shape author |
| `hepta/hia_core_admission_result.py` | Same-call result validation, message rendering and explicit image selection |
| `tests/test_hia_core_admission_result.py` | Source reproducibility, original-status and complete exception-tuple comparisons, feature combinations, scope and malformed-result controls |

An operator supplies the exact manifest digest and image selection:

```python
from hepta.hia_core_admission_result import FunctionShapeResultSelection

selected = FunctionShapeResultSelection(manifest_path, manifest_sha256)
diagnostic = selected.diagnose(
    exact_function_json_bytes,
    recursive_chain=False,
    parameter_loan_returns=True,
)
diagnostic.raise_if_rejected()
```

`manifest_path` must be the explicit path string. The manifest has exactly
`schema`, `source_sha256`, `image_path`, `image_sha256` and `compiler_sha256`.
Its schema is `hepta.hia.core-admission-result-function-shape-native.v1`.
The selection checks the manifest, source and image bytes and physical
identity before and after each call. An invalid selection has no fallback.
Importing the module alone does not map executable code.

The HIA source is an explicit `NATIVE_SOURCE_FILES` resource and an explicit
source-distribution member, so the wheel build copies it under `hepta/_data`.
The installed source-binding consumer resolves this component through its
`source_path()` API and checks the actual packaged bytes. Resource enrollment
does not select the component as the default verifier or qualify a release.

The immutable result provides `binding`, `status`, `reason`, `code`,
`message`, `location`, `related_values`, `message_parameters` and
`json_reason`. `exception()` projects the original `HIAProgramRejected`
tuple; `raise_if_rejected()` raises it. `declaration_accepted` describes
only this component's scope.

## Result protocol

The protocol name is `hepta.hia.core-admission-result.v1`, version 1, scope
`function-shape`. A 320-byte trailer contains 40 little-endian unsigned
64-bit words. The original parser allocation stays in front of the trailer.

| Words | Meaning |
| --- | --- |
| 0–1 | Caller-supplied invocation tag |
| 2–4 | Magic, version and scope |
| 5–8 | Returned status, closed reason ID, exact input length and feature flags |
| 9–10 | Producer's copy of the invocation tag |
| 11 | Closed location shape |
| 12–17 | Function, block and value spans into the native value arena |
| 18–24 | Message context, actual positions and reason-specific parameter |
| 25–32 | Producer's private scratch context, not public diagnostic authority |
| 33–39 | Reserved; must be zero |

The consumer rejects an inconsistent status, scope, version, tag, feature
set, reason, location shape, position, text span or reserved word. Selected
identifier spans are complete bounded ASCII identifiers. It preserves
absent locations and the original related-value tuple, including the first
error when an input has several faults.

The invocation tag binds the record to one private call; it does not prove
that arbitrary executable code is honest and is not a transferable proof
or execution token. The caller retains the exact input and selected source
and image identities. An image hash or a well-formed result cannot replace
semantic verification of that image.

The closed reason vocabulary is defined by `REASONS` and `REASON_STATUS` in
the consumer and used at the HIA producer's actual refusal branches. It
includes 41 semantic reasons plus byte, structural and JSON refusals. The
host does not choose among these reasons by inspecting the input program.

## Limits and resource behavior

The input limits remain 8 MiB, 262,144 JSON nodes, depth 64 and 4,096
function blocks. The state allocation adds exactly 320 bytes to the
original function-shape allocation; the arena allocation is unchanged.
The public API refuses an input above the byte limit before entering the
image. The native raw ABI has its own byte-limit refusal and checks scratch
sizes before allowing parser scratch to overlap the result.

These input limits are separate from the classic compiler's 128-function,
1,536-block and 8,192-operation image limits. The generated component has
46 functions, 754 blocks and 4,092 operations including terminators; its
largest function has 137 blocks. No compiler or input bound was raised.

The explicit Python API is a low-level call into the selected native
image. Its caller must provide the execution ownership and resource
boundary appropriate to the application. The native qualification uses
finite child processes with 20-second wall, 10-second CPU and 3-second
cleanup limits, and requires complete child cleanup. Those qualification
limits do not by themselves install a deadline on arbitrary in-process
API callers.

## Observed qualification

The first frozen candidate was tested against exact Hepta
`4959d90065628ef211531e7272e74d4f980d11b3` plus the four source files above.
It is a component qualification, not a new whole-repository or production
qualification.

- Source/VM execution: 10 tests, 206.180 seconds, OK, no skipped tests.
  It compares complete exception tuples and original numeric statuses,
  including feature combinations and multiple-fault ordering.
- Actual selfhosting: the original seed and native compiler stages produced
  byte-identical B1 and B2, each 628,108 bytes. The new HIA module was then
  compiled to a 269,603-byte native image. No host compiler modules were
  loaded by the native stages.
- Native execution: 938 fixed fixtures were each executed through both
  the direct image and explicit selection, followed by 8 actual native
  entries in protocol/custody controls: 1,884 native entries in total.
  All seven finite child groups completed and confirmed child cleanup.
- The cases include every semantic reason, feature/name/effect variants,
  CFG and SSA structure, 540 fixed multiple-fault inputs, and the full
  byte/node/depth/block boundaries. The suite preserves the distinction
  between the public API's oversized-input refusal and the raw native ABI.
- Actual mapped image bytes were compared before and after; the observed
  mapping was readable, executable and nonwritable. Exact complete base
  source and overlay bytes and physical identities also matched before
  and after execution.

The native evidence contains 53 protocol/custody observations. Only 8 of
those observations enter the image; 53 must not be added to the native
invocation count. Execution timings describe qualification, not a
performance comparison.

See [native qualification](audit/HIA_FUNCTION_SHAPE_RESULT_NATIVE_20261231.json)
and [independent source/VM review](audit/HIA_FUNCTION_SHAPE_RESULT_SOURCE_REVIEW_20261231.json).
The earlier fixture errors and interrupted preparation are retained in the
original evidence. They are not rewritten as successful runs.

## Permanent qualification command

Use a complete, clean Linux x86-64 checkout and a new absolute output path
outside that checkout:

```sh
python -B tools/qualify_hia_core_admission_result.py \
  --expected-commit FULL_LOWERCASE_GIT_COMMIT \
  --output /absolute/new/qualification-directory
```

The command verifies every tracked file against the raw Git blob and owner
execute mode, binds its physical identity, checks the generated source and
complete support contract, then freezes the fixtures before native execution.
It rejects partial/promisor checkouts, inherited manifest selectors, source
overrides, optimized Python assertions and a reused output directory.

The native compiler and seven diagnostic groups retain the limits described
above. A separate 30-second preparation guard covers only source-side fixture
generation; it is not a change to a native execution allowance. The permanent
entry also requires exactly 53 protocol/custody observations, 8 native entries
in that group and 1,884 native entries overall. Failures retain their produced
evidence and cannot turn into a successful qualification.

The Core workflow includes both source test classes, regeneration, native
qualification, and preservation of the complete output directory on failure
as well as success. The three portable qualification tools were reviewed
against the original executed harness; their first execution on a new clean
commit is a separate gate, not implied by the earlier overlay result.

## Remaining Core closure

The same refusal-local method still needs separate implementation and
validation for program declarations and exports, instruction semantics,
whole-body resource flow, canonicalization and composite/module lowering.
The current development-time author, Python result renderer, loader and
execution supervisor remain explicit dependencies. Complete HIA Core
selfhosting and a default native Worker require those remaining contracts
and their actual consumers to be closed as well.
