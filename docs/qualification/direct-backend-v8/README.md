# Prospective direct-backend matched-ISA comparison

This v8 experiment is frozen before performance sampling. It is a separate comparison and preserves every original v6/v7 protocol, driver and result.

The producer parent is D2 `458e7b1d74dc3b8d31c19e853b1b0956298516ba`. The declared machine is configured host `desktop`, observed Intel Xeon E5-2673 v3, Linux x86-64 with AVX2 and without AVX512. CPU affinity is recorded; it does not imply exclusive ownership.

## Complete comparison

All six arms execute every one of 138 identical mode/length/layout cells: GCC C, GCC C++20, Clang C++20, Rust, the existing HIA direct packed-u32 ABI and the verified HIA AVX2 profile. This is 828 cases and 17,388 actual timed samples. All 828 candidates/layouts must first pass the original driver's untimed actual calls. The original fixed-layout driver and independent full sample checker remain byte-identical. Every arm occupies each ordering position exactly 23 times.

C/C++ use `-march=x86-64-v3 -mtune=generic`; Rust uses `target-cpu=x86-64-v3`. HIA's explicit profile is AVX2. The actual glibc file, memcpy IFUNC, compiler implementations, every deployed library, dynamic dependencies and all source bytes are recorded before and after. The C++ standard-library implementations use accumulate for sum/OR and memcpy for copy, with the same valid-input C ABI.

Each command uses the original Linux subreaper owner, with a 120-second work maximum and 3-second cleanup maximum. The complete prospective campaign has its own 7,200-second cap. None of these changes any original cold, release, v6 or v7 budget. The campaign fails on any incomplete command, validation, proof, sample inventory, runtime identity or cleanup.

## Actual cost and scope

Every build, independent proof, validation-only call, complete measurement command, deployment copy and campaign wall time is retained. Child CPU includes the owner and its fully reaped descendants. Parent CPU is recorded separately. Measurement command time includes loading, validation and warmups; inner native-call times are also retained. The deterministic campaign makes no model request. Assistant authoring/research tokens and billing are unknown and are not zero or an all-in Agent result.

This bounded valid-input kernel experiment does not establish whole-language speed, arbitrary input equivalence, every alignment, identical physical addresses, or native self-hosted compiler qualification. Existing HIA hosted authoring and final-byte proof are identified as such. Real Agent/NDU evaluation remains a separate prospective experiment.

## Verification before measurement

The retained registration observer actually checked the complete denominator and six-position balance, rejection of a changed protocol count, and rejection of four invalid layout/timing receipts. The registration receipt records zero executed performance samples. The earlier partial checkout timeout remains a failure; a fresh minimal exact D2 checkout passed after reading 368 files / 5,991,690 bytes in 64.71 seconds.

Run the complete experiment from its clean exact prospective commit:

```text
python -I -B tools/benchmark_hia_matched_isa_v8.py --output /absolute/fresh/output --cpu 2 --expected-head EXACT_PROSPECTIVE_COMMIT
```

A complete execution result is required before interpreting performance. No winner is asserted by this source registration.
