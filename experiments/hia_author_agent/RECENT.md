# Discover operand exchanges directly in HIA

[recent.hia.inc](recent.hia.inc) reads the original primitive assembly
and proposes positions for [batch size comparisons](BATCH_SIZE.md).
The native proposal step accepts text alone. It runs without a hosted
instruction list or precomputed offsets. The CLI independently checks
the entire list with admitted Core and its source map.

## Build and inspect

Use the pinned FRAMES compiler, Python package and readers in
[BATCH_SIZE.md](BATCH_SIZE.md). Start in this directory with a fresh
private `RECENT` build path on Linux x86-64.

```bash
set -euo pipefail
bash recent.sh "$F" "$RECENT"
python3 -IB recent.py "$ROOT" "$RECENT/recent" < batch-example.hia.inc | cmp - recent-example.json
```

[recent.sh](recent.sh) combines the native scan with the pinned lexical
helpers from [commute.hepta](commute.hepta) and verifies source and
binary identities. The executable is 14,534 bytes. The CLI takes the
original source on stdin. Supply `--source-sha256 HASH` to bind it to
a previous inspection.

The [result](recent-example.json) lists each suggestion with its
function, block and output. Each position gives the current and prior
result definitions, opcode, both operand ranges and the primitive law.
Offsets are zero-based UTF-8 bytes. The ranges are half-open.
Suggestions carry no implicit authorization to edit or compile.

## Measure a chosen proposal

Save a reviewed list of `sites` in a new file. The following example
uses the complete list. To compare alternatives, choose a subset
before measurement and reuse the same original text and digest.

```bash
set -C
python3 -IB recent.py "$ROOT" "$RECENT/recent" --sites-only \
    < batch-example.hia.inc > "$RECENT/sites.json"
args=("$ROOT" "$F" "$COMMUTE/commute" "$METER/order_metrics" "$PAY/order_payload")
python3 -IB batch_preview.py "${args[@]}" --goal whole_product_bytes --sites "$RECENT/sites.json" \
    < batch-example.hia.inc
```

The [batch interface](batch_preview.py) checks the whole Core change
and each exact source exchange before measuring the complete product.
It limits a proposal to 1,024 sites. The discovery step may also return
an empty list. A shorter product and a performance improvement are
separate claims.

## Native proposal rule

Within each basic block the scan tracks the latest nonconstant
single-result definition. A zero-result operation, multiple outputs,
terminator or new block clears the tracked name. Blank lines,
comments and constants retain it. A [supported primitive
operation](COMMUTE.md) qualifies if its right argument refers to the
tracked name and the two identifier spellings differ. The name can be
used elsewhere too. The scan proposes only a change of operand order.

For a trusted caller that already has admitted assembly, the binary
writes `HIARHS1` and LF followed by seven little-endian u64 offsets
per site. Each row names the definition start, prior definition start,
opcode start and both operand ranges. The HIA scan supports spaces
and tabs in the token gaps and LF or CRLF line endings. It assumes
valid primitive input. [recent.py](recent.py) separately verifies
admission, one-to-one selector order, exact offsets and typed laws.
Any disagreement refuses the answer.

## Reproduce checks

```bash
python3 -IB qualify_recent.py "$ROOT" "$RECENT/recent" "$COMMUTE/commute" | cmp - recent-controls.json
python3 -IB recent_corpus.py "$ROOT" "$RECENT/recent" --jobs 3 | cmp - recent-586d7e1.json
```

The [controls](recent-controls.json) check all nine supported
operations on v1 and v2, with multiple results, effects, calls,
branches, borrows, loops, comments and a stale source digest. There
are 188 proposals and 1,316 offsets across 34 input spellings. Where
the list is nonempty, applying it with the independent swap checker
and inspecting again must leave no further suggestion on these cases.

[The frozen scan](recent-586d7e1.json) reads 66,478,109 bytes across
555 sources. The host indexes 1,175,063 instruction results. Native
and hosted results agree on 40,006 proposals and 280,042 source offsets.
Of 509 nonempty sources, 456 use v1 and 53 use v2. Another 46 have
no suggestions. There are 339 files with more than 16 sites, and the
largest list contains 606. This reproduces the complete proposal count
from the size trial. The scan alone does not verify the final products,
judge optimality or establish execution speed.
