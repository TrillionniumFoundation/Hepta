# Explicit scalar leaf: matched finite ABI measurement

Captured source: c9f3ca809e96df6832f797cce9139e970fd787dc (PR #1263, including #1259). This evidence predates the combined selfhost-shared integration and qualifies only this exact source and the declared profiles.

The new leaf entries are statistically comparable to GCC and Rust for this small function. This does not establish a language-wide advantage. Canonical/v4 wrapper paths remain slower in the same paired run.

## Measurement

CPU: AMD RYZEN AI MAX+ 395 w/ Radeon 8060S; pinned logical CPU 31. Frequency and co-tenancy were uncontrolled. GCC: g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0. Rust: rustc 1.100.0 (0ef1bc386 2026-11-09).

The same unresolved uint8_t function-pointer loop measures affine(x) = (3*x+1) mod 256. Each of 31 rounds shuffles all 8 arms (seed 764391), warms each for 200,000 calls, then measures 2,000,000 dependent calls with CLOCK_MONOTONIC_RAW. The driver checks all 256 inputs for every image before timing. All 248 original rows remain unchanged in measurements.csv.

GCC flags: C++20, -O3 -flto -march=x86-64 -mtune=generic -fPIC -shared -fno-exceptions -fno-rtti. Rust flags: edition 2021, cdylib, opt-level=3, lto=fat, codegen-units=1, panic=abort, target-cpu=x86-64. Full argv and versions are retained.

| Variant | Median ns/call | Paired ratio/GCC (95% interval) | Paired ratio/Rust (95% interval) |
| --- | ---: | ---: | ---: |
| hia_add_canonical | 3.014719 | 2.011323 [2.005040, 2.014452] | 2.010845 [2.007508, 2.019407] |
| hia_mul_canonical | 2.838344 | 1.870396 [1.865022, 1.877257] | 1.871291 [1.863944, 1.878999] |
| hia_mul_explicit_v3 | 2.833010 | 1.862161 [1.861131, 1.869362] | 1.866497 [1.858683, 1.871544] |
| hia_mul_explicit_v4 | 2.828406 | 1.860467 [1.857076, 1.865148] | 1.862146 [1.856669, 1.868300] |
| hia_leaf_v1 | 1.519878 | 1.000292 [0.997733, 1.002618] | 1.003102 [0.998641, 1.005005] |
| hia_leaf_v2 | 1.521360 | 0.999805 [0.997541, 1.003987] | 1.004103 [0.994975, 1.005675] |
| rust_o3_lto | 1.519232 | 0.998339 [0.995565, 1.002137] | 1.000000 [1.000000, 1.000000] |
| cpp_gcc_o3_lto | 1.522163 | 1.000000 [1.000000, 1.000000] | 1.001663 [0.997867, 1.004455] |

Ratios are computed within each round and summarized by their median, not by dividing separately pooled medians. Intervals use indices 249 and 9749 of 10,000 bootstrap resamples of the 31 paired ratios; deterministic Python RNG seed 729412. They describe this finite run and do not cover all host variability or other programs. Lower ratios favor HIA.

## Exact bytes and boundaries

All six HIA objects/final ELFs received fresh independent supplied-byte SMT checks: SAT nonvacuity plus four UNSAT violation obligations. Each HIA image was separately loaded from a sealed owned descriptor, bound to its live bytes, and observed for all 256 inputs under four high-bit patterns (1,024 full-RAX observations), with binding checks before and after. These are conditional Core/ISA/ELF model and pinned-Z3 results, not kernel proofs of Python or complete hardware.

Sealed full-RAX observations precede timing. The C timing driver opens separate mappings and checks narrow ABI outputs; it does not perform that sealed live-binding observation inside its timed process. Full-RAX normalization is an additional HIA guarantee; the same C/Rust uint8 ABI comparator only requires the low-byte result. The comparator was not weakened to obtain a speedup.

Leaf scope: one u8 argument/result, one block, <=64 effect-free operations, explicit complete register/instruction plan, no wrapper/frame/spills/imports/relocations. V2 reduces this fixture from 47 to 38 text bytes; the measurements do not establish a timing advantage over v1. Neither profile is a default or MCP producer.

Core, plans, proof/query JSON, exact HIA object/final ELF hex, comparison entry disassembly and artifact hashes are retained. Decode .hex files to recover exact HIA ELF bytes. Comparison libraries can be rebuilt with the retained sources/flags. Search, AI, build, proof, transfer and deployment costs are excluded from ns/call. Build elapsed fields cover different preparation/proof paths and are not a matched build-cost comparison.

## Reproduction and custody

Install the recorded tools and z3-solver 4.15.4.0. Check out the exact source commit in a separate directory. Set HIA_BENCHMARK_SOURCE to it and HIA_BENCHMARK_OUTPUT to a new nonexistent directory, then execute the retained run.py with Python. Only source/output path selection was made portable; driver, comparator, budgets and order are preserved.

Private operator paths in published text are replaced by $AUDIT_ROOT, $EVIDENCE_DIR or $RUSTC. Semantic bytes, measurements, SMT queries, identities and hash values are unchanged. These reports are path-redacted derivatives, not newly executed proof receipts. PUBLIC_MANIFEST.json records original source hash, published hash and transformation. COMPLETED_CAPTURE_SHA256.json inventories the completed raw capture, including raw artifacts retained privately. The original intermediate runner manifest is not used as final custody evidence.

