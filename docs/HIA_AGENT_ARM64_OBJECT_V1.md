# Hosted ARM64 scalar objects through the Agent worker

This is an administrator-selected object producer within the existing eleven
Agent tools. The worker remains a hosted Python program on Linux. It emits an
object for one fixed target without linking it or executing target instructions.
It is not an ARM selfhost compiler, target-device service, or deployment path.

| `--hosted-scalar-object-profile` | Target | Object format |
| --- | --- | --- |
| `hepta.hia.program.macos-arm64-scalar-object-hosted.v1` | `arm64-apple-macos13` | `MACHO64` |
| `hepta.hia.program.android-arm64-scalar-object-hosted.v1` | `aarch64-linux-android` | `ELF64` |

The administrator must select the same option for installation-manifest queries
and every request. The worker/backend identity binds the installed source and
selected producer, including its target. Tool arguments cannot select an
executable, target, device, or additional backend. The default omits this option
and retains the existing x86-64 producer. Native-helper and selfhost selections
are mutually exclusive with this option; a selected helper environment is
rejected, never cleared to permit a fallback.

## Finite admission and discovery

Use `hia_describe` and read the actual profile manifests and examples. The
accepted Core is primitive `hepta.hia.program.v8`: one function, one block,
zero through six unsigned scalar parameters, one unsigned scalar result, and
at most 64 operations. Types are `u8`, `u32`, and `u64`; operations are `const`,
`int.add.wrap`, `int.sub.wrap`, and `int.mul.wrap`. The existing verifier and
target API enforce type widths, each wrapping operation, return normalization,
export restrictions, and finite bounds. Effects, calls, buffers, structured
input, and machine plans are unsupported.

Create a context using these discovered profiles. Import a supported Core
candidate and request `core_admission` on the Core subject. Emit only
`output_kind: "object"` with canonical lowering. The result includes exactly
the selected `hosted_scalar_object_profile`, `target_triple`, and
`object_format`, with no linker or observed target execution. The original
hosted producer reports `codegen_backend: "hia-direct"`. The separate native
owner option below reports `"hia-native-arm64"`. ARM selection fields are
absent from the default x86-64 producer's result.

## Explicit HIA lowerer and container owners

An administrator can additionally select the existing finite HIA whole-function
lowerer and HIA object container. This requires one of the two ARM object
profiles above and all five worker options below. Supply all five or omit all
five; absent values are omitted rather than serialized as null.

| Worker option | Required value |
| --- | --- |
| `--hosted-scalar-object-owner-profile` | `hepta.hia.program.arm64-scalar-hia-lowering-object.v1` |
| `--hosted-scalar-object-lowering-manifest` | Absolute local lowerer manifest path |
| `--hosted-scalar-object-lowering-manifest-sha256` | SHA256 of the complete lowerer manifest bytes |
| `--hosted-scalar-object-container-manifest` | Absolute local container manifest path |
| `--hosted-scalar-object-container-manifest-sha256` | SHA256 of the complete container manifest bytes |

Use the same options for installation queries and every worker request. The
existing native selections check manifest, source and image custody. Both
manifests must identify the same compiler SHA256 before either component
produces bytes. A selection or invocation failure rejects the request; it
does not select the Python emitter. Native-helper, selfhost, shared-delivery
and execution selections remain mutually exclusive.

The lowerer resolves the original SSA names, allocates slots and frames,
traverses the function and writes all A64 instructions. The second HIA image
writes the complete finite ELF64 or Mach-O64 container. The adapter calls the
existing public dual-owner builder and keeps its actual receipt. Core admission,
packet marshalling, the Agent service and publication remain hosted Python.
The native owner images execute on Linux x86-64; the emitted ARM object is
not executed. This selection does not establish a whole compiler selfhost,
an ARM-hosted compiler, or a new target-execution profile.

