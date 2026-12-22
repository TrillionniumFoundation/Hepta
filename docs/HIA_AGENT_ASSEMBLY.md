# HIA assembly, canonical Core and source locations

## Explicit v2 authoring

The public frontend accepts explicit hia-asm.v1 and hia-asm.v2 for primitive
Core v6/v7/v8/v9. Rendering always produces canonical v1 text and rechecks exact
canonical Core byte equality. The v1 grammar keeps its existing meaning.

The v2 header enables hash comments outside JSON strings, entry-block parameter
copying with (*), typed constant literals (three:u8 = const 3), and typed direct
calls (result:u8 = call helper(x)). Only the explicitly named entry block may
copy parameters. Types, overflow modes, ownership changes, release operations,
effects and returned-loan origins remain explicit. Original and expanded text
both obey the existing finite byte and line limits.

These conveniences use the hosted frontend. The native selfhost compiler
continues to receive canonical v1 text after public admission.

## Exact source maps and migration

assemble_program_with_map returns admitted Core plus an independent source map
binding original UTF-8 bytes and canonical Core. It records function/block IDs,
operations, value definitions and uses, branch and short-call references, and
returned-loan origins. Expanded parameters link to their formal definitions.
Columns are one-based Unicode codepoints; UTF-8 byte offsets are zero-based and
end-exclusive, preserving CRLF. Checker context provides exact error locations
and related live borrows; diagnostic text is not parsed to guess a location.

Ordinary Agent imports publish every map node through immutable bounded pages
and expose the index in the candidate diagnostics artifact. The declared import
format must match the source header. Selected Typed and complete producers keep
their independently declared formats.

canonicalize_assembly re-admits input and canonical text, requires exact Core
byte equality, and binds both sources and the Core schema/digest in a migration
receipt. It does not implicitly change a Core feature version. Future semantic
migrations require a separately checked behavioral relation.

HIA_LANGUAGE_REGISTRY.json and HIA_LANGUAGE_REGISTRY.md are generated from the
live grammar, opcode, target and proof declarations. HIA_MCP_SCHEMA_PROJECTION.json
preserves the exact installed tool schemas.

## Canonical v1 assembly

# Compact HIA assembly for Core and Agent authoring

`hepta.hia_agent_assembly` provides a deterministic spelling of primitive HIA
Core. It changes representation, not arithmetic, ownership or execution rules.
The complete translated document passes `verify_program`. No high-level source
language or migration frontend is used or installed.

The accepted primitive text schemas are v6, v7, v8 and v9. Select v9 explicitly
for `buffer.load.u64.le`, `buffer.load.u64.be`, `buffer.store.u64.le` and
`buffer.store.u64.be`; their whole-range, endian and effect rules are defined in
[the word-memory contract](HIA_WORD_MEMORY_V9.md). Target producers and proof
profiles have separate support bounds, which must be read from the selected
installation before emission or verification.

## Explicit syntax

```text
hia-asm.v1 hepta.hia.program.v8 sum_core
fn sum(a:u32,b:u32) -> (u32) effects() entry(entry)
block entry(a:u32,b:u32)
  answer:u32 = int.add.wrap(a,b)
  ret(answer)
end
```

The same complete program in Core JSON is:

```json
{
  "schema": "hepta.hia.program.v8",
  "module": "sum_core",
  "functions": [
    {
      "name": "sum",
      "params": [
        {
          "name": "a",
          "type": "u32"
        },
        {
          "name": "b",
          "type": "u32"
        }
      ],
      "returns": [
        "u32"
      ],
      "effects": [],
      "entry": "entry",
      "blocks": [
        {
          "id": "entry",
          "params": [
            {
              "name": "a",
              "type": "u32"
            },
            {
              "name": "b",
              "type": "u32"
            }
          ],
          "ops": [
            {
              "op": "int.add.wrap",
              "args": [
                "a",
                "b"
              ],
              "out": [
                {
                  "name": "answer",
                  "type": "u32"
                }
              ],
              "attrs": {}
            }
          ],
          "term": {
            "op": "ret",
            "values": [
              "answer"
            ]
          }
        }
      ]
    }
  ]
}
```

Blocks use `id`, `params`, `ops` and `term`. Instructions use `op`, `args`,
`out` and `attrs`; `out` contains named typed values and is `[]` for an
instruction without results. Empty lists and attribute objects remain explicit.
The entry block repeats the function parameters in names, types and order.

