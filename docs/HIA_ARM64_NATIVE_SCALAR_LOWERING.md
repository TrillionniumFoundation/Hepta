# HIA finite ARM64 whole-function scalar lowering

This explicit component moves name resolution, slot and frame allocation,
record traversal, and complete A64 instruction emission into one HIA program.
The authoritative source is
`examples/hia_bootstrap/arm64_scalar_lowering.hepta`. Its builder compiles
that source directly through the existing matching-source cold admission.
It has no dependency on a private authoring script or a hosted source generator.

The native component runs on Linux x86-64 LP64. Its output is target A64 text,
subsequently wrapped by the separately selected HIA object-container component.
It does not execute that text on an ARM device.

## Scope and owners

| Responsibility | Owner in this explicit path |
| --- | --- |
| Immutable Core v8 parsing, verification and finite-profile admission | Hosted Python |
| Serialization of original names, types, operation tags and constants | Hosted Python |
| Duplicate, forward-reference and operand/return type checks | HIA lowerer |
| SSA name lookup, stack slots, frame alignment and record traversal | HIA lowerer |
| All A64 opcodes, bitfields and complete function text | HIA lowerer |
| ELF64 or Mach-O64 headers, sections and the single symbol | HIA object container |
| Source/image custody, selection and new-path publication | Hosted Python |

The accepted input is the existing finite unsigned scalar profile: one
function, one block, one return, no effects, at most six parameters and
64 operations, with `u8`, `u32` and `u64` constants and wrapping add,
subtract and multiply. Both targets are explicit:
`arm64-apple-macos13` and `aarch64-linux-android`. This API does not widen
the Linux AArch64 direct backend, select a default producer, or activate MCP.

The two native selections must identify identical compiler bytes. The
composition checks that identity before either owner produces bytes. This
is a finite component migration; Core admission, packet marshalling,
publication and orchestration remain hosted. It is not a whole compiler or
whole backend selfhost claim, an ARM-hosted compiler, a target-execution
qualification, or a machine-refinement proof.

## Original-name packet

All integer fields are exact unsigned 64-bit little-endian words; fields
are not narrowed before admission. The exact input length is
`192 + 432 * (parameter_count + operation_count)`, at most 30,432 bytes.
At least one value must be defined.

The first 64 bytes are eight words:

| Offset | Field |
| --- | --- |
| 0 | Exact ASCII bytes `HIALOW01` |
| 8 | Parameter count, 0 through 6 |
| 16 | Operation count, 0 through 64 |
| 24 | Return width, exactly 8, 32 or 64 |
| 32 | Original return-name length, 1 through 128 |
| 40, 48, 56 | Reserved zero words |

Bytes 64 through 191 contain the original return name in a 128-byte slot,
zero-padded after its declared length. Every value record is 432 bytes:

| Relative offset | Field |
| --- | --- |
| 0 | Opcode: parameter 0, constant 1, add 2, subtract 3, multiply 4 |
| 8 | Width, exactly 8, 32 or 64 |
| 16 | Constant value, or zero for all other opcodes |
| 24, 32, 40 | Result, left-operand and right-operand name lengths |
| 48, 176, 304 | Original names in three 128-byte, zero-padded slots |

The initial parameter-count records must have opcode 0. Later records use
opcodes 1 through 4. Parameter and constant records have empty, zero-filled
operand slots. Constants fit their declared width. Arithmetic operands
resolve to earlier values with exactly the result width. Result names are
unique, and the return name resolves to a value with the declared return
width. Names obey `[A-Za-z_][A-Za-z_0-9]{0,127}`; all padding bytes are zero.

Python serializes these original fields. It does not provide resolved
indices, stack slots, a frame layout, per-instruction commands or encoded
instruction words to this component.

## Entry ABI and closed bounds

The entry retains the existing three-buffer native ABI: a read-only input,
mutable output and mutable workspace, with a `u32` result. The output is
exactly 2,480 bytes and workspace exactly eight bytes.

