# Original JSON positions through existing object maps

The explicit source-span APIs connect original UTF-8 JSON values to the existing
composite, module and composite/module object maps. Core admission, native graph
resolution, interface rules and machine emission keep their existing authority.

## Public Core APIs

| Function in hepta.hia_core_api | Original text |
| --- | --- |
| emit_composite_machine_with_source_spans | Composite JSON |
| emit_module_workspace_machine_with_source_spans | Typed workspace JSON |
| emit_composite_module_workspace_machine_with_source_spans | Workspace JSON and composite JSON by integer module index |

Pass exact original str or bytes. Dictionary or VerifiedProgram input cannot
supply original positions. Workspace calls retain the explicit native graph
owner and target arguments; the combined call also takes composite_sources.
Optional source_name and composite_source_names are display labels, never paths
to open. The previous structural mapping APIs remain unchanged.

~~~python
from pathlib import Path
from hepta.hia_core_api import emit_composite_machine_with_source_spans
raw = Path("program.composite.json").read_bytes()
image, mapping = emit_composite_machine_with_source_spans(
    raw, source_name="program.composite.json")
~~~

## Reading a companion map

object_map retains the complete original mapper result, bound by
object_map_sha256. Its machine locations remain x86-64 ELF64 ET_REL section and
object-file offsets. Each source_maps entry binds an original document's digest,
byte length, label and requested value spans. Source IDs distinguish workspace,
composite and composite:<module-index>.

Each links row names an object_map_path JSON pointer, a source_id, source_paths
and related_source_paths. instruction_origin links existing instruction rows;
source_operation also retains source operations that emit no primitive code.
Shared synthetic helpers retain all related occurrences without an invented
single source origin. Module linking and object emission each occur once.

| Coordinates | Meaning |
| --- | --- |
| byte_start, byte_end | Zero-based UTF-8 offsets; exclusive end |
| line, end_line | One-based lines separated by original LF |
| column, end_column | One-based original Unicode code points; exclusive end |
| JSON pointer | Decoded keys with ~0 / ~1 escaping and canonical array indexes |

A span covers the complete JSON value token, including container delimiters,
and excludes surrounding whitespace. CRLF bytes are preserved. Escaped spellings
retain their original lexical width. Repeated values have distinct occurrences.

The observer retains only requested locations. It uses a pointer trie and
bounded lexical traversal: 8 MiB per source, the existing structural depth/node
limits, 8 MiB total selected composite text, and 8 MiB per complete companion.
Malformed UTF-8/JSON, duplicate decoded keys, nonfinite values, absent or invalid
pointers, unavailable original text, mismatched digests and exceeded bounds
refuse. Lexical positions grant no semantic admission or execution authority.

## Scope and verification

These explicit hosted APIs retain the existing closed-provider and target
domains. They add no source syntax, nominal linking, open composite imports,
package resolver, MCP producer format or target ABI. Shared-library, relocated
and loaded addresses remain separate work. The original mapper's normalization
and object observations are preserved; backend refinement is not established.

~~~sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_json_source_spans
~~~

The source and native workflow stages select their corresponding test classes.
The tests cover UTF-8, CRLF, multiline values, escaped keys, bounds and refusals,
actual single graph/emitter invocations, original object-byte equality, erased
operations and shared synthetic origins. Release and device qualifications
remain bound to their own exact source revision and complete acceptance gates.
