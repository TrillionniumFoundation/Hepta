# Inspect and edit a complete HIA module

A [bounded editing context](EDIT_CONTEXT.md) can refuse an operation
whose block is on a cycle. [whole_context.py](whole_context.py) gives
the caller an explicit second option. The requested view includes the
entire original source. The bounded interface keeps its original
limits and refusals.

## Inspect and preview

Use [the context setup](EDIT_CONTEXT.md). The sample is a loop
increment in [whole-example.hia.inc](whole-example.hia.inc). To
inspect a different location, specify its function, output name and
fields in the same format as the [selector](whole-example.sites.json).

```bash
set -euo pipefail
python3 -IB whole_context.py "$ROOT" "$OUT/defuse" whole-example.sites.json \
    < whole-example.hia.inc | cmp - whole-example.view.json
python3 -IB whole_context.py "$ROOT" "$OUT/defuse" whole-example.edits.json \
    --editor "$LOCAL/local_edit" < whole-example.hia.inc | cmp - whole-example.preview.json
```

The [view](whole-example.view.json) includes each selected operation,
the definition observed by the native reader and host, the full Core
digest, and a `cfg_cycle`. This list gives one shortest nonempty static
control-flow path from the block back to itself. The example path is
`body`, `test`, `body`. An empty list means no such path. Static edges
do not establish feasibility.

Copy the template and replace the field values in each `changes`
object. Keep both digests and the order of the 1 to 16 selections.
The [filled template](whole-example.edits.json) exchanges `value` and
`one` at the definition of `next`. The [preview](whole-example.preview.json)
retains the inline comment and gives the changed bytes and their inverse.

The view digest binds the complete displayed source and selected
fields. A bounded query digest cannot authorize this edit. The driver
repeats inspection, then sends an indexed operation patch to the
hosted Core verifier. A separate construction with only the declared
changes must verify to the same entire canonical module. The public
interface must stay unchanged. The native text editor projects the
change and restores every original byte on inverse application. A
fresh assembly of the candidate must agree with the intended Core.

These checks allow deliberate behavior changes. Use the separate
[commutative operation checker](COMMUTE.md) for its supported
identities. No command runs the submitted program or saves changes
to any source.

## Reproduce checks

Build the [commute operator](COMMUTE.md) for the sample law checks.

```bash
args=("$ROOT" "$OUT/defuse" "$LOCAL/local_edit")
python3 -IB qualify_whole.py "${args[@]}" "$COMMUTE/commute" | cmp - whole-controls.json
python3 -IB whole_corpus.py "${args[@]}" --jobs 3 | cmp - whole-586d7e1.json
```

The [controls](whole-controls.json) cover eight loop swaps in v1 and
v2 across Core versions 6 through 9. Each one preserves the original
bounded refusal and gets a separate commutativity check. Four acyclic
edits give the same text and Core under both scopes, including a
second call result and same-name values in different functions.
Sixteen invalid requests are refused.

The [corpus driver](whole_corpus.py) scans all 555 sources in the
frozen input matrix and replays the selections from both bounded
passes, ending at the first admitted position or the original search
budget. For a separate input tree supply `--inputs DIR`.

| File | Reproduced refusals | Whole-module previews |
| --- | ---: | ---: |
| `examples/hia_author_kit/framer.hepta` | 10 | 10 |
| `examples/hia_function_author/assemble.hepta` | 4 | 4 |
| `examples/hia_selfhost_capacity/live/inline.hepta` | 25 | 25 |
| `experiments/hia_workspace_frontend/batch.hepta` | 4 | 4 |

The [receipt](whole-586d7e1.json) records a nonempty static cycle
and a valid whole-module preview for all 43 previously skipped
positions. The count covers the attempted locations only. It does
not bound the number of cyclic operations elsewhere in the corpus.
