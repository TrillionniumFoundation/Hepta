# C++ v8 complete descriptive results

The fresh full campaign and independent raw-file reader passed: **3942 cases / 82782 samples**.
The table below uses only the fresh shuffled comparison phase (1661 cases / 34881 samples).
Ratios are baseline median time divided by named-arm median time. Values above 1 indicate a lower measured median for that named arm; they are descriptive, not significance tests.

| Mode | Arm | Cases | C++ / arm geometric mean | Rust / arm geometric mean | Lower median than C++ |
|---|---|---:|---:|---:|---:|
| copy | c | 92 | 0.9927 | 0.8882 | 51/92 |
| copy | cpp | 92 | 1.0000 | 0.8947 | 0/92 |
| copy | direct-packed-u32 | 92 | 0.0103 | 0.0092 | 0/92 |
| copy | rust | 92 | 1.1177 | 1.0000 | 79/92 |
| copy | verified-avx2-128 | 92 | 1.1977 | 1.0716 | 75/92 |
| copy | verified-avx2-copy-byte-tail | 92 | 0.7178 | 0.6422 | 44/92 |
| copy | verified-avx2-copy-endpoints-fast | 92 | 1.2434 | 1.1125 | 77/92 |
| copy | verified-avx512-256 | 92 | 1.2358 | 1.1057 | 78/92 |
| copy | verified-avx512-copy-byte-tail | 92 | 0.6555 | 0.5865 | 42/92 |
| copy | verified-avx512-copy-endpoints-fast | 92 | 1.2720 | 1.1381 | 84/92 |
| copy | verified-sse2-16 | 92 | 0.5898 | 0.5277 | 24/92 |
| copy | verified-sse2-64 | 92 | 0.7212 | 0.6453 | 44/92 |
| scalar | c | 1 | 1.0010 | 0.9990 | 1/1 |
| scalar | cpp | 1 | 1.0000 | 0.9980 | 0/1 |
| scalar | rust | 1 | 1.0020 | 1.0000 | 1/1 |
| scalar | scalar-direct | 1 | 0.4891 | 0.4881 | 0/1 |
| scalar | scalar-verified | 1 | 0.9986 | 0.9966 | 0/1 |
| sum | c | 23 | 0.9929 | 0.6068 | 14/23 |
| sum | cpp | 23 | 1.0000 | 0.6111 | 0/23 |
| sum | direct-packed-u32 | 23 | 0.0239 | 0.0146 | 0/23 |
| sum | rust | 23 | 1.6365 | 1.0000 | 22/23 |
| sum | verified-avx2-128 | 23 | 1.6992 | 1.0383 | 16/23 |
| sum | verified-avx2-bounded-one | 23 | 2.2366 | 1.3667 | 22/23 |
| sum | verified-avx2-bounded-tail | 23 | 2.3576 | 1.4407 | 23/23 |
| sum | verified-avx512-256 | 23 | 1.5459 | 0.9446 | 13/23 |
| sum | verified-avx512-bounded-one | 23 | 2.5196 | 1.5397 | 23/23 |
| sum | verified-avx512-bounded-tail | 23 | 2.5017 | 1.5287 | 22/23 |
| sum | verified-sse2-16 | 23 | 1.3727 | 0.8388 | 20/23 |
| sum | verified-sse2-64 | 23 | 1.4905 | 0.9108 | 20/23 |
| zero | c | 23 | 0.9924 | 0.9985 | 13/23 |
| zero | cpp | 23 | 1.0000 | 1.0061 | 0/23 |
| zero | direct-packed-u32 | 23 | 0.0102 | 0.0103 | 0/23 |
| zero | rust | 23 | 0.9939 | 1.0000 | 11/23 |
| zero | verified-avx2-128 | 23 | 0.7599 | 0.7646 | 7/23 |
| zero | verified-avx2-bounded-one | 23 | 1.0346 | 1.0409 | 14/23 |
| zero | verified-avx2-bounded-tail | 23 | 1.0106 | 1.0168 | 13/23 |
| zero | verified-avx512-256 | 23 | 0.6159 | 0.6197 | 8/23 |
| zero | verified-avx512-bounded-one | 23 | 1.1185 | 1.1254 | 16/23 |
| zero | verified-avx512-bounded-tail | 23 | 1.0746 | 1.0812 | 16/23 |
| zero | verified-sse2-16 | 23 | 0.6187 | 0.6225 | 5/23 |
| zero | verified-sse2-64 | 23 | 0.7707 | 0.7754 | 5/23 |

Every case is retained in all-comparison-cases.csv. One equal weight is assigned to each fixed length/layout in the descriptive geometric mean.
No best-of-HIA selector or workload weighting is inferred from the measurements.

Owner time through its final report persistence: 707.9770365473814 seconds.
Durable job creation through authoritative terminal publication: 708.901 seconds.
Nested command/build/owner totals overlap. Development model and operator costs remain unknown; no economic-total or generalized-speedup claim is made.

## Limits

- One physical x86-64 host and CPU15; no exclusive-core or independent repeat-run claim.
- 23 fixed lengths and declared phase0 layouts; not every alignment or allocation geometry.
- 21 consecutive warmed batches per case are not an independent population sample.
- All named HIA profiles are shown; no post-hoc best-HIA selector is reported as a deployed algorithm.
- Valid pointer/extent C ABI kernels; no general application, installed native delivery, or economic superiority claim.
- Development model and operator costs remain unknown.
