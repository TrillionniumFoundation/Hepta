# Native HIA source proposals and strict size selection

[native_size.hia.inc](native_size.hia.inc) handles three tasks in HIA.
It discovers and applies selected recent-result exchanges directly to
source, measures whole FRAMES products and decides whether **every**
product would shrink. The host checks these decisions against Core and
the actual bytes. There is no implicit change to the assembler.

## Run a fixed example without a Python process

Start with the pinned ordinary Linux x86-64 FRAMES executable `F` in
[the discovery setup](RECENT.md). Set `NATIVE` to a fresh private
directory. Run from this directory.

```bash
set -euo pipefail
bash native_size.sh "$F" "$NATIVE"
bash native_size_sample.sh "$F" "$NATIVE/native_size" | cmp - native-size-sample.tsv
```

[native_size.sh](native_size.sh) combines the pinned HIA source with
the same scanner and lexical helpers as [recent.sh](recent.sh).
It verifies the combined source and the resulting 24,659-byte native
operator. [The fixed launcher](native_size_sample.sh) uses Bash and
Unix tools to connect the operator to FRAMES. The products go through
pipes and are never loaded, executed or saved. The input, candidate
source digests and expected [decisions](native-size-sample.tsv) are
fixed for this example.

| Selected positions | Original | Proposed | Decision |
| --- | ---: | ---: | --- |
| All 20 | 1,280 B | 1,136 B | Accept |
| Ten alternating sites | 1,280 B | 1,208 B | Accept |
| None | 1,280 B | 1,280 B | Retain |

The fixed launcher demonstrates the native operations. It does not
verify arbitrary inputs. The separate hosted path supplies fresh
semantic and source checks.

## Inspect and measure an agent selection

Use [the batch comparison setup](BATCH_SIZE.md) with the frozen
586d7e1 package. Only the standalone direct route accepts caller
text. The frozen comparison replays special requests from its pinned
inventory.

```bash
args=("$ROOT" "$NATIVE/native_size" "$COMMUTE/commute" "$F")
python3 -IB native_size.py "${args[@]}" --goal whole_product_bytes \
    < batch-example.hia.inc | cmp - native-size-example.json
python3 -IB native_size.py "${args[@]}" --goal whole_product_bytes \
    --indexes native-size-indexes.json < batch-example.hia.inc | cmp - native-size-subset.json
python3 -IB qualify_native_size.py "${args[@]}" "$METER/order_metrics" "$PAY/order_payload" \
    | cmp - native-size-controls.json
```

Use the [discovery results](recent-example.json) to choose zero-based
indexes. The [subset](native-size-indexes.json) names ten positions
in reverse order. Duplicate, out-of-range and empty lists are refused.
Omit `--indexes` to request all suggestions. Use `--source-sha256 HASH`
to bind a previous source inspection.

[The CLI](native_size.py) independently constructs the expected list
from admitted Core. The native proposal must agree with the native
window operator, the host's absolute source projection and both
directions of the canonical Core change. The [example](native-size-example.json)
and [subset](native-size-subset.json) include the selected source,
evidence, original and candidate product sizes and digests, decision
and byte costs. A direct nonempty request takes two compiler calls.
With no sites the same original measurement is used twice and the
source remains unchanged.

### Native packets

All numbers in native replies and decision frames are little-endian
u64 words. The maximum input packet is 1 MiB.

* A selector line starts with `#` and ends in LF. Use `*` for all
  suggestions, or one `+` or `-` per position. Append the exact original
  assembly. The operator treats the selector line as a leading comment,
  rediscovers all positions and shifts offsets to remove the prefix.
  Its reply contains available count, selected count and proposed
  assembly bytes. Both the packet and the reply must fit. Source alone
  is limited to 1 MiB minus 16 bytes.
* `B` followed by the complete nonempty product returns its byte count
  excluding that tag. Individual products can contain up to 1,048,575
  bytes. The host compares each result with the actual product length.
