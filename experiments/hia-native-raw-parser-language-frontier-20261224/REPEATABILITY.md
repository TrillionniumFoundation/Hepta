# Independent fixed-corpus parser timing stability readback

Source: #1979, exact commit `2d54df019b453015e5fc5f20a87fea4bb3aa42a1`. This read-only data audit independently compares 16 raw timing logs against the two published BENCH JSONs. It validates every one of 1,056 timing rows, 768 paired ratios, per-arm median CPU ns/byte, full permutation balance, same-round byte counts/checksums, previous win/loss totals and aggregate 1,099,392,000 historical timed byte calls. The original calls are **not** newly executed.

| Candidate | Comparator | Winning campaign medians | Winning paired rounds | Geometric mean of campaign medians |
|---|---|---:|---:|---:|
| Prior HIA | C++ | 0/8 | 21/96 | 0.92895 |
| Prior HIA | Rust | 8/8 | 87/96 | 1.12481 |
| New HIA layout | Prior HIA | 6/8 | 109/192 | 1.03708 |
| New HIA layout | C++ | 3/8 | 96/192 | 0.98975 |
| New HIA layout | Rust | 8/8 | 137/192 | 1.25990 |

Ratio >1 favors HIA. New HIA/C++ heldout geometric mean is 0.97545, with 1/4 campaign medians winning; calibration 1.00425 with 2/4 winning. The candidate wins both references in 81/192 individual rounds, loses both in 40/192, and has mixed or tied outcomes in 71/192. Only three of eight campaign medians favor HIA against both references. The layout improvement is therefore mixed and does not clear a consistent C++-superiority target. The fixed corpus is not a random sample of broad application workloads, and timed byte calls cannot be treated as independent repetitions.

The standalone `audit_parser_repeatability.mjs` accepts the original experiment directory, verifies pinned Git blob SHA-1 for all inputs, then reads only existing numeric logs and summary data. It writes canonical descriptive JSON to stdout. The core function was executed independently on connector-returned data; repeat output and five negative controls passed, recorded in REPEATABILITY-TESTS.json. The Node file-read wrapper was not executed in this environment.

No changes to HIA program, machine layout, compiler, admission, production, default, proof gate, or executable artifacts are included.
