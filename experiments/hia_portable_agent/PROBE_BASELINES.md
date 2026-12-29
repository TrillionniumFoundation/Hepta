# Reducing the work of the public Python header probe

The [first header study](SOURCE_HEADER.md) showed that avoiding full
input splitting mattered more than the choice of implementation language.
Here three separate patches modify the actual public function in a
temporary copy. Apply at most one of them to the pinned source. Production
and the existing package used by the other experiments are unchanged.

| Variant | Work before dispatch |
| --- | --- |
| [scan](probe.diff) | Find one LF at a time, skipping blank and comment rows |
| [prefix](probe_prefix.diff) | Restrict to row one when the first byte is neither an ignored space nor a line break or comment marker |
| [threshold](probe_threshold.diff) | Use the prefix rule only at 256 bytes and above |

All paths retain the original UTF-8 check on the entire matching row,
the treatment of leading comments and the independent marked and
accepted fields. The prefix rule is valid because the first byte
survives the original strip operation and cannot be a comment marker.
The threshold is an engineering choice after the initial comparison
showed small-input costs. These are exploratory measurements on the
same workloads, without an independent threshold selection set.

## Functional checks

[The replay](probe_replay.py) pins both the original frontend and
the resulting files after git apply. Each change produced identical
answers for 611 sources as bytes and text, 4,140 other byte inputs,
five inputs of other types and 2,224,128 suffixes covering every
Unicode scalar after either supported header. This includes tests
immediately below, at and above 256 bytes. [The result](probe-replay.json)
matched on the two hosts. Separate [HIA coverage](probe-complete.json)
uses its own framing and corpus.

## Batch measurements

[Raw Xeon](probe-xeon.json) and [raw Ryzen](probe-ryzen.json) preserve
all 24 orders, one of each permutation. The baseline column gives
median milliseconds per batch. Each ratio is the baseline median
divided by that variant's median. Higher than one is faster. Data
loading, setup and output checking are outside the timed region.
Both byte and string batches cover the same 611 sources. Tiny inputs
contain 3,072 short texts as bytes. The last two cases place a marker
after 16,383 blank or comment lines.

| Host | Input | Baseline ms | scan | prefix | threshold |
| --- | --- | ---: | ---: | ---: | ---: |
| Xeon | bytes | 100.958 | 147.547 | 126.378 | 123.209 |
| Xeon | str | 142.217 | 13.488 | 14.240 | 14.538 |
| Xeon | tiny | 2.598 | 0.876 | 0.922 | 0.994 |
| Xeon | blank | 0.572 | 0.193 | 1.036 | 0.997 |
| Xeon | comments | 2.111 | 0.431 | 1.015 | 0.958 |
| Ryzen | bytes | 42.158 | 161.574 | 126.766 | 124.274 |
| Ryzen | str | 43.401 | 15.554 | 15.033 | 15.206 |
| Ryzen | tiny | 1.135 | 0.885 | 0.839 | 0.984 |
| Ryzen | blank | 0.283 | 0.174 | 0.901 | 1.003 |
| Ryzen | comments | 1.070 | 0.441 | 0.981 | 1.008 |

Prefer the threshold variant for further integration tests. It retains
most of the large-document gain while avoiding the scan variant's
long comment and blank-line loops. The measurements still include
small regressions. A 123-fold improvement to the dispatch-only bytes
batch does not imply a comparable improvement to assembly or whole
applications. No parser, verifier or binary backend is bypassed.

## Reproduce

Use Python 3.12 with the frontend dependencies, Linux, git and the
[586d7e1 tree](../hia_agent_audit/SNAPSHOT_586.md) as T. Run from here.
Select an available CPU for the timing command. Session timings vary.
Only the functional receipt is expected to match exactly.

```sh
set -eu
python3 -IB probe_replay.py --hepta "$T" > replay.json
cmp replay.json probe-replay.json
python3 -IB time_probe.py --hepta "$T" --cpu 1 > measured.json
```
