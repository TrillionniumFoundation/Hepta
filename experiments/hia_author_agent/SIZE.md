# Select a strictly smaller whole product

This experiment separates the proposal, the [Core rewrite
check](COMMUTE.md) and the final measurement. An agent may propose
one or two groups of up to 16 operand exchanges. Both proposals
start from the **same original source**. The tool accepts a proposal
only when every relevant whole product is strictly shorter than the
current choice. The original stays available throughout.

## Try an explicit size goal

Use the [commute setup](COMMUTE.md) with the fixed
[586d7e1 package](https://github.com/TrillionniumFoundation/Hepta/tree/586d7e1678220e7e73c0de4fb0be21a01cb29757).
Use the native `order_metrics` and `order_payload` executables from the
[scalar](ORDER_COMPARE.md) and [plain](PAYLOAD.md) comparison experiments.
Set `METER` and `PAY` to their respective build directories.

```bash
set -euo pipefail
args=("$ROOT" "$F" "$COMMUTE/commute" "$METER/order_metrics" "$PAY/order_payload")
python3 -IB size_preview.py "${args[@]}" --goal whole_product_bytes \
    --groups size-example.groups.json < size-example.hia.inc | cmp - size-agent-example.json
python3 -IB size_preview.py "${args[@]}" --goal whole_product_bytes \
    < size-example.hia.inc | cmp - size-example.json
python3 -IB qualify_size.py "${args[@]}" | cmp - size-controls.json
```

In [the source](size-example.hia.inc), `masked` and `result` are
adjacent. The [two proposals](size-example.groups.json) exchange each
operation's inputs separately. [The agent result](size-agent-example.json)
returns the second source with the comment intact.

| Choice | Whole object | Delta |
| --- | ---: | ---: |
| Original | 872 B | 0 |
| Exchange only `masked` | 880 B | +8 B |
| Exchange only `result` | 864 B | −8 B |

When `--groups` is omitted, the [built-in proposals](size-example.json)
also select that second source. Use `--source-sha256 HASH` to bind an
earlier source inspection. Invalid proposals reject the request.
A valid proposal that ties or grows leaves the earlier choice in place.

[size_preview.py](size_preview.py) handles ordinary direct scalar
objects and plain products. For each measured source, all three inputs
to the pinned FRAMES assembler must yield identical bytes. They are the
actual assembly, the other assembly spelling and the canonical Core.
It reuses the earlier native object or payload reader and returns the
whole byte count, digest, exact swap evidence, selected assembly and
call/byte counts. Two proposals require nine assembler calls. The
tool loads no generated product and writes no source.

[The controls](size-controls.json) exercise 22 complete requests and
nine refusals, including tied lengths with different contents, a larger
sole candidate, the best candidate first, and a source without a swap.
They compare v1 and v2 across Core v6 through v9. Another 4,368 tests
check the selection rule for one to three simultaneous products. A
gain on one product cannot compensate for a tie or growth on another.

## Reproduce the corpus run

```bash
corpus=("$ROOT" "$COMMUTE/commute" "$F")
python3 -IB commute_size.py "${corpus[@]}" --jobs 4 | cmp - commute-size-586d7e1.json
python3 -IB commute_size.py "${corpus[@]}" --one benchmarks/hia_source_scan/scan_batch.hepta
python3 -IB size_remaining.py "${corpus[@]}" --jobs 3 | cmp - size-remaining-586d7e1.json
```

For a separate frozen input tree add `--inputs DIR`. The default
reference directory is the sibling `hia_agent_audit`. The
[corpus driver](commute_size.py) replays only the **original frozen
product requests** for each spelling. This includes the recorded
special routes, independently of the three-input direct preview CLI.
The original product must match its pinned digest. Each candidate
must preserve any original unwrapped refusal and produce all original
routed outputs. Their contents may change. No special route is inferred.

* `first` retains the [earlier operation sample](commute-586d7e1.json).
  Take one distinct-operand site per supported operation, then fill
  the budget in source order up to 16.
* `right` scans in source order. Take up to 16 exchanges where the
  right operand is the last nonconstant single result in that block.
  A nonconstant instruction with zero or multiple results resets the
  tracked value. Skip empty and duplicate proposals. This heuristic
  only suggests a candidate. The actual byte lengths decide.

### Frozen results

The [selection ledger](commute-size-586d7e1.json) lists **every
improved path** in `improved`. Rows give the method, number of swaps,
combined original bytes and savings in original product order. Use
`--one PATH` to recover each checked site, original and proposed product
digests, lengths and selected assembly for review.

| Measurement | Count |
| --- | ---: |
| Assembly sources / original products | 555 / 564 |
| Strictly improved sources / products | 509 / 517 |
| Retained sources / products | 46 / 47 |
| Selected v1 / v2 sources | 456 / 53 |
| Selected `first` / `right` sources | 7 / 502 |
| Selected exchanges | 6,380 |
| Original / selected combined bytes | 83,631,827 / 83,586,589 |
| Saved | 45,238 B (0.0541%) |

For example `benchmarks/hia_source_scan/scan_batch.hepta` saves 112
bytes on **each** of two products with 13,424 original bytes combined.
`experiments/hia_portable_agent/recommend_loop.hepta` saves 56 of
3,935 bytes. The 555-source total includes all special products and
all unchanged originals. It is a sum over the frozen inventory, with
no claim of a representative deployment workload.

The earlier proposal alone would increase the total by 9,676 bytes if
used indiscriminately. Of 543 such proposals, 131 shrink every
product relative to the original, 373 grow and 39 tie. All 508
distinct `right` proposals shrink their original products. Six are
not strictly better than the previous choice. The final ledger keeps
509 of 1,051 checked proposals. The first proposal's per-product delta
histogram must agree with the earlier corpus receipt.

### Cost and limitations

| Work | Count |
| --- | ---: |
| Core checks / proposed exchanges | 1,051 / 14,423 |
| Native source operations | 2,102 |
| FRAMES invocations | 1,684 |
| Successful products / expected unwrapped refusals | 1,632 / 52 |
| Compiler input / output bytes | 206,120,895 / 250,389,304 |
| Native source input / output bytes | 266,125,020 / 264,954,364 |

The invocation count includes 564 original product requests, 552
first-proposal and 516 second-proposal requests plus 52 expected
unwrapped refusals across all three sets. Original and rejected
choices count toward cost. In one four-worker Ryzen run the main
driver reported 312.518 seconds elapsed, 1,218.957 user CPU seconds
and 11.724 system CPU seconds. Each run writes its own timing to
standard error. These totals exclude building the fixed tools,
standalone qualification and the separate follow-up scan.

The [follow-up](size_remaining.py) verifies the ledger and replays
all retained rows. It independently tries every distinct-operand
single-site proposal on those original sources. The [remaining
ledger](size-remaining-586d7e1.json) lists each path, original sizes,
prior outcome, number of sites and measured product deltas. These
costs are separate from the main two-proposal experiment.

Of the 46 retained files, 12 have no eligible distinct operands, 31
had a larger first proposal and three tied. Across the latter 34 files,
all 247 supported single-site proposals passed the swap check. Of 252
resulting whole products, 114 tied, 121 grew by seven bytes and 17
grew by eight bytes. No extra single-site improvement remained. This
does not rule out gains from other kinds of edits or combinations.

The follow-up costs 92 FRAMES calls for the retained-row replay and
267 for single-site testing, including expected refusals. It does
not revise the main ledger. The trial establishes whole-product size
on one backend. It makes no claim of faster execution, a globally
optimal arrangement or machine-code equivalence.
