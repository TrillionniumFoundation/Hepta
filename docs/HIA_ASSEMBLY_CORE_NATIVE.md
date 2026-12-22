# Native assembly-to-Core frontend

`examples/hia_bootstrap/assembly_core_frontend.hepta` parses `hia-asm.v1`
and `hia-asm.v2` into explicit primitive Core JSON and records positions in the
original UTF-8 source. Its syntax covers the public v6/v7/v8/v9 assembly
surface. The existing whole-program Core verifier admits the resulting
representation: types, effects, ownership, calls and control-flow checks retain
their existing authority.

The image is an explicit Linux x86-64 native helper. An administrator can select
it for the ordinary `hia_candidate` assembly import through the existing pinned
helper bundle. Unselected callers keep their existing frontend. Discovery
reports the selected owner and the exact source, image and manifest hashes.
The separate four-image native stdio frontend keeps its own profile and gates.

## Build and select

Use an unchanged current checkout and a new output path for each build:

```sh
python -B tools/replay_hia_selfhost_cold.py --output /absolute/cold.json
python -B tools/build_hia_assembly_core_frontend.py \
  --compiler /absolute/cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /absolute/cold.json \
  --output /absolute/assembly-core
```

The builder requires the original complete cold qualification and exact current
source inventory. It checks source, compiler and cold-report bytes again before
publishing the helper manifest. Its output does not activate a running service.
The cold replay retains its original 180-second qualification and 3-second
cleanup limits.

Add this entry to an operator-owned `hepta.hia.native-helpers.v1` bundle:

```json
{
  "selector": "HEPTA_HIA_ASSEMBLY_CORE_MANIFEST",
  "manifest_path": "/absolute/assembly-core/manifest.json",
  "manifest_sha256": "<SHA-256 of the exact manifest bytes>"
}
```

Use the bundle's existing target/ABI contract from
`hepta.hia_native_helpers`, then supply both worker arguments:
`--native-helpers-manifest /absolute/bundle.json` and
`--expected-native-helpers-sha256 <SHA-256 of the exact bundle bytes>`.
The existing Runtime adapter remains responsible for MCP negotiation and
process ownership. The worker's one-request stdio envelope is not a new MCP
transport. A bare environment selector cannot activate this public frontend.
An empty selector, changed helper input, incompatible syntax budget or changed
selection is refused without invoking the reference assembly parser.

## Deterministic language behavior

The native image recognizes explicit function signatures, effects,
`return_loans`, typed values, block parameters, instructions, attributes and
terminators. v2 comments outside strings, typed constants, typed calls and entry
`(*)` expand deterministically. The image does not infer ownership, insert
cleanup, repair programs or select optimization plans.

Both original input and canonical v1 expansion must meet the existing source
limits. In particular, a small v2 source whose repeated `(*)` expansions exceed
the canonical limit is refused. JSON normalization counts decoded Unicode,
escaped control characters and negative zero consistently with the public
canonical renderer. Attribute JSON retains strict duplicate-key, depth, node
and literal checks.

| Boundary | Limit |
| --- | --- |
| Input source | 1,048,576 bytes |
| Original/canonical lines | 16,384 split lines |
| Original/canonical line length | 16,384 bytes |
| Functions / blocks / operations | 256 / 4,096 / 16,384 |
| List items / attribute nodes / attribute depth | 256 / 2,048 / 16 |
| Output Core representation | 8,388,608 bytes |
| Base workspace | 65,536 bytes |
| Position workspace | Base plus `128 * (source_bytes + 1)` bytes |

The position records are ordered little-endian 16-word records. Their paths,
structural indices, spans, values and original function/block names are produced
by HIA. `hepta.hia_assembly_source_positions` mechanically expands these into
the existing source-map dictionaries using a single UTF-8 coordinate index.
It does not parse assembly or grant semantic admission. Escaped returned-loan
strings retain the actual native list index and the exact original span.

The current position record protocol is explicitly
`hepta.hia.assembly-position-record.v2`. It keeps the 128-byte little-endian
layout and the existing path codes. Kind 14/path 27 records the attributes
expanded from a v2 short constant or call. Function-reference records also
permit the existing decoded-JSON value flag, retaining escaped member/value
spelling in the original span. An explicit empty `{}` has no attributes node
because it contributes no attribute to admitted Core; its instruction span
still includes those original bytes. These additions change position metadata,
not syntax, Core values, source limits or the compiler ABI.

`canonicalize_assembly(source, source_name="input.hepta", include_provenance=True)`
uses the selected parser and renderer for both original and canonical text.
Its `hepta.hia.assembly-normalization-provenance.v1` document joins the complete
admitted Core path inventory to both actual maps. Missing, duplicate or extra
paths and inconsistent bindings refuse the provenance result. The host joins
and presents records; the native parser produces their positions. The default
migration result and the outer `hepta.hia.assembly-source-map.v1` fields stay
unchanged. Native source/image/manifest pins must match this record producer;
an older pinned image is not relabelled as the current producer.

## Qualification and scope

The native tests compare checked-in assembly examples and the original public
frontend, preserve structural and loan-refusal positions, exercise malformed
UTF-8 and strict JSON controls, and check source/output/workspace boundaries.
They also run v2 through the native Core frontend, native Core-to-assembly
renderer and selfhost compiler and execute the emitted u8 function on all 256
inputs. Ordinary tool calls test discovery, both assembly formats, complete
source-map pagination and semantic refusal with the hosted assembly parser
disabled. A separate worker process reopens that durable context and imports a
v2 candidate with pinned worker/backend/catalog/helper identities and the
hosted assembly parser disabled again.

CI admits a completed matching current-source cold compiler before running the
exact ten native tests; all tests must finish without skips or expected
failures. The 17 independent position-decoder controls run in the source job.
The original eight-test native v2 gate remains separate and unchanged. A local
`HEPTA_HIA_ASSEMBLY_CORE_DEVELOPMENT_COMPILER` selection is a development
observation and does not constitute a fresh cold qualification.

The eight original normalization controls from the fixed main source also run
through both selected native images, with the host parser and renderer forbidden
and actual native calls required in every test. They cover short-form expansion,
escaped JSON call members, empty attributes, repeated values, loans, branches,
complete mapping identities and the original malformed-map refusals. Their
separate CI step requires its own matching current-source cold admission.

This frontend replaces assembly syntax handling in the selected ordinary
candidate path. Core verification, source-map presentation, artifact storage and
the service/process owner retain their disclosed implementations. The complete
module pipeline's Core-only import contract is unchanged. General backend
refinement, whole-worker self-hosting, universal safety, cross-platform frontend
execution and performance superiority are not established by these tests.
