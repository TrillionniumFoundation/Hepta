# Let an agent discover HIA values before editing

Build the [standalone rename editor](RENAME_DIRECT.md) first. This separate
HIA command reads a primitive v1 or v2 source and lists the visible
declarations in order. The output is UTF-8 tab-separated text with one
header row. An agent can choose a function and a value directly from the
list and send a rename request without computing source offsets.

## Example

Start in this directory. `ROOT` and `F` have the same meanings as in the
[editor instructions](RENAME_DIRECT.md). Assign `EDITOR` to its verified
`editor` executable and choose a fresh output directory `NEW`.

```bash
set -euo pipefail
bash bindings.sh "$ROOT" "$F" "$EDITOR" "$NEW"
sample() {
    cat <<'HIA'
hia-asm.v2 hepta.hia.program.v9 learn
exports(blend)
fn blend(x:u8,y:u8) -> (u8) effects() entry(start)
block start(*)
    v:u8 = int.sub.wrap(x,y)  # Keep the order of the arguments
    ret(v)
end
HIA
}
sample | "$NEW/bindings"
{ printf 'rename blend v difference\n'; sample; } | "$EDITOR" | "$NEW/bindings"
```

The first table contains these three declarations.

| kind | function | name | type |
| --- | --- | --- | --- |
| param | blend | x | u8 |
| param | blend | y | u8 |
| result | blend | v | u8 |

Only the last name changes to `difference` in the second table.
`param` identifies a formal in a function header. `block` identifies an
explicit block parameter. `result` identifies an operation output.
An explicit entry declaration repeats a formal with kind `block`.
The compact entry spelling `(*)` has no second visible spelling.
For admitted modules, deduplicate by the pair of function and value
name when counting logical SSA definitions within the file. Labels,
callee names, effects and comments are outside these columns.

## Implementation and checks

[bindings.hia.inc](bindings.hia.inc) selects declaration paths 11, 12
and 13 from the existing HIA parser. It records the original name and
function spans using the [editor's record writer](rename_direct.hia.inc).
On an admitted declaration the next ASCII identifier after the value
name gives its type. The command has a 1 MiB input budget, a separate
1 MiB output budget and space for 122,880 compact position records.
Rejection returns status 2 and no table. An empty list of declarations
still has a header. This listing does not grant Core admission, verify
new effects or authorize execution.

[bindings.sh](bindings.sh) builds the 303,716-byte Linux x86-64 command
from 226,186 bytes of HIA. It lists its own 7,696 declarations, selects
the first row to rename `source` to `inputBytes` in `inventory`, and
compares the result with the expected one-row list change. It checks
the inverse source bytes and recompiles the edited source to the same
image. The build and both native tools use no Python, external assembler
or linker.

## Corpus replay

Use Python 3.12 and the same package and compiler as the
[hosted rename checks](RENAME.md). `SOURCE_586` points to
[the fixed source tree](https://github.com/TrillionniumFoundation/Hepta/commit/586d7e1678220e7e73c0de4fb0be21a01cb29757).
The [corpus harness](bindings_corpus.py) reads aggregate and per-source
pins from the sibling `hia_agent_audit` directory.

```bash
python3 -IB bindings_corpus.py "$ROOT" "$F" "$EDITOR" "$NEW/bindings" \
    --inputs "$SOURCE_586" --jobs 3 --crosscheck | cmp - bindings-cross-586d7e1.json
```

The harness selects the first operation result, falling back to a block
parameter or function argument if needed. It asks the existing standalone
editor to rename the selected declaration to `renamedOutput`, checks the
new list against the predicted rows and runs the inverse command.
With `--crosscheck` it also reconstructs each original table using admitted
Core and the hosted entry provenance, rechecks the exact candidate using
the independent batch tool and compares the compiled products with the
recorded matrix. The listing and editing commands execute only their
own fixed HIA code. The corpus harness does not execute the resulting
programs.

The [native list and edit run](bindings-586d7e1.json) on Linux x86-64
used the same command without `--crosscheck`. It enumerated 2,058,475
visible declarations across 555 sources and 2,020,754 distinct local
bindings after accounting for explicit entry signatures. The tables
occupied 40,376,880 bytes in total. The largest was 387,927 bytes.

| Visible role | Number of rows |
| --- | ---: |
| Function parameter | 44,486 |
| Explicit block parameter | 838,926 |
| Operation result | 1,175,063 |

Every module exposed a result. All 555 revised listings matched the
predicted name change and all inverse requests recovered the input.
The shorter run skips the hosted checker and compiler. Its null and
zero fields distinguish those omitted steps from completed checks.

## Fixed syntax controls

```bash
python3 -IB qualify_bindings.py "$ROOT" "$EDITOR" "$NEW/bindings" |
  cmp - bindings-controls.json
```

[Five pairs](bindings-controls.json) cover a call returning two values,
an empty function, control flow with CRLF and repeated names, a returned
loan with an escaped formal and different spacing around types. Each
pair uses v2 and canonical v1. The explicit v1 form of the call fixture
lists ten declarations while v2 lists six. Both give the same six
logical bindings and the same canonical Core before and after renaming
the second result. Four groups of 256 interpreter calls confirm that
the function still returns the second byte. Three invalid spellings
must yield no table.

## Independent corpus run

The [Ryzen cross-check](bindings-cross-586d7e1.json) reconstructed every
declaration independently, selected one result in each source and changed
1,222 ranges across 555 texts. Every edit passed the hosted Core comparison.
All 555 inverses were exact. Rebuilding the selected entry points matched
all 564 original product digests and preserved the 20 raw entry refusals.
The ordered source trace agrees with the shorter Xeon run. The separate
[formal argument run on Xeon](rename-direct-586d7e1.json) also agrees with
the ordered source trace in [its cross-check](rename-direct-cross-586d7e1.json).
Neither corpus replay executes those 564 products.