`hia capabilities` identifies this document and `HIA_PROGRAM.md` in the actual
checkout or installed package, including their byte hashes. The command
`hia catalog --schema hepta.hia.program.v8` supplies the exact-version object
fields and this complete example. Core JSON examples are versioned independently
of the existing v6/v7/v8 assembly targets; discovery does not grant admission or a
native execution ABI.

Use `assemble_program` and `render_assembly` from the actual local module for the
versioned grammar and complete roundtrip. Functions declare all parameters,
results, effects and entry blocks. Blocks declare explicit typed parameters,
ordered operations and a terminator. Operands, results, branch arguments and
resource origins remain typed and named. Attributes, when required by an opcode,
are explicit JSON objects. A syntax spelling is never a substitute for complete
Core admission.

Primitive v8 function headers may declare `return_loans(["input",null])` for
borrowed results. Contracts identify original formals; absence and an explicit
contract are different. Mutation, owner moves/drops, initialized byte ranges,
loan endings and control-flow joins retain their Core rules. Unsupported types,
operations or capacity must be rejected, not interpreted under a different
schema or a producer-selected ABI.

## Agent import and editing

Discover current catalog/profile identities and references with `hia_describe`.
Retain authored text with `hia_artifact` using the schema's UTF-8 source form.
For `hia_candidate`, use the returned complete artifact reference with explicit
`hia-asm.v1` import format. Artifact retention and verified Core admission are
separate operations. Core JSON import likewise uses an artifact reference and
its explicit format; an inline object is not a replacement for that contract.

For local hosted use, the installed `hia` entry provides `import-assembly`,
`render-assembly`, `verify`, `edit-query`, `edit-apply` and object `build` commands.
Consult the actual command help for argument/field names. Edits bind the exact
source snapshot and revision; stale or invalid candidates publish no changed
program. Every accepted edit undergoes complete Core verification.

A request key identifies an actual operation, not a retry counter. After a known
rejection, changed arguments require their proper new identity. After acceptance
or an unknown outcome, observe the original operation rather than inventing a
new key to replay it. Profile, worker, source and catalog identities are distinct;
copy their actual returned values and administrator pins.

### Core JSON rejection details

An ordinary Core JSON verification refusal uses the existing
`error.details_artifact` reference. Read it with `hia_read`. Its
`hepta.hia.core-diagnostic.v1` document binds the original source artifact, bytes
and digest; `diagnostic.core_location` retains the checker's structural context.
Primitive Core JSON paths are mapped to original byte, line and column spans by
the existing reference JSON traversal or an explicitly installed HIA position
owner. The existing `related` field contains related definition spans, while
`diagnostic.core_related_values` contains reported
value names. The top-level `core_related_values` record gives the inline count,
total count, completeness and immutable page references. Pages use
`hepta.hia.core-diagnostic-values.v1` and preserve the original value order.
See `HIA_CORE_JSON_SOURCE_MAP.md` for the native position ABI, accepted-map pages,
CRLF and Unicode columns, and the explicit composite-expansion boundary.

The existing 16-item inline and 256 KiB page/index bounds apply. An excessively
long rejected identifier has an explicitly marked display prefix; the original
input remains available through its source artifact. No admitted Core digest or
execution authority is issued by a refusal. Top-level error codes, phases,
request replay and the tool catalog remain unchanged. Complete and Typed
producers reuse this publisher only for an existing `HIAProgramRejected` from
their Core boundary; graph and selection errors without that context retain
their previous behavior.

## Native and host boundaries

The selfhosted compiler admits a documented bounded assembly profile. The native
stdio application implements `capabilities`, `verify`, `compile`, `render-assembly`,
`assemble` and `check-assembly`
with explicit flat/ELF/executable build profiles. That is not native Agent editing
or persistence. Hosted authoring, artifact capture, JSON transport, hashing,
authorization, SQLite and durable recovery remain host-owned until independently
replaced and qualified. See the repository reference
[HIA-native Agent stdio entry](HIA_AGENT_STDIO_NATIVE.md) for the command-specific
input/output and profile contracts.

The installed package carries this actual discovery document as a source-bound
resource. Missing resources or an altered administrator source identity must not
fall back to cwd, HOME or a different checkout. A passing representation test or
finite native witness is not general native-only delivery or production approval.
