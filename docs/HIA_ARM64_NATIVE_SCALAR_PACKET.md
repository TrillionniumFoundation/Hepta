# Native finite scalar packet representation

This candidate moves the original-field HIALOW01 packet marshaller into an
explicit HIA image. It consumes immutable primitive Core JSON bytes and emits
the name-preserving packet consumed by the existing HIA scalar lowerer.
The image reuses the existing HIA JSON arena decoder internally. Python does
not parse the program, materialize a field dictionary, serialize names, convert
integer lexemes or assign records during the native packet call.

Semantic Core admission and finite scalar target admission remain separate
requirements. The original lowerer independently validates the packet, resolves
SSA definitions and uses, assigns stack slots and frame layout, and emits A64.
The object container then produces the selected target object. A representable
program with an undefined return is not made semantically valid by this image.

## Qualification and integration scope

Generation, compilation, native calls and installation are separate acceptance
steps. Their results are bound to the exact source manifest, selected compiler
and recorded method; a parent source's results do not qualify this component.
The existing v1/v2 ARM MCP profiles do not select this component. Future
composition must bind its actual input/output, invocation and complete
source/manifest/image/compiler identities. Mapping an image is not an entry
observation.

## Input and output

The native entry uses the existing Linux x86-64 LP64 three-buffer ABI:

| Buffer | Meaning |
| --- | --- |
| Source | Immutable Core JSON bytes, normally canonical bytes from independent Core admission |
| Output | Private JSON key scratch until decoding ends, then the HIALOW01 packet |
| Workspace | Private decoded JSON arena |

The entry requires valid buffers for the supplied lengths, disjoint source,
output and workspace regions, and source bytes that remain stable throughout
the call. The supported Python bridge provides three fresh allocations. These
are caller obligations for the raw pointer ABI, not an arbitrary pointer
sandbox or a guarantee against concurrent external modification.

The limits remain 8 MiB, 262144 nodes and depth 64. The wrapper allocates buffers
using the existing decoder arena formula and the unchanged packet bound.
The HIA entry sets its own parser limits; caller workspace contents cannot
select a broader profile. No foreign object materialization occurs in the
packet entry.

The representation covers primitive v8, one effect-free function and entry
block, up to six u8/u32/u64 parameters, one scalar result, and up to 64 const or
wrapping add/subtract/multiply operations. It preserves original names. Optional
exports must name the single function; optional scalar return_loans must contain
one null. It does not accept trusted slot IDs or encoded instructions.

The unchanged HIALOW01 format uses a 192-byte header and 432 bytes per parameter
or operation, at most 30432 bytes. Each name occupies a 128-byte slot. Reserved
words and padding are zero. Decimal integer lexemes are checked for uint64
overflow before accumulation, including exact 18446744073709551615, and then
against the selected u8/u32/u64 width.

The wrapper returns only the bounded packet prefix from a successful entry and
checks source bytes and the output header. Parser scratch may change during a
refusal; no general unchanged-private-buffer claim is made. The initial
output-size check precedes parsing. Refusal returns no packet and cannot reuse
previous success.

## Selection and build

Use tools/build_hia_arm64_scalar_packet.py with the exact current-source cold
report and B3 compiler. The common builder checks the complete source identity
and matching fixed-point compiler before creating output. The manifest schema
is hepta.hia.arm64-scalar-packet-native.v1, with exactly:

- schema
- source_sha256
- image_path
- image_sha256
- compiler_sha256

Arm64ScalarPacketSelection checks the exact raw manifest hash and ordinary
selected source/image files, uses the existing native loader, and retains file
identities. It does not select an alternate marshaller from the environment.
An operator-selected trusted image is not a proof certificate.

The authoring generator uses the repository Builder to create
examples/hia_bootstrap/arm64_scalar_packet.hepta. The runtime algorithm resides
in that HIA program, compiled by the matching native HIA compiler. Python still
provides authoring, build orchestration, loading, allocation and receipt work.

## Required acceptance

The six native controls require a matching-source cold report. They compare the
original 11 scalar fixtures with the existing marshaller, then require both
target objects, their text and frame results to match independent producers.
Actual Core, packet, text and 22 object files are retained from those same
invocations for readback. Retained packet/JSON and byte-owner implementations
are forbidden while the candidate calls run.

Further cases cover maximum names and records, zero-operation identity, the
optional scalar loan declaration, exact uint64 values and escaped identifiers;
duplicate keys, invalid Unicode, node/depth/byte limits, invalid shapes and
constants; refusal after success; initial output bounds and manifest drift.
An undefined-return case explicitly separates representation from Core and
lowerer admission. No ARM target is executed and no machine-refinement proof or
performance result is claimed.

Official metadata generation must add the new HIA source and supporting files
to current source and installed resource sets, regenerate the contract, and
check idempotence. No new closure count or successful native result is assumed.
