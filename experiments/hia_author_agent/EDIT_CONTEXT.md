# Review the context of an instruction before editing

[edit_context.py](edit_context.py) joins the [native def-use
reader](DEFUSE.md) with the existing hosted Core edit query. It takes
a function and output name for each selected instruction, locates the
owning block, then produces an editable template. A selection has one
to three field names from `op`, `args` and `attrs`.

## Run

Start from [the local editing setup](LOCAL_EDIT.md). Set `OUT` to the
directory containing the pinned `defuse` executable. The commands use
the fixed [586d7e1 package](https://github.com/TrillionniumFoundation/Hepta/tree/586d7e1678220e7e73c0de4fb0be21a01cb29757).

```bash
set -euo pipefail
python3 -IB edit_context.py "$ROOT" "$OUT/defuse" context-example.sites.json \
    < local-example.hia.inc | cmp - context-example.json
python3 -IB local_edit.py "$ROOT" "$LOCAL/local_edit" local-example.edits.json \
    < local-example.hia.inc | cmp - local-example.json
```

The [selection](context-example.sites.json) requests three instructions.
The [context](context-example.json) returns `sites` in request order.
Each `source_line` includes the original comment. A native definition
specifies the instruction index, output slot, type and original byte
range. The hosted source map and Core must agree with all observed
definition and reference positions.

The `view` field is a deduplicated display for review. Use the original
assembly as the source for editing. The display can include dependency
and consumer instructions, a terminator, affected successor regions
and callee signatures. The context is bounded by the existing batch
query limits. A refused query never produces a partial display.

| Request site | Output | Selected fields | Example update |
| ---: | --- | --- | --- |
| 0 | `result` | `args` | `["y","total"]` |
| 1 | `one` | `attrs` | `{"value":19}` |
| 2 | `total` | `args`, `op` | `["y","one"]` and `int.sub.wrap` |

For your own source, start with `template.edits` and replace the current
values inside each `changes` object. Keep the order, field sets and
selectors. The [filled example](local-example.edits.json) produces the
[preview](local-example.json). Pass the context's `source_sha256` to
`local_edit.py --source-sha256`. Check that the preview's
`batch.query_sha256` equals the context's `query_sha256`.

The query digest binds the selected Core view. Two different assembly
spellings of the same Core can share a query digest. The source digest
binds the exact spelling, whitespace, line endings and comments. The
runtime extension checks both identities before returning a
context-bound preview. Neither digest establishes behavioral
equivalence. Local editing always requires fresh whole-module admission.

## Reproduce the checks

```bash
args=("$ROOT" "$OUT/defuse" "$LOCAL/local_edit")
python3 -IB qualify_context.py "${args[@]}" | cmp - context-controls.json
python3 -IB context_corpus.py "${args[@]}" --jobs 3 | cmp - context-586d7e1.json
```

The corpus command accepts `--inputs "$INPUTS"` for a separate frozen
source tree. The default matrix directory is the sibling `hia_agent_audit`.

The [controls](context-controls.json) include eleven complete
context, edit and re-query cycles and nine refused requests. They
exercise both assembly versions, a two-result call, equal result names
in different functions and a condition whose successors reach a common
block. In that case the displayed context includes all three downstream
blocks.

The [corpus driver](context_corpus.py) prefers smaller functions,
scans operations in reverse order inside each block, and tries up to
sixteen candidate instructions per source. It changes a constant or
exchanges two different arguments of wrapping addition or multiplication.
The test requires the identical Core query at read and preview time,
independent read and write checks, exact restoration of the source, and
an unchanged byte stream outside the selected tokens. It loads and
executes none of the submitted programs.

[The first pass](context-586d7e1.json) finds an admitted query and
preview for 554 files. The [continuation](context-remaining-586d7e1.json)
checks its receipt identity, reproduces the first sixteen refusals and
continues in the same order for `examples/hia_selfhost_capacity/live/inline.hepta`.

```bash
python3 -IB context_remaining.py "${args[@]}" | cmp - context-remaining-586d7e1.json
```

The first 25 locations in that file reach their own block through a
cycle. The bounded query requires a full-module view at such locations.
The 26th choice, `token` in `paste`, passes unchanged query limits.
The combined coverage is one checked edit per source across 483 v1
files and 72 v2 files. This does not imply every possible edit in
each module has a bounded view.