This private raw ABI requires valid buffers with disjoint input, output and
workspace storage. The input must remain stable, without external modification,
throughout the call. The supported Python bridge creates three fresh, disjoint
buffers for each invocation and retains them until it returns. This component
does not validate arbitrary raw-pointer lifetimes or aliasing and does not
establish a memory sandbox.

HIA validates the whole packet, including the final return binding, before
its first output or workspace write. Refusal returns `0xfffffffd` and
leaves the entire output and workspace unchanged. Success returns zero.
Output words at offsets 0 and 8 are the text length and frame bytes; text
begins at offset 16. The workspace word is the final cursor,
`16 + text_length`. The unused output tail and input remain unchanged.

Value record `i` uses slot `8 * (i + 1)`. The frame rounds
`8 * value_count` upward to a multiple of 16, with a maximum of 560 bytes.
The text bound remains 2,464 bytes:

`12 + 6*20 + 64*36 + 8 + 8 + 12 = 2464`.

The bridge checks the original packet after the call, status, complete
refusal preservation, output length/alignment, frame range/alignment,
cursor and unused tail. The existing native loader and its file ownership,
mode, source, image and manifest requirements remain unchanged. Native
host images use the existing immutable anonymous RX mapping; this is not a
sealed-file loaded-image proof or an independent proof of arbitrary native
component behavior.

## Build and explicit selection

Build both components using the same compiler and matching complete-source
cold report:

```sh
python -B tools/build_hia_arm64_scalar_lowering.py \
  --compiler /absolute/current/B3.image.bin \
  --cold-report /absolute/current/hia-cold.json \
  --output /absolute/private/scalar-lowering
python -B tools/build_hia_arm64_object_container.py \
  --compiler /absolute/current/B3.image.bin \
  --cold-report /absolute/current/hia-cold.json \
  --output /absolute/private/object-container
```

These wrappers use the original common cold admission, including its
completed current-source checks and compiler-generation identity. A
development image does not satisfy that gate.

The standalone Python API is
`hepta.hia_arm64_scalar_native_lowering`:

- `arm64_scalar_native_lowering_profile(target)` reports exact scope.
- `emit_arm64_scalar_object_with_native_lowering(program, ...)` returns
  bytes and both owner identities after immutable Core admission.
- `build_arm64_scalar_object_with_native_lowering(document, output, ...)`
  performs the same work and publishes to a new path only.

Both emission functions require an explicit target, lowerer manifest path
and its SHA256, and object-container manifest path and its SHA256. The
pins identify the complete manifest file bytes. No caller-supplied
executable, ambient native helper, machine plan or foreign-buffer public
export is admitted. Symlink ancestors are rejected before directory
creation, and custody is rechecked through publication.

## Separate Agent adapter selection

The standalone API does not automatically activate an Agent producer. The
ordinary eleven-tool worker has a separate administrator option documented in
`HIA_AGENT_ARM64_OBJECT_V1.md`. Select an existing Mac or Android object profile
plus all five native-owner fields: the exact owner profile and both complete
manifest path/SHA256 pairs. Installation queries and requests use the same
selection, and both owners must identify the same compiler bytes.

That adapter calls this API; it does not reimplement name resolution, lowering
or object encoding. Its actual emit result reports `hia-native-arm64` and
retains both owner identities and the public builder receipt. The service still
admits Core, marshals original fields and publishes artifacts in Python.
Selection or invocation failures do not fall back to the hosted byte producer.

A selected-owner marker on a Core-admission result is selection metadata, not
evidence that either HIA component ran. Machine-code refinement remains a
separate administrator-selected supplied-object proof, with the original
independent checker, five obligations and bounded owner. ARM evaluation,
adoption, rollback and target execution remain unavailable. The public
standalone profile's `mcp_producer_available: false` still describes that
standalone API; the selected Agent adapter separately reports its availability.

