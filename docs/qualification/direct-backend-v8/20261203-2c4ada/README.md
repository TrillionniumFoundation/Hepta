# Direct-backend v8: complete six-arm observation

This evidence records the frozen **828 cases / 17,388 samples** on configured host `desktop`. All 828 untimed validations, all 10 loaded-library ISA/RX checks, and every registered timed sample passed. The actual campaign returned exit 0 with complete, durable output. Its scope is finite valid-input memory kernels under this exact protocol and machine configuration.

## Identity and retained protocol

- Source: `f2bed23a96a82c4dbd7ef996ef4970def2806c9c`; tree `a2d7deffd812d6a35a31595f226ab62383084d26`.
- Registration parent: `a36136d6b8afadf432977139e29cfe5f16d3bdd0` (#1032).
- Source draft PR: [#1040](https://github.com/TrillionniumFoundation/Hepta/pull/1040).
- Frozen protocol SHA-256: `2dbd9ffb043871079871e8ecad3afb4981d1e5f7c17a609ac12776f0f7f7f748`.
- Original C++20 reference, driver, layouts, inputs, arm rotation, repetition counts, command ownership and limits remain unchanged.
- The original v7 **2,281 cases / 47,901 samples** remain a separate, unchanged gate. This v8 execution does not qualify or replace v7.
- Six arms: GCC C, GCC C++20, Clang C++20, Rust, HIA direct packed-u32 and HIA verified AVX2.
- Per-command work/cleanup remains **120 s + 3 s**; whole-campaign limit remains **7,200 s**. Actual elapsed time: **1550.008 s**.
- Machine: `qian-qi`, Intel Xeon E5-2673 v3 @ 2.40 GHz, Linux 7.0.0-43, glibc 2.39, CPU 0 affinity. Affinity does not imply an exclusive CPU. Recorded load averages were 12.77 11.89 12.65 14/4382 3616520 before and 13.58 14.00 13.71 13/4362 3697989 after.
- Compilers: GCC/G++ 13.3.0, Clang 18.1.3, Rust 1.95.0. Exact executable paths, hashes, versions, runtime dependencies and flags are retained in the result and summary.

## Complete performance distribution

A ratio above 1 means that HIA was faster for the same cell. Every registered cell is included. These are descriptive ratios of complete per-cell medians; no significance or universal performance claim is made.

| HIA arm | Reference | Wins / ties / losses | Geometric mean reference / HIA | Median reference / HIA | Min–max ratio |
| --- | --- | ---: | ---: | ---: | ---: |
| hia-direct-packed-u32 | c-gcc | 0 / 0 / 138 | 0.010 | 0.012 | 0.001–0.185 |
| hia-direct-packed-u32 | cpp-gcc | 0 / 0 / 138 | 0.010 | 0.012 | 0.001–0.185 |
| hia-direct-packed-u32 | cpp-clang | 0 / 0 / 138 | 0.010 | 0.010 | 0.001–0.177 |
| hia-direct-packed-u32 | rust | 0 / 0 / 138 | 0.010 | 0.012 | 0.001–0.167 |
| hia-verified-avx2 | c-gcc | 80 / 0 / 58 | 1.168 | 1.048 | 0.322–15.988 |
| hia-verified-avx2 | cpp-gcc | 79 / 0 / 59 | 1.164 | 1.039 | 0.321–15.998 |
| hia-verified-avx2 | cpp-clang | 62 / 0 / 76 | 1.068 | 0.999 | 0.322–11.712 |
| hia-verified-avx2 | rust | 56 / 1 / 81 | 1.080 | 0.988 | 0.321–9.629 |

The packed-u32 arm loses all 138 comparisons against each external baseline. The AVX2 arm wins some layouts and loses others. Against Rust its 23 sum cells have 16 wins / 7 losses (geometric mean 2.127), its 23 zero cells have 13 wins / 10 losses (1.107), and its 92 copy cells have 27 wins / 1 tie / 64 losses (0.906). Its overall geometric mean and overall median therefore answer different descriptive questions.

[PAIRWISE.csv](campaign-v3-PAIRWISE.csv) includes all 30 ordered arm pairs for all cells and each of the three modes (120 rows). [CELLS.csv](campaign-v3-CELLS.csv) retains all 828 per-cell medians and maxima. The archive retains every raw sample, checksum, layout and address observation. Timed batches include the unchanged driver's loop and checksum work; no such cost was subtracted.

## Actual ISA and loaded bytes

Each library was loaded in an independent validation process with immediate symbol resolution. The observer follows selected kernel exports through reachable direct control flow and actual resolved GOT pointers, compares mapped executable bytes to their file bytes, and validates reachable instructions against the explicit x86-64-v3 ceiling. It separately refuses EVEX/XOP bytes and unsupported indirect control flow. The exact ENDBR64 compatible-NOP encoding and bounded, proven nonreturning abort frames are explicit boundaries.

All C/C++/Rust actual `memcpy` imports resolved to glibc at file offset **1,609,088**, provider SHA-256 `755a371e86cc9f564ab54f66140747700fb0a103f698f659f2060f707897e09a`. The selected implementation was checked through its actual pointer and bytes. `GLIBC_TUNABLES`, `LD_PRELOAD` and `LD_AUDIT` were not introduced or modified.

The eleven native observer controls include real IFUNC selection, selected AVX-512 rejection, allowed AVX2 with an unselected AVX-512 implementation still present, changed RX bytes, unresolved or unknown targets, prefix-sensitive control flow, same-image relative relocations, and nested Rust abort frames with returning/conditional counterexamples.

The ISA observation applies to the declared kernels in the independent validation processes. It is not a whole-process ISA trace or an instruction trace of every timing subprocess. Invalid-input abort is an explicit boundary.

## Complete cost ledger

The table gives observed wall seconds. Each arm has 138 untimed and 138 measurement commands. HIA has three independently built/validated libraries; the other arms each have one library.

| Arm | Build + proof wall s | Loaded ISA wall s | Untimed validation wall s | Full measurement wall s | Timed batches s | Artifact copy s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| c-gcc | 0.483 | 2.999 | 54.228 | 60.081 | 4.606 | 0.006 |
| cpp-clang | 1.001 | 2.874 | 55.902 | 58.100 | 3.722 | 0.006 |
| cpp-gcc | 0.892 | 3.026 | 54.399 | 60.358 | 4.599 | 0.006 |
| hia-direct-packed-u32 | 2.491 | 8.848 | 55.571 | 855.278 | 696.931 | 0.071 |
| hia-verified-avx2 | 6.246 | 9.516 | 53.959 | 58.151 | 2.906 | 0.016 |
| rust | 1.552 | 3.387 | 55.168 | 62.531 | 3.737 | 0.156 |

Total observed command wall time is **1546.864 s**; child CPU time is **1353.910 s**; parent CPU time is **9.289 s**. Shared observation/driver costs remain explicit and unallocated. Build/proof is combined where the producer exposes no independent split. Measurement command wall includes setup, validation warmups and ownership overhead; timed-batch cost is also retained separately.

The artifact-copy column is the measured fsynced copy of benchmark libraries. Package installation, service restart, rollback and in-campaign model calls are explicitly **not executed**, with null costs. Assistant authoring, previous research and dependency/environment preparation are **unknown**, also null. No all-in Agent/NDU cost advantage follows from these results.

## Durable jobs and independent readback

- Complete campaign: `1a239b0da0c-e37d-22bd`, key `hia-v8-matched-isa-full-campaign-20261203-2c4ada-v3`.
- Independent physical readback: `1a239d2e99b-e37d-23f8`.
- Complete ledger/archive: `1a239d8894c-e37d-2427`.

The independent reader checks all 1,718 physical command receipts and stdout/stderr hashes; all 17,388 samples with the unchanged original validator; exact case/order/layout sets; executable, copied artifact and runtime hashes; actual loaded-library records; source identity and clean state; owner cleanup/reaping; and null unknown/unexecuted costs. The original owner receipt must match all physical fields, its recorded SHA-256, and the successful supervisor envelope.

[READBACK.json](campaign-v3-READBACK.json) is the complete result. [readback.py](readback.py) is the exact independent reader used.

All earlier failures remain in the archive: campaign-v1 stopped before samples on an observer abort-fallthrough refusal; campaign-v2 stopped before builds/samples on shallow Git ancestry; native controls exposed the Rust observer gaps before their fixes; setup/materialization errors remain; and the first readback observer incorrectly compared the physical receipt with its two-field return envelope. The final reader explicitly verifies both extra envelope fields and all unchanged physical fields. No performance case was selectively rerun.

## Archive and integrity

[complete-v8-evidence.tar.gz](complete-v8-evidence.tar.gz) contains **11,052 indexed files**, **64,865,985 uncompressed bytes**, plus the file manifest. Source code is retained at the exact Git commit above.

- Archive bytes: `9520550`.
- Archive SHA-256: `a38953d442338e5702fb2aed9ca5d90f597bd0227fb40cb611b638684b10d4c7`.
- Archive Git blob: `1de6bdf8cba8b8a1841646239f89c15be92ae798` (matched the actual GitHub blob after immutable-version chunk readback).
- RESULT SHA-256: `87632678f4b9e7da41b65aeb871b64037f4fa718caad84b9b083777c575b690a`.
- SUMMARY SHA-256: `d20f83d29c292b0f10680d9ba075f89ff57c68f7a4ddbed4f69995851d38ca92`.
- READBACK SHA-256: `322c0cf78d254e5ac837609cc4bca4412306df25f8638649a74856a9696cf0d8`.
- File-manifest SHA-256: `676f9e628e196d4c6ac4fb6456d807d3c68d125724bc531caa8d8eae25cfc99d`.

[EVIDENCE-INDEX.json](EVIDENCE-INDEX.json), the internal `EVIDENCE-FILES.json`, and [SUMMARY.json](campaign-v3-SUMMARY.json) provide the full machine-readable chain. This evidence commit adds observations only and does not alter the frozen source or protocol.