Selected-owner `hia_emit` and `hia_verify` results include the exact
`hosted_scalar_object_owner_profile`, `target_triple` and `object_format`.
An emit result also has `codegen_backend: "hia-native-arm64"`. A Core-admission
result's marker records the administrator's selection only: it does not mean
either owner ran or machine code was proved. The independent supplied-object
proof still requires the separate `--hosted-scalar-object-proof-profile`
option. Without that option, only Core admission is available.

The new agent build, retained-object and producer schemas identify this native
owner route separately from the original hosted route. Their records retain
both complete owner identities, the shared compiler SHA256, actual Core/text/
object hashes and the original
`hepta.hia.arm64-scalar-native-lowering-object-build.v1` receipt. Independent
object proof binds those exact retained bytes and both identities. Completed
replay checks the same selection and receipt and does not rerun either owner.
The eleven tool names and their caller arguments do not change.

Read `HIA_ARM64_NATIVE_SCALAR_LOWERING.md` for the fixed packet, bounds,
native loader assumptions and official matching-source build commands.
Its standalone profile retains its standalone scope; MCP availability belongs
to this explicit Agent adapter.

## Explicit v2 composition with native HIA Core admission

The v1 option above retains hosted Core admission. A separate owner version,
`hepta.hia.program.arm64-scalar-hia-lowering-object.v2`,
composes the existing HIA Core admission image with the same HIA lowerer and
container. It keeps one of the two target profiles above and the existing four
lowerer/container path and SHA256 fields. It additionally requires both:

| Worker option | Required value |
| --- | --- |
| `--hosted-scalar-object-core-admission-manifest` | Absolute local Core admission manifest path |
| `--hosted-scalar-object-core-admission-manifest-sha256` | SHA256 of the complete Core admission manifest bytes |

All seven owner fields are required for v2. The v1 profile rejects either Core
field; no selection omits all seven. These are operator options, not new tool
arguments. Installation queries and requests must select the same version and
all three identities. Partial selections, duplicate role paths, other helper
bundles, selfhost delivery/execution selections, and ambient native helper
selectors are rejected. Failure does not select a Python fallback.

The worker admits all three manifest pins and their identical compiler SHA256
before mapping any selected image or entering a semantic or byte owner. Only
the fixed Core-admission, scalar-lowering and object-container factories are
registered in that request's process/thread scope. They do not become a
general helper bundle or authorize scheduling, an extra image or a caller
supplied factory. The v1 public hosted and dual-owner APIs explicitly refuse
an active v2 composition.

Strict JSON decoding, detached input snapshots, finite ARM target-domain
checks, original-field packet marshalling, source custody and publication
remain hosted. The unchanged HIA Core image performs primitive Core
admission. The unchanged HIA lowerer and container own the same bytes as in
v1. This does not port the whole Agent service or turn the Linux x86-64 host
into an ARM-hosted compiler.

Mapping three images and selecting a profile do not mean their entries ran.
A completed v2 Core-admission claim retains an observation of an actual
successful Core entry for that exact canonical input, with all three current
owner identities and their common compiler. The observation has a private
request-scope nonce and invocation ordinal. A failed entry invalidates earlier
success; another input, changed identity or a stale checkpoint cannot supply
a current observation. Core-only verification can call this semantic entry;
it does not call the lowerer's `lower_packet` or container's `wrap`.

The v2 producer, build and retained-object schemas are separate from v1. The
actual public builder receipt is
`hepta.hia.arm64-scalar-native-lowering-object-build.v2`.
It preserves the original Core-admission observation, all three identities,
and the actual Core/text/object digests. The result still uses
`codegen_backend: "hia-native-arm64"`.
The selected-owner marker alone remains selection metadata.

Durable replay validates the original selection, installed source and retained
bytes and returns the original response and observation without relabeling
them as a current invocation. The existing retained-build checks may perform
fresh native Core revalidation; that is distinct from the historical
observation. Replay does not rerun either byte owner or a completed independent
object proof. A request key bound under v1 cannot become a v2 result.

