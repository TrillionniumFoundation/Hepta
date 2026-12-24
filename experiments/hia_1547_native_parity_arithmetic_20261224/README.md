# Pure native HIA edge-swap result-preserving source rewrite on admitted #1547 B3

Actual independent Dot comparison on exact source #1547 commit `602a667de5125103ae3155b8437ac2fd89a03887`, source tree `962612386ae81e0de91d56c3e659bf860b413adc`, 2,296 source manifest members; earlier original matching-source cold PASS SHA `6d7ecdaa8dbe6bc479d1320fc8d74d4ffaf78e2273bed9b15585ca43762638d7` under 180+3, full 11 outer/5,157 nested checks. Later same-source repeat did FAIL, separately preserved SHA `17541af6edcca651ec7bf91017a94aaf48bcdf52fc2a5cd4e943e00ae65b0bba`; that failed repeat conferred no admission. Original `admit_cold_build`, exact source tree and B3 bytes `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96` checked before and after.

The original five raw stock fixture bodies exactly match #1567 source SHA `33522e8849ad2ebf64f25d3c1b3edb89a76e8cba69cf1c7dde005fd561296111`; canonical source Core SHA `94d42e3071799677aace072d60c60fdc6013540c34a1b4f62a1db43a2983a6e0`. The actual Dot stock object, linked ELF and text are byte-identical to that prior physical negative stock result: 2448-byte object SHA `52351b224a67e31b8f7659c9757f068bacef8d69bc1f46f6df6c3d130fc91544`; linked ELF SHA `c36a2eaa20961eab799672edfbf9c845784fdff2b7dca516377808a0a209c5f0`; text SHA `63f4974d98f2155cc8f4ac8df32dc4d389404ddf37c23c4b191755a833f37a9d`. All five deterministic corpus hashes also independently match the #1567 physical reference input report.

The new pure HIA `parity.hepta` source SHA `6b64f73d5832cf5985b4a06e7d790ea60b7f90fda5ab1d79f6bd437d4a2a35fc` and canonical Core `f40f19d54ef2f4d86b4d889ab3474b66d488b176db25ee17c96785d554cd3542` alter only the edge_swap raw and canonical function; four other functions remain exact. The independent two-case ordered-pair recurrence and ordinary unsigned countdown induction establishes the same mathematical modulo-u64 returned result for all logical inputs under ideal termination. Stock comparison only n<=1024. Candidate-only high-n controls do not imply equal finite VM steps, timeout, service lifecycle or generic machine refinement.

Actual current admitted B3 directly produced both target ELF objects; ordinary GNU ld linked them. No generic hosted machine emitter or C++ target codegen for HIA. C++ G++14.2 only compiled a shared identical dynamic benchmark caller. Exact no imports/relocs, complete actual sealed linked bytes and all public symbol addresses plus live executable text equal before/after. 40,960 full native paired correctness calls, 196 extra candidate-only high-u64 n cases, all exact. 1,843,200 timed calls across all five fixtures, 5 rotated rounds ×9 repeats ×4096 rows per arm. Total timing including warmup 41.290593 ms; exact checksums all rounds. Owner exited 0, ECHILD and leader reaped, cleanup0.944516ms under separate60+3 bound. All older stock negative results, other source capabilities and separate #1572 hosted explicit plan comparison retain their original scope.

|Fixture|Stock median CPU ns/call|Parity module median CPU ns/call|Paired CPU speedup|Wins/5|
|---|---:|---:|---:|---:|
|sum_2|5.804|5.290|1.098|5|
|sum_8|8.187|8.114|1.011|3|
|affine17|5.713|4.867|1.198|4|
|branch_mix|7.271|8.156|0.810|2|
|edge_swap|114.033|4.812|24.552|5|

Edge paired wall speedup24.519, median savings109.403ns/call, min observed105.298ns. Other four unchanged source functions have placement/host measurement variation (including adverse branch_mix); no speed claim attributed to their source. Cross-host #1567 C++/Rust numbers are not directly compared to these Dot timings. This is an explicit contextual source algorithm improvement on the selected finite corpus, not generic machine code optimization or universal language ranking.

|Arm|Native compile ms|Compile transport wall ms|Link ms|Object bytes|Linked text bytes|Linked ELF bytes|
|---|---:|---:|---:|---:|---:|---:|
|Stock|2.746|135.528|4.198|2448|1663|13232|
|Parity|3.377|102.505|6.084|2176|1389|13232|

Actual parity object SHA `2caa4e3447829b79fbc9d8c8f1be0e38cee8640acd505c937ac08df9e6812044`, linked ELF `4d7d8127dc5f6225f9853de41d1b9514872c4f3db6ba08693e5864468981f34f`, text `d94ae4de6a2ed3d16ffbecae792c0e55158a21441016ccf59d6c4c3dc01c4207`. One-shot native compile elapsed rose0.631ms, while observed transport+link wall fell; not a portable compile-cost claim. At observed minimum wall saving the positive compile-only incremental native elapsed cost would require roughly6,000 edge calls **if** that saving holds; other lifecycle/proof/cache/rewrite costs unpriced. No default adoption.

## Reproduction

Original #1567 exact helper source files `stock.hepta`, `benchmark_stock.py` from commit7c8bfaeb8adeafa95fde06aed12da8123378dea0, path `experiments/hia_1549_pure_arithmetic_cpp_rust_20261224/`. Public harness `run_parity_dot.py SOURCE_ROOT COLD_REPORT REPEAT_REPORT OUTPUT STOCK_HELPERS ADMISSION_HARNESS BALANCED_HELPERS` parameterizes private path configuration of actually executed harness; ADMISSION_HARNESS is the published path-parameterized #1561 `benchmark_dot.py` with unchanged admission/tree functions, BALANCED_HELPERS the exact #1544 generator/checker/benchmark helper bundle. The source-only root and original cold/nested/B3 report paths must remain exact; OUTPUT must not exist. The public harness includes the same explicit source, benchmark/caller, proof and checks, with only path configuration and existing admission helper import generalized; actual executed and published digests in compact owner summary. Exact original report bytes are unmodified. No source contract changes, failed receipt retagging, generic codegen substitution, ordinary runtime adoption or production claim.
