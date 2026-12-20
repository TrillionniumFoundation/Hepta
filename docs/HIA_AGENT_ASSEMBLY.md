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
of the existing v6/v7/v8/v9 assembly targets; discovery does not grant admission or a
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

## Hosted structured diagnostics and exact source edits

`diagnose_assembly(source)` and default `hia check-assembly` keep the existing
`hepta.hia.assembly-diagnostic.v1` result and error strings. Hosted Python
callers can opt into `diagnose_assembly_detailed(source)` for
`hepta.hia.assembly-diagnostic.v2`. Both run the same parser and complete Core
verifier; neither creates a native artifact or a safety certificate.

The ordinary hosted CLI exposes the same opt-in interfaces:

```bash
python -m hepta capabilities
python -m hepta check-assembly program.hepta --diagnostic-version v2
python -m hepta check-assembly program.hepta --edit-request edit.json
```

`hia capabilities` publishes the exact commands, result schemas, request schema
and bounds at `authoring.assembly_tools`. The detailed diagnostic and edit options
are mutually exclusive. The default and explicit `--diagnostic-version v1`
produce the original report. Diagnostic checks exit 0 on acceptance and 1 on
rejection; malformed CLI arguments, unreadable inputs or rejected edit requests
exit 2. A successful edit exits 0 and prints the checked source and result JSON.
It does not write the input, an output file or a native artifact.

```python
from hepta.hia_agent_assembly import (
    diagnose_assembly_detailed, apply_assembly_edit,
)

report = diagnose_assembly_detailed(source)
# For an observed syntax error, choose the replacement explicitly.
span = report["diagnostic"]["source_span"]
edited = apply_assembly_edit(
    source,
    expected_source_sha256=report["source_sha256"],
    start_byte=span["start_byte"],
    end_byte=span["end_byte"],
    replacement=explicit_replacement,
)
checked_source = edited["source"]
```

For `--edit-request`, serialize exactly this request object as JSON, using the
actual report and the caller's explicit replacement:

```python
request = {
    "schema": "hepta.hia.assembly-edit-request.v1",
    "expected_source_sha256": report["source_sha256"],
    "start_byte": span["start_byte"],
    "end_byte": span["end_byte"],
    "replacement": explicit_replacement,
}
```

Callers must first check `accepted`, `diagnostic.phase` and whether a span is
present. A successful report has `diagnostic: null`. Input encoding or source
budget failures can lack a source hash or span. The example above applies to
a syntax report that actually contains both; it does not select a repair.

| v2 diagnostic field | Contract |
| --- | --- |
| `code`, `message`, `phase` | Original refusal identity and text; `syntax` or `core_verification` |
| `source_span` | Half-open `start_byte`/`end_byte` offsets in the exact UTF-8 source, plus 1-based start/end lines and columns |
| `line`, `column` | Start of that span when available; columns count Unicode code points, with a tab counting as one |
| `location_precision` | `token`, `field`, `line` or `eof`; JSON errors currently identify the attribute field, not a guessed JSON token |
| `context` | Parser-observed function, block, result value(s) and field; unknown names are `null`, and an unknown result list is empty |
| `expected`, `actual` | Known syntax expectation and the exact selected source text; an insertion point has empty actual text |

Byte offsets include original CRLF line endings, indentation and Unicode
encoding. They must not be treated as character indices. `source_sha256` binds
all original source bytes, including trailing whitespace. A single known result
is also available as `context.value`; multiple named results use
`context.values`. Context describes parsed syntax, not inferred types or loans.

Core semantic errors retain their original error code/message and have no
invented span, function, expected/actual type or borrow origin. Those fields
require future location-bearing observations from the Core checker. The source
parser cannot reliably recover them from a cross-block error string. This v2
interface does not claim that missing semantic diagnostic work is complete.

`apply_assembly_edit` is a pure hosted API. The caller supplies the original
source, its exact expected hash, an ordered UTF-8 byte span, and explicit UTF-8
replacement text. A changed snapshot, invalid span or incomplete code point is
rejected. Bytes outside the selected interval are preserved exactly. The
candidate must pass the full source bounds, parser and whole-program verifier
before a `hepta.hia.assembly-edit.v1` result returns its source and Core hash.
Failed edits return no edited document and write no file. The API does not infer
renames, schema changes, casts, cleanup or resource origins; it does not claim
that an otherwise valid edit preserves the caller's functional specification.

These APIs and CLI opt-ins belong to the Python host bridge. The existing
15-action inventory, default argument namespace and legacy help bytes remain
unchanged; the new options are documented in capabilities and this source-bound
document. When `HEPTA_HIA_CLI_MANIFEST` selects the frozen native CLI profile,
that parser retains ownership and rejects these unsupported options without a
hosted fallback. No native stdio command, MCP tool, deployment authorization or
selfhosting claim is added. Existing MCP Core edit operations retain their
independent snapshot and admission rules.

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
