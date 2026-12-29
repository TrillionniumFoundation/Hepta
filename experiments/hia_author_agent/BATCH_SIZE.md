# Measure one proposal spanning many native swap windows

[The first size experiment](SIZE.md) limits each alternative to 16
exchanges. [size_batches.py](size_batches.py) retains that native
limit and composes several disjoint windows of the **same original
source**. All requested sites form one proposal. Acceptance depends
on the whole output of the combined edit.

## Run

Start from [the previous size setup](SIZE.md). The same binaries
suffice. This experiment uses the earlier `PAY` build directory.

```bash
set -euo pipefail
args=("$ROOT" "$F" "$COMMUTE/commute" "$METER/order_metrics" "$PAY/order_payload")
python3 -IB batch_preview.py "${args[@]}" --goal whole_product_bytes \
    < batch-example.hia.inc | cmp - batch-example.json
python3 -IB qualify_batches.py "${args[@]}" | cmp - batch-controls.json
```

For your own proposal supply `--sites FILE` with a JSON list of 1 to
1,024 [swap selectors](commute-example.sites.json). The optional
`--source-sha256 HASH` binds the input to a previous inspection.
If selectors are omitted the example policy proposes every supported
exchange whose right operand is the latest nonconstant single result
of the same block. The direct CLI refuses an empty or oversized list.

In [the sample](batch-example.hia.inc), `a17` consumes `a16` from the
previous window. Original and candidate are each measured through
both assembly spellings and canonical Core. These three outputs must
agree byte for byte for their own order.

| Proposal | Complete FRAMES object |
| --- | ---: |
| Original | 1,280 B |
| First 16 exchanges | 1,168 B |
| [All 20 exchanges](batch-example.json) | 1,136 B |

## Check composition

* Instantiate [the primitive swap laws](COMMUTE.md) in groups of
  at most 16 sites. Sort the checked locations in program order.
  Reject duplicate instructions even across groups.
* Each native invocation sees an original source window and relative
  offsets. Windows must be ordered and disjoint. Every transposition
  preserves its total length. A second application using absolute
  offsets must construct exactly the same candidate.
* Reassemble the candidate. In both directions, replace only the
  selected argument pairs and compare the entire independently
  verified canonical Core with its target. Verify the inverse spelling
  and require exact restoration of all source bytes. A refusal anywhere
  prevents a partial answer.
* The [request interface](batch_preview.py) compares the complete
  direct product with the original. Ties and regressions retain the
  original. The response includes the proposal's sites, checked
  law counts, position and Core identities, sizes, costs and selected
  text. No generated product is written, loaded or executed.

[Qualification](batch-controls.json) compares 19 compositions with
independent sequences of ordinary checked exchanges. It includes
interleaved and reversed selections, window boundaries at 16 and 32,
different functions with the same local names, CRLF, UTF-8 comments
and a final line without LF. Ten direct previews include the larger
inverse and an unexported product. Eight invalid requests are refused.

## Reproduce the frozen comparison

```bash
corpus=("$ROOT" "$COMMUTE/commute" "$F")
python3 -IB size_batch_corpus.py "${corpus[@]}" --jobs 4 | cmp - size-batch-586d7e1.json
python3 -IB size_batch_corpus.py "${corpus[@]}" --one examples/hia_bootstrap/agent_slice.hepta
```

For a separate frozen input tree add `--inputs DIR`. The
[driver](size_batch_corpus.py) validates the earlier ledger and scans
555 assembly sources. Where more than 16 eligible right-hand results
occur, it reassembles the pinned original, the previous winner and
the complete proposal through each original product route. Every
prior saving must reproduce. The larger proposal must strictly improve
**each** product over the previous winner. Other files keep their
previous decisions.

[The follow-up ledger](size-batch-586d7e1.json) lists each improved
path and the number of sites, savings relative to the original and
additional savings relative to the earlier winner. Multiple product
values follow their original matrix order. The `--one` option exposes
the full proposed text, sites, measurements and selection status on a
revisited source.

| Measurement | Result |
| --- | ---: |
| Eligible right-hand results across all files | 40,006 |
| Sources / products revisited | 339 / 344 |
| Sources / products improved again | 339 / 344 |
| Exchanges in the expanded proposals | 39,070 |
| Final selected exchanges across both stages | 40,026 |
| Original combined bytes | 83,631,827 |
| Previous combined bytes | 83,586,589 |
| New combined bytes | 83,345,958 |
| Additional savings | 240,631 B |
| Total savings | 285,869 B (0.3418%) |

The final count includes winners from the earlier operation sample,
which can include exchanges outside the right-hand policy. The
509 improved sources and 517 smaller products retain their original
coverage. Of those, 339 sources shrink further in this pass.
For example, `agent_slice.hepta` saves 644 bytes across 92 exchanges,
`selfhost.hepta` saves 3,136 across 448 and `agent_response_schema.hepta`
saves 4,242 across 606. All three live under `examples/hia_bootstrap`.

This additional run uses 1,053 compiler calls including 21 expected
unwrapped refusals, 5,886 native window operations, 678 whole Core
comparisons and 44,494 site checks including replay of earlier winners.
One four-worker Ryzen run took 288.456 elapsed seconds, 1,123.988
user CPU seconds and 11.019 system CPU seconds. The earlier
two-proposal run and this follow-up together take 2,737 compiler
calls. Independent qualification and the retained-row scan incur
separate costs. This fixed-backend result establishes neither speed
nor machine-code equivalence or optimality.
