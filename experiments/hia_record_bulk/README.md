# Core function records with a specialized HIA path

[The HIA program](bulk.hepta) recognizes the field sequences emitted by
the assembly reader. Each object checks literal keys and separators,
consumes the complete values, then permutes adjacent field ranges.
The HIA compiler emits checked range copies. Each temporary read borrow
ends immediately after the copy. Fields already in order need no copy.
The input stays immutable throughout the operation.

On a layout miss, the generic bounded HIA parser starts again from the
original frame. It restores the working copy before parsing, including
after a partially reordered child. Both paths enforce the 900,000-byte
input limit, maximum 256 functions and the same compact dialect as the
[original serializer](../hia_workspace_frontend/README.md). Generic objects
are limited to eight distinct fields, keys to 32 bytes and nesting to 32
containers. The fixed shapes lie within those limits. Records retain their
lengths while sorting. The first 8,192 scratch bytes hold the generic
parser frames. A complete reordered payload fits before the size table
at byte 910,000, and its 256 slots fit before the 920,000-byte lower bound.
As in the original command, only a successful count publishes an output.

## Observed behavior

Both the G3 compiler and Agent assembled the ordinary and specialized-only
images independently. The second build changes the single general restart
to a refusal. Both reproduced the [71 real batches](../hia_record_compare/README.md)
covering 2,112 functions. The specialized-only execution establishes that
none needed the generic parser on this corpus.

[The comparison](result.json) also ran the original and new commands on
1,930 controls. The set contains the 75 original cases, 100 typed frames,
99 reversed-key frames, 42 late layout changes, 42 duplicate keys, 786
truncations and 786 single-byte NUL substitutions. The four layout groups
also exercised the specialized-only image. A separate Core VM interpreted
32 controls on the ordinary variant. These fixtures test serialization.
They do not confer semantic admission on their contents.

[The stream replay](stream.json) substituted the new writer in a private
copy of the existing pipeline. It used the assembly corpus from 630afeb
and the 6b03eb1 G3 commands. All 62 workspaces and 256 segment digests
agreed with the original. The trace recorded 856 native calls, no other
compiler and no connections. The [six-way trial](../hia_records_full/README.md)
measured separate algorithm and backend effects. The full backend remains
experimental and this writer does not change the default owner selection.

## Reproduction

Use the clean d4d84c5 tree for ROOT, the absolute directory of the
[original comparison](../hia_record_compare/README.md) for COMPARE and
its completed output for TIMING. Use the G3 executable pair for G3.
Use a checkout containing the workspace stream for STREAM_ROOT, its
four [reviewed commands](../hia_workspace_stream/README.md) for TOOLS
and unused absolute output paths outside all source trees.

```sh
python3 -IB generate.py "$ROOT" | cmp - bulk.hepta
python3 -IB check.py --root "$ROOT" --output "$FRESH" \
    --compiler "$G3/compiler" --agent "$G3/exec" \
    --measure "$COMPARE/measure_records.py" --baseline "$TIMING/0"
bash stream.sh "$STREAM_ROOT" "$STREAM_ROOT" "$TOOLS" "$STREAM_OUT"
python3 -IB audit.py
```
