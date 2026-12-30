# Frozen batch proposal and first holdout

A local agent can propose a registered HIA image for a batch, report a
reason for abstaining and charge the choice to the batch. This experiment
evaluates a deterministic policy outside the runtime. No service, model,
remote code, code generation endpoint or default dispatch is enabled.

The [policy](policy.py) and [holdout](holdout.py) were frozen before any of
these 11 inputs were generated. The [driver](measure.py) checks their SHA-256
digests. Training uses only the pinned [scanner](../hia_leaf_pairs/results.json),
[histogram](../hia_leaf_lanes/results.json) and original corpus receipts. For
each profile it requires at least 18 wins in 24 rounds against HIA tables on
each applicable training input. It estimates potential time savings from the
sixth smallest paired difference per byte, using the least favorable input.
The resulting rates were 1,218 ps/byte for paired and 132 ps/byte for lanes.
The same lower quartile against equally wide C++ and Rust was negative on
every training input. These estimates provide no guaranteed benefit.

The proposed interface passes a trusted context, batch bytes and prevalidated
registry metadata to `decide`. A different program, CPU, target, page size or
malformed resource context blocks the request. Callers explicitly enable
experiments. One decision covers all chunks. The expected benefit must exceed
twice a 250 µs reserve, ignoring partial chunks. Histograms require chunks of
at least 16 KiB and a byte appearing at least 64 times in a 1,024-byte sample.
JSON marking requires at least 256-byte chunks. Cold images require offline
review even if the cost estimate fits. A real runtime must validate image
identity and residency itself and enforce isolation and resource limits.

## First independent results

The [raw report](results.json) retains 55 warmups and 550 measured processes
on CPU 5 of a shared AMD EPYC 9V74 host. Columns show median within-round
time ratios. Counts in parentheses give rounds under one out of ten.
The candidate columns describe forced runs even when the policy abstained.
C++ and Rust used the same algorithm width as the forced candidate.

| Input | Decision | Dispatch / tables | Candidate / tables | Candidate / C++ | Candidate / Rust | Choice µs |
|---|---|---:|---:|---:|---:|---:|
| hot | lanes | 1.0341 (4) | 1.0913 (3) | 0.9709 (6) | 0.7750 (9) | 103.63 |
| diffuse | diffuse bytes | 0.9510 (6) | 1.1318 (4) | 1.1795 (3) | 1.2160 (2) | 107.47 |
| shift | diffuse sample | 0.8535 (7) | 0.8433 (7) | 0.9512 (7) | 0.8928 (6) | 109.60 |
| short | small chunks | 1.0515 (4) | 0.9631 (6) | 0.9861 (5) | 0.2345 (8) | 25.04 |
| stack | frame budget | 1.1238 (3) | 1.2200 (3) | 1.0236 (4) | 0.9557 (7) | 24.43 |
| cold-hist | build cost | 1.0131 (5) | 1.0610 (2) | 1.1402 (4) | 0.7946 (8) | 103.92 |
| plain | paired | 0.4322 (9) | 0.3904 (10) | 0.9757 (7) | 0.9242 (7) | 37.15 |
| escaped | paired | 0.4442 (10) | 0.5762 (9) | 0.9001 (7) | 0.8710 (7) | 36.06 |
| tiny | small chunks | 1.0589 (4) | 1.1729 (2) | 1.9695 (0) | 2.3584 (0) | 26.08 |
| mapping | page budget | 0.9544 (6) | 0.4481 (10) | 0.9504 (8) | 0.9288 (6) | 25.54 |
| cold-json | build cost | 0.8166 (6) | 0.3624 (10) | 0.9001 (7) | 0.9128 (9) | 36.80 |

Only three routes selected a candidate. Both JSON cases benefited against
tables. The all-zero histogram selected lanes and regressed. The sparse probe
missed the central hot region in shift. For tiny seven-byte chunks the forced
paired implementation lost every round to both controls. These examples
constrain any broader dispatch claim.

## Time and resource accounting

The Python parent times construction of the context and one call to the
selection function over existing in-memory bytes. The decision chooses the
actual library passed to the observer. Dispatch time adds this measured cost
to the observer's native interval, including chunk calls, state and writes.
There is no single end-to-end interval in this first run. A fresh child loads
the selected library outside its timed region, so residency is a supplied
scenario flag. Process launch, workspace setup, loading, prefaulting, registry
checks, model fitting, oracle comparisons and any agent communication are
excluded. An abstention runs the identical tables image in another process.
The resulting timing differences indicate noise. They cannot be credited as
savings. No net runtime or service-level gain is established.

The driver verifies registered builds by digest, counts mapped 4 KiB pages
from PT_LOAD, and reads private frame reservations from disassembly. Paired
requires 22 pages and 48 bytes. Lanes requires six pages and 6,192 bytes.
The limits cover the additional image and private function frame only.
They omit loader allocations, wrappers and the rest of the runtime. Each cold-build
trial measures one fresh interpreter build through assembly, emission,
linking and identity checks. The filesystem cache was uncontrolled.

| Candidate | Three build observations in ms | Cost used in ms |
|---|---|---:|
| paired | 2227.755, 568.333, 1443.239 | 2227.755 |
| lanes | 681.345, 979.204, 471.017 | 979.204 |

These six separate trials inform the gate. Neither cold scenario builds code
during dispatch. No savings were inferred by amortizing a build over future
requests.

## Replay

The audit reconstructs all inputs and output oracles, checks decisions,
balance, charges and sample counts, and recalculates every ratio. Each
observer validates all bytes, returns and output canaries. Each arm occupies
each position twice and each ordered pair of distinct arms is adjacent twice
per input. Fresh runs require the matching Linux x86-64 host and toolchain
including G++ 14.2, Rust 1.90, GNU binutils 2.44 and Python 3.12.16 to
reproduce pinned artifacts.

```sh
python3 -IB experiments/hia_leaf_context/test_policy.py -v
python3 -IB experiments/hia_leaf_context/audit.py
out=$(mktemp -d)
taskset -c 5 python3 -IB experiments/hia_leaf_context/measure.py "$out/fresh"
python3 -IB experiments/hia_leaf_context/audit.py "$out/fresh/results.json"
```