Optional supplied-object proof retains the existing explicit proof profile,
checker, five obligations, owned CLI and original deadlines. Its subject
binds the exact object and Core, all three owners and the original admission
observation. Native Core admission does not replace that machine-code proof.
Evaluation, adoption, rollback, target execution, extra targets and the
eleven caller input schemas remain unchanged.

## Evidence and limits

The retained build receipt binds the Core, context, selected producer, installed
source, actual object bytes, object header, and export/import inventory. It
retains the original public builder receipt and checks source stability.
Ordinary request replay returns the same retained object after checking its
identity; it does not execute or recompile target code. Reusing a request key
under another selected producer is a conflict.

Only Core admission is available as a verification claim. ARM encoding checks,
behavior equivalence, and machine-code refinement are explicitly refused.
This is the default without a separate proof selection. Administrators can
explicitly select the independent supplied-object proof option documented in
`HIA_AGENT_ARM64_OBJECT_PROOF_V1.md`; its distinct backend/validation identity
permits a single finite `lowering_refinement` request after object emission.
The producer option alone and its original qualifications do not enable it.
Neither object inventory nor source-file hashes prove instruction semantics or
the correspondence of CPython's loaded modules. The low-level public API receipt
retains its own API scope; the selected Agent adapter separately describes MCP
availability. No old machine-code proof is relabeled as an ARM proof.

Evaluation, adoption, rollback, and slot execution are unavailable in this
profile. Consuming the emitted object requires a separately authorized native
toolchain and execution procedure. Existing finite platform qualification does
not prove this entire interface, all ARM64 instructions, FP/SIMD, a complete ABI,
Android app delivery, arbitrary devices, or general memory and execution safety.


## Explicit raw Core JSON intake composition (v3)

The separate administrator owner profile
`hepta.hia.program.arm64-scalar-hia-lowering-object.v3`
extends the v2 Core/ARM composition with the existing HIA JSON decoder,
canonicalizer, and native Core-to-HIALOW01 packet owner. It requires thirteen
operator fields: the owner profile, the lowerer/container/Core manifest path
and SHA pairs, and these six additional options:

```text
--hosted-scalar-object-json-decode-manifest
--hosted-scalar-object-json-decode-manifest-sha256
--hosted-scalar-object-json-canonical-manifest
--hosted-scalar-object-json-canonical-manifest-sha256
--hosted-scalar-object-packet-manifest
--hosted-scalar-object-packet-manifest-sha256
```

All six manifests are admitted and their compiler SHA256 values compared
before any image is mapped. Each fixed role uses its original registered
loader, exact source/image/manifest identity and custody checks. The options
are operator configuration, absent from all eleven tool input schemas.
V1 and v2 reject the JSON and packet fields; omitted options retain their
original behavior. Callers cannot substitute an arbitrary seventh owner.

### Two raw artifact callers

Only `HIAAgentService._program` and the Core-JSON import branch of
`HIAAgentService._hia_candidate` open a raw intake scope after the
artifact store captures the exact issued bytes. The original editing gate
runs first; Core is then verified from those retained raw bytes rather than
from the editing gate's materialized dict.

| Stage | Native owner | Original limits |
|---|---|---|
| Editing/API strict decode | JSON decoder | 8 MiB, 262144 nodes, depth 128 |
| Submitted Core strict decode | JSON decoder | 8 MiB, 262144 nodes, depth 64 |
| Canonical UTF-8 serialization | JSON canonicalizer | Same Core node/depth limits, bounded output |
| Canonical detached value bridge | JSON decoder | Same Core limits |
| Primitive semantic admission | Core admission | Existing complete primitive Core contract |

A successful primitive intake records three decoder calls, one canonicalizer
call and one Core call, the raw artifact reference and SHA/length, canonical
SHA/length, stage order, both limits, the actual Core entry observation and
all six selected identities. Packet, lowerer and container entry counts are
zero in this phase. Host value materialization still bridges the HIA decoder
arena to Python. Mapping six images alone does not produce any of these
observations.

A failed scope invalidates the current admission, retains no completed intake
and never retries the hosted JSON parser to obtain a preferred diagnostic.
Public error categories and gate order are preserved; selected-native
diagnostic text is not promised to be byte-identical to default hosted parsing.

