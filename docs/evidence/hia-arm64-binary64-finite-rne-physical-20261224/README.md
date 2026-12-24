# Actual Mac and Razr Android ARM64 finite-RNE binary64 bitpattern observations

Evidence-only snapshot from exact [Hepta source `e6ddf308521209e7f1061a169a38da5963693a83`](https://github.com/TrillionniumFoundation/Hepta/tree/e6ddf308521209e7f1061a169a38da5963693a83), [draft #1424](https://github.com/TrillionniumFoundation/Hepta/pull/1424), tree `661493b1fede5a3477e825cd5447c85d19b15a06`, parent #1421. This is a distinct explicit integer-register bitpattern experiment alongside earlier x64 [#1404](https://github.com/TrillionniumFoundation/Hepta/pull/1404) and experimental typed adapter [#1406](https://github.com/TrillionniumFoundation/Hepta/pull/1406). Ordinary typed HIA Core v1–v9, normal FP ABI, generic backend, installed owner, optimizer and production are not changed. The public function takes two u64 bitpatterns in AAPCS64 X0/X1 and returns integer status and result bits in X0/X1, not the standard native f64 D-register ABI.

Both complete independently produced Mach-O and ELF native objects have identical 100-byte text SHA-256 `c0989ff1bdaa4c54d15c67af7d3a0aec082b159bc502dd6703a4c883f02a71f0`, exact original text, zero relocations/imports/calls/stack memory. Integer exponent checks refuse any NaN (including signaling) or +/- infinity before any modeled FP control or FP register touch. Finite path saves exact valid incoming FPCR/FPSR readback, clears only private effective binary64 mode/trap fields (mask 0x01c09f03) preserving all other incoming FPCR bits, synchronizes, executes exactly one FADD D0,D0,D1, restores incoming FPSR then FPCR and synchronizes. Model includes finite overflow to signed infinity, gradual subnormals and signed zero. The independent supplied-object decoder discharges seven UNSAT obligations over all three return paths under disclosed register/ISA and stable valid EL0 environment premises. Ten valid semantic mutations per object refute; no mutated code executed. This all-input model does not assert whole-ISA, whole-ABI or silicon safety.

Each actual physical target ran **1,154 unique binary64 pairs × 8 separately observed FPCR/FPSR modes = 9,232 native calls**. Corpus retains the original x64 integer-only exact oracle, all 32x32 important-bitpattern combinations, 13 literal IEEE edge controls, a deterministic random/cancellation subset; combinations deduplicated. Independent caller uses an actual native BLR and checks before/after full FPCR/FPSR readback, independent observer original state restoration, actual public returned X30, aligned restored SP, X18, X19–29, and low64 D8–D15. Every row records actual returned status/bits and raw before/after FPCR/FPSR; independent persisted readback reconstructs the integer oracle and validates all actual rows, not just an aggregate count. No standard typed f64 call or unguarded nonfinite FP operation is claimed. The actual control change within leaf is decoded/proved; actual mode equality and output are observed.

All eight requested explicit architecture control/status combinations were fully effective as read back on both physical targets, including RNE/RP/RM/RZ, FZ, DN preservation, AH/FIZ and the proposed trap-enable bits. No omitted or masked-out requested bits for these actual proposals. This is a finite actual mode set, not an exhaustive arbitrary FPCR/FPSR mode space.

| Mode | Requested FPCR | Requested FPSR | Mac actual before/after | Android actual before/after |
|---:|---:|---:|---:|---:|
| 0 | 0x00000000 | 0x00000000 | 0x00000000 / 0x00000000 | 0x00000000 / 0x00000000 |
| 1 | 0x00400000 | 0x00000001 | 0x00400000 / 0x00000001 | 0x00400000 / 0x00000001 |
| 2 | 0x00800000 | 0x0000009f | 0x00800000 / 0x0000009f | 0x00800000 / 0x0000009f |
| 3 | 0x00c00000 | 0x08000010 | 0x00c00000 / 0x08000010 | 0x00c00000 / 0x08000010 |
| 4 | 0x01000000 | 0x00000013 | 0x01000000 / 0x00000013 | 0x01000000 / 0x00000013 |
| 5 | 0x02400000 | 0x08000002 | 0x02400000 / 0x08000002 | 0x02400000 / 0x08000002 |
| 6 | 0x01c01f00 | 0x0000009f | 0x01c01f00 / 0x0000009f | 0x01c01f00 / 0x0000009f |
| 7 | 0x00809f03 | 0x0800009f | 0x00809f03 / 0x0800009f | 0x00809f03 / 0x0800009f |

| Finite actual observations | Mac ARM64 | Android ARM64 | Total |
|---|---:|---:|---:|
| Native calls / exact oracle status+bits | 9232 | 9232 | 18464 |
| Actual nonfinite refusals | 3584 | 3584 | 7168 |
| Finite overflow to signed infinity | 72 | 72 | 144 |
| Finite subnormal results | 552 | 552 | 1104 |
| Exact negative-zero results | 8 | 8 | 16 |
| Full actual FPCR/FPSR before/after equality | 9232 | 9232 | 18464 |
| Observer original FPCR/FPSR restoration checks | 9232 | 9232 | 18464 |
| Actual integer nonvolatile, aligned restored SP, X18 and returned X30 | 9232 | 9232 | 18464 |
| Actual D8–D15 low64 callee-state checks | 9232 | 9232 | 18464 |
| Whole exact original→linked→loaded 100-byte spans | 1 | 1 | 2 |
| Actual pre/post code RX mapping rows | 2 | 2 | 4 |

Mac additionally observed nonwritable maximum code protection. Each actual target ran once to durable exit zero. Separately existing Mac ARM64 NDK clang/LLD19 cross-linked Android freestanding ELF using original HIA object and independent caller, ran 24 original mapping parser controls on Mac, zero Android native runs in link-only step. On the actual unique authorized Android AArch64 target, exact transferred executable, boot/build/device identity and full executable readback before/after were verified; only owned temporary executable/directory removed. No user app, OS/service/settings or main changes. The only external assembler/linker in this experiment creates independent conformance caller/test executable, not original HIA machine instructions.

Exact [independent oracle](https://github.com/TrillionniumFoundation/Hepta/blob/e6ddf308521209e7f1061a169a38da5963693a83/experiments/hia_arm64_binary64_leaf_20261224/oracle.py), [Mac C](https://github.com/TrillionniumFoundation/Hepta/blob/e6ddf308521209e7f1061a169a38da5963693a83/experiments/hia_arm64_binary64_leaf_20261224/macos_fp_observer.c), [Mac assembly](https://github.com/TrillionniumFoundation/Hepta/blob/e6ddf308521209e7f1061a169a38da5963693a83/experiments/hia_arm64_binary64_leaf_20261224/macos_fp_observer.S), [Android C](https://github.com/TrillionniumFoundation/Hepta/blob/e6ddf308521209e7f1061a169a38da5963693a83/experiments/hia_arm64_binary64_leaf_20261224/android_fp_observer.c), [Android assembly](https://github.com/TrillionniumFoundation/Hepta/blob/e6ddf308521209e7f1061a169a38da5963693a83/experiments/hia_arm64_binary64_leaf_20261224/android_fp_observer.S). Independent persisted evidence rehashed 20 Mac and 63 Android artifacts, verified 3 and 23 terminal command records. Android 20 identity-sensitive streams were privately redacted. Digests identify private retained evidence; no private host/device/account/absolute address/raw logs published, no claim of public raw artifact custody.

Earlier x64 independent experiments are separate and not counted in new ARM actual calls. No arbitrary invalid hardware mode/FP payload execution beyond exact guarded semantics, general f64 operation set, normal typed FP ABI, FP SIMD/vector/tensor runtime, whole ISA/ABI/safety, full native selfhost, Android app/JNI/Bionic or production qualification. No benchmark/performance claim. See [sanitized structured observations](OBSERVATIONS.json).