* `G` followed by the product count and one original/candidate length
  pair per product returns a selection bit, the number of strictly
  smaller products and both totals. Counts must lie in 1 through 256.
  The decision is positive only when every pair shrinks. The harness
  feeds measured values from the same request. The decision function
  itself cannot establish the provenance of a length.

## Check the decision rule

[native_decision.py](native_decision.py) admits the exact combined
source and checks the identities of the entry function and
`decide_size`. It symbolically translates 54 instructions from the
entry's `length` block and all blocks of `decide_size`. It checks
their actual branch arguments, loads, arithmetic and output stores.
The [fixed script](native-decision.smt2) uses quantifier-free unsigned
bitvectors. The exact solver receipt requires the Z3 4.13.3.0 library
identified in [the recorded output](native-decision.json).

```bash
python3 -IB native_decision.py "$ROOT" "$NATIVE/native_size.hepta" --smt2 | cmp - native-decision.smt2
python3 -IB native_decision.py "$ROOT" "$NATIVE/native_size.hepta" | cmp - native-decision.json
```

For a recognized decision packet with at least a nine-byte header and
32 output bytes, the entry guard checks count and exact packet extent.
At step `k`, the cursor equals `9 + 16k`. The invariant bounds each
sum between `k` and `1,048,575k`. The number of shrinking products is
at most `k` and equals `k` exactly when every earlier pair shrank. The
induction checks progress, load positions, length ranges, updates and
absence of unsigned overflow. The final selection bit must equal the
all-pairs predicate. A selected proposal must also have a smaller sum.

All 15 counterexample queries are unsatisfiable under this model.
Four satisfiable controls include a step and a successful selection
plus two examples where a smaller total coincides with a tie or growth
on another product. The meter check assumes a recognized `B` frame
with at least one product byte and sufficient output space.

This result depends on the translation, fixed widths, correct
little-endian memory semantics, admitted views and solver. It covers
the specified Core arithmetic and control flow. It does not prove the
source scanner, correspondence of FRAMES to Core, packet routing,
machine code, a runtime speedup or general program safety.

## Reproduce the corpus

```bash
python3 -IB native_size_corpus.py "${args[@]}" --jobs 4 | cmp - native-size-586d7e1.json
```

The [driver](native_size_corpus.py) accepts `--inputs DIR` for a
separate frozen source tree. It checks prior receipts, every original
product digest and the existing special-route refusals. It then
compares the new per-product size decisions with the earlier
[expanded proposals](size-batch-586d7e1.json) and
[shorter selections](commute-size-586d7e1.json).

| Frozen measurement | Result |
| --- | ---: |
| Assembly sources / products | 555 / 564 |
| No eligible recent result | 46 |
| Selected sources / strictly smaller products | 509 / 517 |
| Selected exchanges | 40,006 |
| Aggregate original / selected bytes | 83,631,827 / 83,345,958 |
| Saved bytes | 285,869 (0.3418%) |
| Compiler calls / expected unwrapped refusals | 1,115 / 34 |
| Native proposals / measurements / decisions | 555 / 1,081 / 555 |
| Independent verification windows in both directions | 5,548 |

[The receipt](native-size-586d7e1.json) also reports the seven files
where the earlier policy chose its operation sample. All seven get
the same savings from the native recent-result proposal alone. The
new pass attains the same aggregate size with 20 fewer selected
exchanges. Equal sizes do not require equal product contents.

The 1,115 compiler calls include original and candidate products.
The earlier two-stage comparison used 2,737 calls including repeated
baselines. The new trial also incurs 2,191 native operator calls, the
independent verification windows and hosted Core checks. A four-worker
Ryzen run took 200.362 elapsed seconds, 779.006 user CPU seconds and
7.772 system CPU seconds. The driver writes timing separately to
standard error.

[Qualification](native-size-controls.json) covers 28 complete
requests, seven refusals, 340 native decisions for one to four
products and ten product-size checks through the packet limit. For
nonempty proposals the tests also compare the earlier direct v1,
v2 and Core outputs. The separate qualification costs are excluded
from the corpus counts.
