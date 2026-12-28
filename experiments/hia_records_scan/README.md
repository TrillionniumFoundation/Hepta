# Assembly scanning on complete HIA workspace builds

The [HIA source](full.hepta) reduced paired elapsed time by **12.49%** relative to the [previous checked reader](../hia_records_reader/README.md). Median elapsed time for the same 62-source workload fell from 659.442 to 576.679 ms. The new reader won all 24 complete passes and improved 61 individual source medians. The exception, `mcp_request_audit_leases`, rose from 2.111 to 2.113 ms.

## Where the time went

[reader.py](reader.py) takes the prior HIA reader with both range copies and checked literal writes. It verifies that input before each transformation.

* The octet variant skips a complete eight-byte window only when the newline test excludes a line break. Its separate ASCII test counts eight ordinary bytes only when all fall between 32 and 127. The original scalar validator handles controls, UTF-8 sequences and incomplete tails. The width limit remains 16,384 bytes.
* The token variant classifies ASCII letters, digits and underscores in place. It preserves the different initial and continuation rules, the extra dot allowed in opcodes and the 128-byte limit. The space scanner returns early for an ASCII byte other than a tab or space.
* The full variant combines these changes. Its command is 178,856 bytes, up from 176,739. No producer, planner, packer or writer code changed in this comparison.

| Route | Reader ms | Total elapsed ms | Child CPU ms |
|---|---:|---:|---:|
| Previous reader | 382.986 | 659.442 | 500.096 |
| Octets | 331.742 | 605.622 | 445.697 |
| Tokens | 353.690 | 629.659 | 474.022 |
| Full HIA | 301.802 | 576.679 | 422.613 |
| Rust planner and records | 302.442 | 585.726 | 430.507 |
| C++ planner and records | 301.388 | 575.749 | 420.610 |

The table gives separate medians over 24 passes. [Paired measurements](summary.json) match the block and pass before comparison. Octets alone saved 52.113 ms. Tokens alone saved 28.300 ms. The full change saved 82.289 ms across the complete pipeline and 83.484 ms in the reader. The two complete blocks improved by 12.11% and 12.78% respectively.

The two optimized native combinations share the full HIA reader and the HIA writer. The paired HIA advantage was 1.60% against the Rust combination (20 wins out of 24) and 0.57% against C++ (15 wins). The separate C++ median is 0.930 ms below the HIA median. These small differences depend on pairing and shared host conditions. They do not establish an advantage over complete Rust or C++ toolchains.

## Evidence and limits

[compare_reader.py](compare_reader.py) binds a separate instance of the previous benchmark to the four reader commands. The original [workspace benchmark](../hia_records_flow/README.md) fixes the producer, controls, independent graph and record references and native optimization settings. The source is Hepta `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`. Each pass uses 62 original HIA sources, 71 reader and packer invocations each, 256 workspace segments and 20,580,952 final workspace bytes. The 66,240 timed commands include process startup and pipe I/O. The outer timer includes framing, transfer checks and reassembly. Child CPU sums user and system time. Initial loading, compilation and the final comparison to the workspace reference are outside the timer.

[Block zero](flow-0.csv) used all 32 logical CPUs. [Block one](flow-1.csv) used logical CPUs 3 and 6 on separate cores. The host was a shared AMD Ryzen AI MAX+ 395 with one-minute load averages from 49.9 to 51.7 at block boundaries. All observations are retained.

[check_reader.py](check_reader.py) exercises the four timed HIA variants and the earlier unmodified reader from the same clean checkout. For every reader the original compiler and its Agent assembly command produced identical bytes. All ten executable configurations agreed on 71 complete frames and [6,350 syntax and byte controls](validation.json), including 1,051 successes and 5,299 refusals. All five programs also matched the complete dirty output and scratch bytes for 97 interpreter cases each.

The first differential harness stopped on the original command's exit code 3 at the resource bound. The rerun preserved each boundary input and checked its exact expected exit code and bytes separately. The [80 line and width controls](limits.json) include 18 successes, 18 syntax refusals with exit 2 and 44 resource refusals with exit 3. Every refusal required empty stdout and stderr. [Offline tests](test_scan.py) also compare the eight-byte predicates against scalar checks for all 65,536 adjacent byte pairs at each of seven offsets.

## Replay

Place the three experiments `hia_records_flow`, `hia_records_reader` and `hia_records_scan` beside each other. Run from this directory.

```bash
python3 -I -S -B test_scan.py
python3 -I -S -B analyze_scan.py | cmp - summary.json
```

For a fresh Linux x86-64 trial, first run the [previous build](../hia_records_reader/README.md#correctness-and-reproduction). Retain all absolute paths and the original source checkout. The candidate remains an independent command for the experiment.

```bash
set -eu
umask 077
WORK="$OUT/scan"
mkdir -m 700 "$WORK"
python3 -I -B reader.py "$ROOT" full | cmp - full.hepta
python3 -I -B compare_reader.py --root "$ROOT" --compare "$COMPARE" --flow "$FLOW" \
  --originals "$FLOW/bin" --driver "$T/runs/build-0/lanes-2" --cpus 3 6 --output "$WORK/results"
python3 -I -B check_reader.py --root "$ROOT" --flow "$FLOW" --results "$WORK/results" \
  --compiler "$SEED" --driver "$T/runs/build-0/lanes-2" --agent "$(dirname "$SEED")/exec" \
  --output "$WORK/validation"
python3 -I -S -B analyze_scan.py --records "$WORK/results" \
  --controls "$WORK/validation/validation.json" > "$WORK/summary.json"
```