## Separate v2 Core-admission composition

The v1 API and its hosted Core-admission boundary above remain unchanged.
`hepta.hia_arm64_scalar_core_native` is a separate explicit v2 API.
It reuses the existing HIA Core admission component,
`examples/hia_bootstrap/core_admission.hepta`, the unchanged whole-function
lowerer packet and the unchanged HIA object container. It does not contain a
second instruction encoder, SSA traversal, object writer or Core policy.

Build the third image from the same complete-source cold report and identical
compiler bytes:

```sh
python -B tools/build_hia_core_admission.py \
  --compiler /absolute/current/B3.image.bin \
  --cold-report /absolute/current/hia-cold.json \
  --output /absolute/private/core-admission
```

The explicit worker composition uses
`hepta.hia.program.arm64-scalar-hia-lowering-object.v2` and all seven
operator fields documented in `HIA_AGENT_ARM64_OBJECT_V1.md`.
The standalone v2 emit/build functions require that exact active composition;
they do not interpret an ambient environment selector. The v1 emit/build
functions reject the v2 scope. All three manifest, source and image identities
are rechecked through the original loader and before publication. All three
compiler hashes must agree before any semantic or byte entry.

Within v2, strict JSON decoding, canonical snapshots and the finite ARM profile
filter remain hosted. The existing HIA Core admission entry checks the exact
primitive Core. HIA then resolves names, lowers the complete function and wraps
the object. New-path publication and its custody checks are the same mechanical
implementation used by v1.

A current Core observation requires one successful entry after its opaque
checkpoint, exact canonical bytes and all three current identities. It is
invalid after an intervening entry, a refusal or identity drift. The returned
public build receipt retains that original observation. Replaying a request
may revalidate Core under the current selection but returns the historical
receipt unchanged; it does not identify the historical observation as a new
entry or rerun byte production. Core admission is not independent machine
refinement, target execution or whole-worker selfhost.

The dedicated controls are
`tests.test_hia_core_arm64_composition.CoreArm64CompositionSourceTests`
and
`tests.test_hia_core_arm64_composition_native.CoreArm64CompositionNativeTests`.
Actual native controls require
`HEPTA_HIA_CORE_ARM64_COMPOSITION_COLD_REPORT` from the same complete source
and may retain evidence under
`HEPTA_HIA_CORE_ARM64_COMPOSITION_FIXTURE_EVIDENCE`.
They include actual one-request workers, fresh admission observations,
byte-owner/proof replay distinctions, version isolation and a real
sdist/wheel/isolated installed consumer. The existing v1, worker helper,
request/journal/budget/caller-view and scheduling controls remain required.
These definitions do not qualify an untested revision or inherit a parent's
native, cold or supplied-object proof results.

## Qualification boundaries

The source controls parse and render the canonical HIA, compare independent
VM output, exercise whole-packet refusals and exact buffer bounds, and check
the public scope and cold-admission order. The native controls select real
images, retain full packet/output observations, compare 22 target objects,
exercise maximum names/slots/text, and build a real source distribution,
wheel and isolated installed consumer.

CI selects the new component only through
`HEPTA_HIA_ARM64_SCALAR_LOWERING_COLD_REPORT`. It requires complete,
nonempty execution with no skips or other unexpected outcomes.
`HEPTA_HIA_ARM64_SCALAR_LOWERING_DEVELOPMENT_SELECTION` is an explicit
development-only test input and cannot override a requested cold report.
Evidence may be retained through
`HEPTA_HIA_ARM64_SCALAR_LOWERING_FIXTURE_EVIDENCE`.

These are acceptance definitions, not a claim that a new source revision
has already passed them. Each qualification must record its exact source,
compiler, owner selections and original results. Equal object bytes can be
associated with an existing proof only when the complete Core, target,
object and checker identities also match; byte equality alone is not a new
proof or a new target execution.
