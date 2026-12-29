# Rename local values without reformatting a module

Use this experiment when a generated function has names such as `v0`
and `v1`, or when an agent needs to exchange two names. Give the agent
the definition list and the exact source digest. It can request a
simultaneous rename inside one function. The response contains the
edited text and every original byte range. The tool never changes a
source file, runs the submitted program, or selects a deployment.

## Try the two example requests

Use Linux x86-64, Python 3.12 with the Hepta project dependencies and
a clean environment without `HEPTA_*` overrides. `ROOT` contains the
Hepta package. `F` is the pinned [FRAMES](../../examples/hia_selfhost_capacity/frames/README.md)
`second/compiler` with SHA-256
`358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db`.
Run from this directory.

```bash
set -euo pipefail
python3 -IB rename.py --describe |
  python3 -IB -c 'import json,sys
for message in json.load(sys.stdin)["examples"]:
    print(json.dumps(message))' |
  python3 -IB rename.py "$ROOT" "$F"
```

The first request lists the types and blocks of `x`, `y` and `v`. The second
sends `{"x":"y","y":"x","v":"difference"}` for `blend`. Inspect the returned
text. The first argument still supplies the minuend, including on wraparound.
The inline comment keeps its original wording. Review prose separately
when it mentions an old identifier.

| JSON-line tool | Required arguments |
| --- | --- |
| `describe` | Empty object. Returns the schema, limits and complete example envelopes. |
| `bindings` | `source`, `function`. Returns the digest, function-wide SSA inventory and Core identity. |
| `rename` | `source`, `source_sha256`, `function`, `mapping`. Returns a fresh string and the checked old and new Core identities. |

Each request uses `{"schema":"hepta.experimental.hia.rename.v1","tool":"describe","arguments":{}}`
as its envelope. Read `ok` before consuming the result. Use the exact
original UTF-8 source, including a missing final LF or any CRLF sequences.
Edited spans in `result.edits` refer to that original string using
zero-based half-open byte offsets. An intervening change, even to a comment,
requires a fresh digest. The tool does not maintain a session or certify a
client's copy.

## What the tool checks

The hosted parser admits primitive v1/v2 assembly for Core v6 through v9.
A request can rename 1 to 256 definitions. All destinations must be legal
identifiers and distinct after substitution, including unchanged definitions.
For `block start(*)`, the visible name lives in the function signature.
An explicit entry signature repeats it. The mapper handles both spellings,
actual operands and scalar or borrowed results. A named `return_loans`
origin follows its argument, including an escaped JSON name. For that
token the new ASCII name replaces the escaped spelling. Function names,
block labels, call targets, attribute strings, comments, spacing and
unrelated functions keep their original bytes.

[rename.hepta](rename.hepta) processes the sorted spans in one pass.
Its private packet contains the original byte count, source, then
a sequence of start, end, replacement length and replacement bytes.
All integers are little-endian u64. The packet and result are each
limited to 1 MiB. The JSON envelope is limited to 16 MiB including LF.
A valid large program can still exceed the packet or line budget.

[rename.py](rename.py) compares every output byte with an independent
splice, then reassembles the entire candidate. It walks a separate copy
of the original Core by definition and reference roles, performs the
simultaneous substitution, and requires identical canonical bytes with
the new Core. It verifies the inverse substitution against the original
Core as well. This checks alpha-renaming for the accepted syntax.
The two Core digests generally differ. Exact recovery of an escaped
source spelling needs the recorded original text or token bytes.
This experiment depends on the hosted parser and verifier. It has no
authority over the installed Agent or Worker.

## Replay and results

```bash
python3 -IB qualify_rename.py "$ROOT" "$F" | cmp - rename-result.json
python3 -IB rename_corpus.py "$ROOT" "$F" --inputs "$SOURCE_586" --jobs 3 --probe
python3 -IB rename_corpus.py "$ROOT" "$F" --inputs "$SOURCE_586" --jobs 3 |
  cmp - rename-corpus-586d7e1.json
```

Use the [fixed source tree](https://github.com/TrillionniumFoundation/Hepta/commit/586d7e1678220e7e73c0de4fb0be21a01cb29757)
for `SOURCE_586`. The second script reads the pinned product matrix from
the sibling `hia_agent_audit` directory in the checkout containing this
experiment. Pass `--references DIRECTORY` if stored separately. It checks
the aggregate matrix and each consumed source digest. JSON modules have
no assembly spelling to rename. The ten-file probe covers all five text
entry routes.

[Fixed controls](rename-result.json) exercised 16 stdio requests, with
four successes and twelve expected refusals. A 256-name rotation edited
767 spans. A 257-name request was refused. Rebuilding the editor after
renaming 116 bindings in `rename` and then 21 in `copy` preserved the
5,671-byte executable after both changes. The control-flow specimen
uses a repeated spelling for a value, a block, a module and a callee.

On one exported unsigned-byte subtraction, the two assembly versions,
four Core versions, original and renamed forms, and assembly or JSON
inputs yielded 32 byte-identical 832-byte objects. GNU ld linked one
fixed object for 65,536 native calls covering every byte pair. The test
also checks 128 reference calls for this example. Removing the explicit
export produced eight expected FRAMES refusals. Other tools can have
different entry requirements.

[Corpus replay](rename-corpus-586d7e1.json) changed all 555 assembly
sources, 483 v1 and 72 v2. It chose a function with the most definitions
in each file and rotated equal-length names within the first 256
definitions, using a fresh name if no rotation was available. In total
119,122 bindings changed across 291,247 byte ranges. All 564 products
from the recorded entry routes matched their original digests, and
the 20 original raw refusals persisted. The test preserves explicit
exports, borrow selections, HBR1 prefixes and wrapper functions where
the matrix requires them. These products were compared without loading
them. One batch per file leaves other possible renames untested.
