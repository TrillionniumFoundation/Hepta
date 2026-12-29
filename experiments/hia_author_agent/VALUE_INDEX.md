# Index all HIA value references across multiple modules

Two standalone HIA commands cover a batch of independent assembly
sources. `value_index` emits every typed binding and its exact source
references as a compact binary table. `defuse_many` prints the readable
locations for a single function and value name across the same batch.
The file ordinal separates modules even when their module names, functions
and value spellings are identical.

## Build and try it

Use the trusted Linux x86-64 environment from [DEFUSE.md](DEFUSE.md).
`ROOT` holds the pinned Hepta package and parser. `F` is the FRAMES
compiler and `OUT` is the existing single-query build directory.
Pick two fresh private directories `IDX` and `MANY`. Run from here.

```bash
set -euo pipefail
bash value_index.sh "$ROOT" "$F" "$IDX"
bash defuse_many.sh "$F" "$OUT" "$IDX" "$MANY"
emit_frame() {
    printf '%07d\n' "$(wc -c <"$1")"
    cat "$1"
    printf '\n'
}
{
    printf 'uses seek source\n'
    emit_frame rename.hepta
    emit_frame "$MANY/defuse_many.hepta"
    emit_frame "$MANY/defuse_many.hepta"
} | "$MANY/defuse_many"
```

Document 0 has no function named `seek`. Documents 1 and 2 each have the
same definition on line 6 and two references. Both sets retain their
own original positions. A valid query with no matching modules prints a
header alone. `doc` is zero-based. The remaining columns follow the
[single-query format](DEFUSE.md). A refusal returns status 2 without a
partial answer.

For a complete index omit the command line and send just the frames to
`value_index`. This example reads the first few positions using a Python
decoder. Neither HIA command requires Python.

```bash
{ emit_frame "$IDX/value_index.hepta"; emit_frame "$MANY/defuse_many.hepta"; } |
    "$IDX/value_index" |
    python3 -IB -c '
import sys
from itertools import islice
sys.path.insert(0, ".")
from value_index import decode, header
data = sys.stdin.buffer.read()
if data[:16] != header(2):
    raise SystemExit("unexpected index header")
for row in islice(decode(data[16:]), 6):
    print(row)'
```

## Protocol and implementation

Each input frame has seven zero-padded ASCII decimal digits giving the
number of source bytes, an LF, the exact module bytes and a separate LF.
The separator is required even if the module ends in LF. Module bytes
are never normalized. All first-line, token and definition coordinates
are local to each module. Preserve the order of the source list to
associate ordinals with files.

[The HIA indexer](value_index.hia.inc) checks the UTF-8 packet once and
restarts the pinned HIA parser for each frame. It retains the exact
physical value positions. The output buffer temporarily holds an open
addressed table keyed by document, function and decoded identifier.
A bucket hit requires both the scope and the entire spelling to match.
Every entry points to its original declaration. For an explicit entry
block the second spelling links back to its formal. A short `(*)` entry
has no second spelling. Escaped returned-loan names resolve to the same
binding as their ASCII equivalents. Labels, callees, virtual entries
and null loan origins are excluded.

The output begins with the seven ASCII bytes `HIAIDX1` and one LF,
followed by a little-endian
u64 document count. Each subsequent record contains two little-endian
u64 words. Bit zero is the least significant bit. See
[value_index.py](value_index.py) for decoding.

| Word | Bits inclusive | Field |
| --- | --- | --- |
| 0 | 0–19 | Token byte start |
| 0 | 20–29 | Physical token byte length |
| 0 | 30–34 | Parser value role |
| 0 | 35–42 | Slot, starting at zero |
| 0 | 43–62 | Primary definition byte start |
| 1 | 0–7 | Document ordinal |
| 1 | 8–15 | Function ordinal in this document |
| 1 | 16–28 | Block ordinal plus one, zero on the signature |
| 1 | 29–43 | Operation ordinal plus one, zero elsewhere |
| 1 | 44–57 | Original line minus one |
| 1 | 58–62 | Type ID, one-based ASCII-sorted primitive vocabulary |

The role codes 11 through 19 map to formal, block parameter, result,
operand, return operand, jump argument, then argument, else argument
and branch condition. Code 24 is a named returned-loan origin. On a
declaration the token and primary starts agree, except for a repeated
explicit entry parameter. The pair `(document, definition)` identifies
the binding in this exact source snapshot. Do not carry offsets across
edits or reorder modules without refreshing the index.

Both commands take at most 256 frames. The whole packet must fit 1 MiB
and the frontend's 16,384-line limit, including framing and the optional
query. The full index has space for 61,438 physical positions per batch.
The [readable query](defuse_many.hia.inc) can retain 7,679 matching
positions per document and carries one output cursor across frames.
It reserves 768 bytes before each TSV row in its 1 MiB output buffer.
Use smaller groups when a packet exceeds these limits.

Both commands assume admitted source. Their position and type checks
cannot establish valid resource flow or semantic equivalence. They do
not link modules, infer cross-module calls, run submitted programs or
authorize edits.

## Reproduce the checks

`SOURCE_586` is the input checkout at
`586d7e1678220e7e73c0de4fb0be21a01cb29757`. The reference matrices live
in `../hia_agent_audit` by default. Both corpus scripts accept
`--references DIRECTORY`.

```bash
python3 -IB qualify_value_index.py "$ROOT" "$IDX/value_index" \
    "$OUT/defuse" "$MANY/defuse_many" | cmp - value-index-controls.json
python3 -IB value_index_corpus.py "$ROOT" "$IDX/value_index" \
    --inputs "$SOURCE_586" --jobs 3 | cmp - value-index-586d7e1.json
python3 -IB defuse_many_corpus.py "$SOURCE_586" "$OUT/defuse" \
    "$MANY/defuse_many" --jobs 3 | cmp - defuse-many-586d7e1.json
```

The [full comparison](value-index-586d7e1.json) covers all 483 v1 and 72
v2 text sources in the frozen 611-file matrix. The other 56 files are
JSON. The hosted checker walks each admitted Core program, joins roles
to source positions by structural path and reconstructs all index bytes.
Each single-document native index must equal this independent result.
All 555 texts run again in 158 multi-document batches. A fixed additional
module is first in every batch, so every corpus source also runs at
nonzero byte and document offsets. Only each record's document byte may
change between these two calls. The largest group holds 47 modules.

| Corpus observation | Count |
| --- | ---: |
| Logical bindings | 2,020,754 |
| Additional physical entry spellings | 37,721 |
| Operand references | 2,755,460 |
| Total physical positions | 4,813,935 |
| Bindings with no operand reference | 239,514 |
| Most operands referring to one binding | 914 |
| Largest single-module index in records | 43,647 |

A zero operand count does not justify deleting a value, an operation
or a parameter. Effects, traps, resource ownership and interfaces
still matter. The frozen corpus contains no named returned-loan origin.
The [controls](value-index-controls.json) cover six such positions,
all 16 primitive types and all ten roles across 44 documents with 90
distinct bindings. They compare forward and reverse document order,
the full index and readable tables, and six expected refusals.
The indexer also resolves all 19,196 positions of its own HIA source.

The [readable-table replay](defuse-many-586d7e1.json) selects a first
formal per file and groups the corpus by its 67 function/name pairs.
Every group starts with an empty control module. Across 223 calls, the
multi-source command returned the same 2,416 physical occurrences as
the single-source query plus each original file ordinal.
