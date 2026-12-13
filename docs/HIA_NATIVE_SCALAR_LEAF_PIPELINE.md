# Native scalar-leaf production caller

## Scope and ownership

The product `hia-scalar-leaf-build` accepts one explicit Core/plan JSON pair on
stdin. Three actual HIA native images own its request admission, relocatable
object construction, and strict shared-object construction:

1. `scalar_leaf_input.hepta` admits the complete Core and explicit register plan,
   binds the canonical Core digest, and produces the original HIALFV01 frame.
2. `scalar_leaf_native.hepta` is the unchanged scalar-leaf ET_REL producer,
   including the original inclusive-liveness/register admission.
3. `scalar_leaf_shared.hepta` admits that complete ET_REL and constructs the
   strict seven-program-header LEAF_LAYOUT ET_DYN subject.

The caller does not load the resulting shared object. A complete successful
bundle is an untrusted subject for independent byte proof and later lifecycle
admission. It does not assert proof success, adoption authority, or qualification
of an installed Worker.

The carrier is emitted by the physical HIA owner
`scalar_leaf_pipeline_packer.hepta`. Its development author reuses the existing
structured HIA instruction encoder from
`generate_hia_scalar_workspace_pipeline.py`. It adds its own closed three-role
call table; the original five-role typed-workspace table is unchanged. No
assembler, GNU linker, host language runtime, or process-memory access is
required by the resulting product.

## Stdin/stdout protocol

Invoke the product with no arguments and send the complete original
`[Core, plan]` JSON bytes. Argument rejection occurs before mapping or reading
stdin. All three native owners must succeed before the first stdout write.

A successful result is a HIALBC01 bundle with eight little-endian u64 words:

| Word | Meaning |
| --- | --- |
| 0 | ASCII `HIALBC01` |
| 1 | Version 1 |
| 2 | Exact original JSON pair byte length |
| 3 | Exact HIALFV01 frame byte length |
| 4 | Exact complete ET_REL byte length |
| 5 | Exact complete ET_DYN byte length |
| 6 | Zero |
| 7 | Zero |

The 64-byte header is followed by those four complete byte strings in that
order. There is no padding or trailing data. The original JSON spelling,
whitespace, and ordering remain byte-for-byte intact. The frame and plan are
transported for custody; an independent proof must take the original Core and
actual complete ET_REL/ET_DYN bytes as its subjects, rather than trusting an
emitter claim or reconstructing the artifact from the plan.

Consumers must require exit status zero and the exact full declared extent.
A failed stdout write can leave a partial stream; a nonzero status or short
stream does not authorize publication or execution.

| Exit status | Meaning |
| --- | --- |
| 0 | Complete bundle written |
| 2 | Malformed input, failed owner, or invalid returned extent |
| 3 | Input/output capacity refusal |
| 4 | Mapping or stdin/stdout I/O failure |
| 64 | Unexpected arguments |

Read and write syscalls retain bounded partial-I/O loops and EINTR handling.
Every native owner result is normalized to u32 and checked against its exact
output domain before it becomes a held span. Zero, reserved refusal words, and
oversized results cannot become a published bundle.

## Unchanged component bounds

The original Core and plan limits are retained independently. Each JSON subject
is at most 8 MiB; the complete two-subject input is at most 16,777,219 bytes.
The input owner receives its existing 16 MiB output scratch and 64 MiB + 16 KiB
workspace. Its successful frame remains at most 4,352 bytes.

The ET_REL output retains its 4,096-byte ceiling and the strict ET_DYN output its
16,384-byte ceiling. The maximum complete result is 16,802,115 bytes.

The carrier uses one 100,708,352-byte private read/write mapping with disjoint
input, metadata, frame, object, shared-object, and workspace regions. Its code
resides in the executable's read/execute segment. Its ELF declares a
non-executable stack and creates no writable executable mapping. Smaller-stage
workspace state is cleared before each subsequent owner call.

The packer accepts exactly three complete images, each in the original
1 MiB native-image domain, and a closed 64-byte HIALPK01 header. It validates all
input extents and output capacity before any output write. It resolves only its
three declared rel32 call sites and emits the exact two-program-header ELF
envelope through HIA. The general selfhost executor and native filter limits
remain unchanged.

## Native release declaration

`generate_hia_scalar_leaf_release.py` authors
`release_stage_scalar_leaf.hiastd`. The declaration captures the seven actual
HIA sources: the three leaf owners, the new packer, selfhost, the native-filter
policy, and the existing wide native-filter packer. Native source-path admission
continues to reject development Python paths.

The DAG compiles the complete input images twice and compares the two passes.
It invokes the HIA packer, independently constructs the expected complete ELF
using native DAG operations, compares every byte, and recaptures all seven
inputs before publishing `hia-scalar-leaf-build`. The declaration has 151 nodes,
110 handles, and 13,906 bytes, within the unchanged 8,192-node, 2,048-handle,
1 MiB recipe bounds.

This source delivery keeps stage registration separate from the already frozen
37-stage/153-publication release. The later stage-38 registration, protocol-03
digest-bound installation alias, current source-authority regeneration, full
native release, and installed Agent lifecycle gates must all use the eventual
common source capture. Their success is not inferred from these component
controls.

## Component acceptance and provenance

`tests/test_hia_scalar_leaf_pipeline.py` supplies the component campaign. It
requires an explicit compiler path and complete SHA-256 through
`HEPTA_HIA_LEAF_COMPONENT_COMPILER` and
`HEPTA_HIA_LEAF_COMPONENT_COMPILER_SHA256`. It captures and recaptures the
compiler and physical HIA inputs and records the actual compilation receipts.

The controls cover physical source equality and original graph limits, HIA
VM/native packer byte equality, all nine leaf operations, the unchanged
LEAF_LAYOUT binder, complete RAX results for all 256 low-byte values and four
different high-bit patterns, both maximum-size JSON subjects, one-byte overflow,
bad Core/plan/liveness, argument and actual I/O errors, wrong real role ordering,
each stage's refusal/zero/overflow/space result, and the exact image/packet/output
boundaries. Maximum-size arbitrary image data is only a packing extent fixture;
it is never executed.

Native child controls retain a 20-second wall limit, 10-second CPU limit,
512 MiB address-space limit, empty PATH, and disabled core dumps. Deliberate
HIA refusal images are used only for negative controls and never as successful
producer or proof evidence.

Every component report keeps
`current_aggregate_source_qualified`,
`whole_native_delivery_qualified`,
`native_leaf_byte_proof_qualified`, and
`agent_leaf_lifecycle_qualified` false. These flags delimit the component
campaign; they do not change the independent proof or installation requirements.
