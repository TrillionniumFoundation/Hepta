# Exact matched SysV native HIA spill versus optimized C++/Rust, every return checked

Independent follow-up to #1884, not a new compiler/profile or a general performance claim. Both historical #1884 reports (cb1c54fd… and 5b28cf2f…) and #1880 spill report ad193381… were pinned. All 57 original already-qualified HIA source/Core/object/linked artifact identities and full mapped text were checked; HIA was not recompiled, repartitioned, or remapped to bypass a refusal. The same original per-artifact sealed mapping admission checks passed unchanged. The exact prior 512 four-u64 input tuples were used in every graph and every arm.

C++ (GCC 14.2.0, -O3 -march=native) and Rust (1.95.0, opt-level=3 target-cpu=native) reference functions are generated directly from the ordinary verified Core of each same graph, with unsigned 64-bit wrap, precise signed/unsigned compare and select, and return-slot semantics. Independently checked each of the 1,131 source operations per repeat, entire source spellings, and an all-input SMT source lemma for C++ signed-order sign-bit transform. This is a source equivalence lemma and finite actual compiled-reference testing, not a machine proof for arbitrary Rust/C++ code.

## Actual results (two complete independent runs)

All 57 functions were called using the same SysV indirect call boundary on Dot Linux x86-64, CPU 8 (process affinity restored after each run), identical 512 tuples, 256 repetitions each sample, 12 rounds per graph; each of the six arm permutations occurred twice. Unlike #1884's checksum-only timed loop, **every individual warm and timed return is compared against independently precomputed expected output** inside the identical harness for all three arms; every checksum is also checked. This common comparison overhead changes absolute timing, so do not compare absolute latency across campaigns. The unchanged original ABI observer additionally checks full RAX output, six nonvolatile GPRs and stack pointer for each input and arm.

Two runs totaled 537,919,488 actual checked timed calls, 2,101,248 checked warm calls, 175,104 fresh full original-observer ABI calls, 4,104 actual timing samples. Actual numeric receipt bytes were identical across both new repeats and to the previous #1884 matrix. Both newly compiled baseline sources and binary hashes repeated exactly. Every sealed file and every function's full text remained unchanged before/after calls. Offline independent readback validated all identities, 8,204 source/identity/order/sample checks and 175,104 numeric results; all losses retained.

Paired ratio is reference CPU time / HIA time (>1 favors HIA).

| exact group | comparator | Run 1 ratio | Run 2 ratio | graph median HIA wins (run1/run2) |
|---|---|---:|---:|---:|
| all 57 | C++ / HIA | 0.8864 | 0.8466 | 14/19 of 57 |
| all 57 | Rust / HIA | 0.8353 | 0.7928 | 10/12 of 57 |
| original 55 | C++ / HIA | 0.8995 | 0.8596 | 13/19 of 55 |
| original 55 | Rust / HIA | 0.8329 | 0.8109 | 10/12 of 55 |

HIA is slower in both aggregate campaigns versus each tuned reference on this workload. #1884's improvement versus earlier full-stack HIA is real but does not establish outperforming C++/Rust. No universal superiority, platform-wide qualification, deployment, or default change.

Report SHA-256s: **1ec2642734426b66889a8810377f08062bbbfaa9c764cb98a4a687892060195a**, **1fccf8a4855e3746174daa6aa2a8a7fd90da17fec91e640f8f2a7572475948ee**. Compact receipts preserve every actual numeric, timing, warm/timed checksum and per-arm call count, shared inputs only deduplicated losslessly. Per-call return equality is enforced during execution, not claimed as individually persisted timed rows. Both compiler-source files and all 114 exact observed compiler reference text bodies are retained, not their full shared libraries.

## Reproduce without changing qualification
Use exact #1616 ordinary source/mapping helpers, and the retained exact local #1880 spill artifacts and #1884 reports (see pins in compare.py) and exact prior observer. No substitution for missing or refused artifact/identity; do not change validation or earlier refusals. Run compare.py with separate output and output-repeat directories, using original ordinary descriptor/static object helpers from #1880. Independently run readback.py and pack.py. Two repeated baseline references are generated under isolated outputs; GCC and Rust compiler identities/versions and flags are in the reports. No heavy toolchain setup or target promotion is part of the experiment.
