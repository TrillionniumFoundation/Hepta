# Agent-selected fusion of two HIA scans

This experiment begins with a caller that needs both LF and non-continuation
byte counts on the same stable input. A single-count caller keeps the old
API. The [three original implementations](../../benchmarks/hia_source_scan)
scan independently. The proposed edit reads each group once, uses two
byte-parallel sums and returns the pair packed into 32 bits. This is a
caller and code change. It is not an ABI-compatible replacement of one
function at a time.

One HIA v2 source family has four grouping factors. The agent supplied
this family explicitly. No language model or search service runs during
assembly. The context policy is a deterministic lookup learned on separate
file sets. A new source is eligible only when its group beats the best
old method by at least 5% in tuning. A failed threshold keeps the old
choice. A consumer can undo adoption by selecting the old two-call route.
There is no automatic installation, model inference or production rollout.

## Correctness

* The client discovers tools and requests seven objects over an actual Rust
  stdio MCP session. It checks each result against the Linux CLI, and the
  three previous objects against their original pinned digests.
* Each byte contributes one if equal to LF and independently one if its two
  high bits are not 10 in binary. The latter is a byte metric, with no
  UTF-8 validity precondition or validation guarantee. In each 64-bit word,
  the LF predicate uses seven low bits plus 127, never carrying into
  another byte. Doubling a word moves each byte's bit 6 to bit 7 regardless
  of any carry into bit 0. At most eight groups add to each lane. Reducing
  by multiplication therefore sums at most 64 units without lane carry.
* At entry both counts are zero. After i bytes each is in [0,i]. A step
  of width d consumes d bytes only if d fit. Each count grows by at most
  d. Index progress terminates at the length, at most 65,535. Packing
  therefore preserves both halves. At 65,536 this argument fails and
  the solver produces a witness. A host loop splits larger calls before
  passing the slice and accumulates both components as u64. The C driver
  uses u32 document sizes. Its inputs require readable, stable slices.
* [44 arithmetic obligations](proof.json) and 256 scalar comparisons
  are supplemented by [machine checks](../hia_scan_model). Three
  intentionally false arithmetic checks have counterexamples.
  [The differential suite](checked.json) uses 96,549 inputs per version,
  including every ordered byte pair and boundary sizes. It checks each
  document. A digest alone is not a semantic proof.

## Held-out timings

Linux x86-64, EPYC 9V74, logical CPU 2. Unique sources from the 441-line
ledger were partitioned by digest modulo six. Files, stream and snippets
use separate tuning and evaluation partitions. Tuning uses nine balanced
rounds. Each of twenty held-out rounds checks all nine implementations
and the live policy, rotating order. The timer includes per-batch choice,
dispatch, splitting, status handling and recombination. Reading files,
compilation, RPC, policy fitting and validation are excluded. The C++ and
Rust controls fuse both metrics using the same chunk limit with native
CPU optimization. The comparison to prior HIA uses the fastest old median
on the held-out set even when that favors the old method.

| Input | Selection | Pair time, ms | Ratio to old HIA | Ratio to G++ | Ratio to Rust |
| --- | --- | ---: | ---: | ---: | ---: |
| Files | 8 words | 9.334 | 0.799 | 13.22 | 17.25 |
| Stream | 8 words | 16.691 | 0.862 | 13.89 | 21.31 |
| Snippets | 1 word | 4.410 | 0.628 | 5.58 | 11.14 |

The [raw timings](timing.json) describe this run only. Grouped HIA
improved over these older direct HIA scans, but left substantial room
for SIMD instruction selection.

## Reproduce on an isolated test host

Use the pinned baseline 13127fd for BASE, plus the present experimental
tree. RPC is the directory of [the reviewed inventory MCP](https://github.com/TrillionniumFoundation/hepta-runtime/tree/3bb52100dc1d669622349108e5e6c3b5288b8ef3/experiments/hia_text_inventory_mcp).
Set SERVER and SERVER_SHA256 to a trusted standalone server and its
reviewed hash. CLI is the companion hia-x64 executable. PAIRS is the
native-pairs.jsonl ledger from [this build](../hia_x64_additional).
Use Linux x86-64 with CPython 3.12, Z3 4.15.4, rustc 1.95 and G++ 14.
Use a private new directory and an available CPU.

~~~sh
set -euo pipefail
umask 077
D="$TREE/experiments/hia_agent_scan"
work=$(mktemp -d)
(cd "$D" && sha256sum --check --strict method.sha256)
python3 -IB "$D/assemble.py" --hepta "$BASE" --server "$SERVER" --rpc "$RPC" \
  --server-sha256 "$SERVER_SHA256" --cli "$CLI" --out "$work/objects" | cmp - "$D/objects.json"
python3 -IB "$D/prove.py" | cmp - "$D/proof.json"
bash "$D/libraries.sh" "$work/objects"
python3 -IB "$D/verify.py" "$work/objects" | cmp - "$D/checked.json"
python3 -IB "$D/audit.py" "$D/timing.json" | cmp - "$D/summary.json"
taskset -c "$CPU" python3 -IB "$D/measure.py" "$work/objects" "$BASE" "$PAIRS" >"$work/timing.json"
python3 -IB "$D/audit.py" "$work/timing.json"
~~~
