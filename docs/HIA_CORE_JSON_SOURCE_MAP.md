# Original Core JSON source positions

Primitive Core v1–v9 keeps one canonical program. Original JSON positions are
separate metadata keyed by structural function, block, instruction, terminator,
value-definition and value-use paths. They never replace ownership, overflow,
resource-release, effect, target or proof checks.

`hepta.hia_core_api.verify_core(raw, source_name=...)` uses the existing whole
Core checker and attaches original-source locations to an actual refusal.
`verify_core_with_map(raw, source_name=...)` returns the checked program and a
`hepta.hia.core-source-map.v1` document. The input for the latter is immutable
original JSON bytes. The canonical bytes and digest are the same as those
returned by `hepta.hia_program.verify_program`.
The map builder checks the captured wire again and compares its complete
canonical and structured bytes with the supplied Core. A different or manually
forged `VerifiedProgram` cannot bind another program to the source locations.

The hosted `hia verify` and other existing Core-input commands report the same
positions on rejection. Ordinary MCP Core imports publish the accepted map
under the existing candidate diagnostics artifact. Its index has schema
`hepta.hia.core-source-map-index.v1`; pages have schema
`hepta.hia.core-source-map-page.v1`. Read these references using `hia_read`.
Each complete serialized page and index stays within 256 KiB.

## Original positions and native selection

Byte offsets are zero-based UTF-8 offsets with an exclusive end. Lines and
columns are one-based Unicode code points in the original spelling. CRLF is one
newline; lone CR and LF are also newlines. Escaped JSON keys and strings retain
their original source slices. Repeated function or value spellings are resolved
by structural path and occurrence, never by searching a diagnostic message.

The default position export is an optional output of the existing bounded
reference JSON preflight. Its grammar, key comparison and budget checks remain
the same. The ordinary JSON decoder still produces reference values.

The explicit `HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST` selector installs the HIA
position owner with schema `hepta.hia.json-source-positions-native.v1`. Its HIA
source is `examples/hia_bootstrap/json_source_positions.hepta`, deterministically
authored by `tools.generate_hia_json_source_positions`. The author reuses the
existing JSON decoder and its unchanged preflight, Unicode, duplicate-key and
integer algorithms. An 88-byte private node record adds original value and key
boundaries. The legacy decoder's 56-byte record and generated source stay exact.

The native component uses the existing three-buffer ABI on Linux x86-64 LP64.
Its Core-facing bounds are 8 MiB of source, 262,144 value nodes and depth 64.
Python transports the HIA-owned tree and offsets, validates arena ranges and
one-parent ownership through the existing value bridge, and presents file names
and Unicode columns. It does not parse the submitted JSON in that selection.
An empty selector or broken selected position image fails; it does not retry
through the reference parser. A selected native JSON decoder or preflight
without the additional position owner reports the mapping as unavailable.

The existing six-owner Core intake retains its original ordered admission
lifecycle and receipt. Accepted-map replay for that composition is currently
unavailable, including when an additional position owner is supplied. The map
builder detects this before decoding the raw source or entering another owner;
it never reopens a completed native intake through the hosted JSON parser.

## Refusals and scope

The actual checker supplies the primary structural path, preceding duplicate
declaration and related resource names. `hepta.hia.core-diagnostic.v1` retains
that context and the original source artifact. Source spans are carried in the
existing `span` and `related` fields; the original related-value list remains
independently paged. Excessively long refused names use explicit bounded display
prefixes while the original source artifact remains unchanged.

A mapping problem preserves the actual Core refusal and reports its position
failure separately. It never produces an admitted Core digest or execution
authority. Composite elaboration still needs an explicit expansion-origin map;
primitive instruction indices are not guessed onto composite source nodes.
The language registry publishes this exact profile through its generated JSON,
reference documentation and existing MCP discovery resource.

The source and native controls exercise real HIA interpretation, fresh B0/B1/B2
compilation, native calls, original Unicode/CRLF slices, duplicate spellings,
refusal parity and malformed binary position records. The package control builds
an sdist, builds and installs its wheel, then checks the owner and SDK map in an
isolated process with empty executable/import paths and checkout imports refused.
It also rejects missing or changed packaged HIA source after the first load.
These component results do not qualify an entire installed Worker or a general
backend refinement.