This scope does not cover Agent request envelopes, workload/objective JSON,
public dict/list snapshots, assembly parsing, composite normalization, patch
orchestration, FFI buffer allocation, target-domain checks, SQLite, filesystem
publication or operating-system operations. An assembly/patch result does not
inherit a prior artifact's raw intake. In particular, the public v3 builder may
accept a dict or Program that already has a hosted history: it binds all six
selected owners but emits no fictitious raw-intake observation.

### Native packet and object production

After primitive Core admission, the packet owner reads the exact same
canonical Core bytes and constructs the complete HIALOW01 original-name
packet. It is invoked once per emission. The hosted adapter neither serializes
SSA records nor supplies slot indices or instruction commands. The original
finite packet limits remain 8 MiB input, 262144 parser nodes, depth 64, at most
six parameters and 64 operations, names up to 128 bytes, and a 30432-byte packet.

The whole-function lowerer consumes that packet once, resolving SSA names,
slots, frame and complete instruction bytes. The container owner then wraps
the text once for the fixed selected target. The receipt retains the packet
owner identity, input Core SHA/length and output packet SHA/length alongside
the actual object, text and original admission observation. Packet creation
does not itself prove semantic admission, machine-code refinement or target
execution. Host FFI allocation, target checks, object inspection and publication
remain explicit host responsibilities.

### Receipts, replay and proof

The Agent's v3 producer/build/object receipt schemas identify this composition.
An import diagnostic binds its original source artifact; verification and
emission observations bind the actual candidate artifact used in those calls.
These are separate observations even when canonical bytes are equal.

Retained evidence is checked against its own original raw/canonical bytes,
reference and complete current owner selection. Replay retains the historical
scope/ordinal; any fresh Core revalidation is separate. Packet receipt checks
validate the retained identity, input and finite output-length contract without
regenerating the packet. The packet SHA is the original producer's observation:
the service retrieves it from the complete immutable build receipt by its
issued namespace reference, exact kind and full-content digest. The low-level
receipt checker checks its hexadecimal shape, input/owner binding and finite
length; it does not retain or independently rehash packet bytes. A standalone
receipt dict is not independent packet evidence. Actual-entry test traces also
do not establish packet refinement or whole-lowerer correctness.

The request journal's existing backend identity binding, owner/key and conflict
behavior remain unchanged. Packet, lowerer,
container and the independent proof owner are not relaunched for a completed
same-key replay.

The separately selected supplied-object proof still consumes the retained
object and has exactly its original five obligations, original deadline,
retention and terminal requirements. Its artifact binding additionally carries
the original raw intake, six identities and packet SHA/length. These bindings
are not an independent proof of the JSON parser, packet generator or entire
compiler. Encoding checks, behavior equivalence, ARM target execution,
evaluation, adoption and rollback remain unavailable through this object-only
profile.

### Qualification boundaries

Source controls use explicit synthetic metadata and do not count as native
entries. The new matching-cold native class uses all six actual images from one
compiler and retains the two caller observations, public-dict boundary,
ordinary MCP and one-request worker results, original same-key replay and
supplied-object proof evidence. Entry observations bind the packet's actual
canonical input and returned packet to the lowerer's actual input, while
controls prohibit the hosted packet serializer. An explicitly injected packet
adapter refusal is recorded as a refusal control, not a native packet result.

A separate isolated sdist/wheel installation runs the public API, ordinary MCP
and installed one-request worker outside the checkout, refusing imports from
authoring tools/tests. Its two public API objects and two ordinary MCP objects
require four actual packet, four lowerer and four container entries; Core-only
requests and replay do not add any of these entries.

These are test definitions until their exact final source, official generated
catalog/journal/contract, installed resources and matching-cold results are
qualified. No earlier v1/v2, P1 or standalone packet qualification is transferred
to this six-owner v3 composition. The earlier five-owner draft was unexecuted
and supplies no qualification.
