# Actual ARM64 signed i64 checked positive-constant divide

Exact experimental source [#1459](https://github.com/TrillionniumFoundation/Hepta/pull/1459) `6dfe2a291eafaf62c1c5e07583b2276a65bf282a`, tree `292203e0eb5e6319a353764e9074ef705e45c9ee`, exact unsigned v2 predecessor `9a9781fce40837af6314b8e3e568ab29e31b446a`. Separate opt-in signed primitive Core selector, no changes to existing unsigned/default owner. Positive denominator signed `1..INT64_MAX` only; **zero and all negative denominators (including −1) refuse before object publication**, no fallback or native trap emulation. Original HIA Core runtime independently confirms `INT64_MIN / -1` overflows and denominator zero traps; native execution of unsupported denominator not claimed.

## Independent signed proof and physical cases

Every actual supplied Mach-O/ELF object contains one complete public export, zero imports/relocations and fully decoded machine text. Identity, explicit power bias and arithmetic shift, MIN-safe branchless sign/magnitude reciprocal or add-back; no implicit magic search or fallback. The independently decoded ASR sign mask and actual EOR/SUB modulo-2^64 yield unsigned magnitude even for **INT64_MIN** (=2^63), avoiding signed abs overflow; separate sign restore lemma proves exact signed result at suffix. Power variant uses negative-input bias before ASR instead of raw floor rounding. All signed quotient obligations compare to original checked truncation-toward-zero, not floor for negative nonmultiples. Actual complete instruction decode structurally retains SP, LR, NZCV, nonvolatile GPRs and FP/SIMD, uses only reviewed volatile X0/X9/X10/X11, no memory accesses. This is a narrow machine model under valid aligned caller LR and unchanged executable mapping, not full ISA/ABI theorem.

28 independently proof-gated supplied objects, 56 SAT signed-domain partitions, 92 UNSAT numeric/refinement obligations (including exact signed sign-mask/magnitude/sign-restore and unsigned intermediate no-wrap lemmas), and 12 legal incorrect identity/bias/shift/magic plans SAT-refuted, no publication. Mutated logical-vs-arithmetic shift, sign restoration, source/target/owner and unsigned profile controls refuse. 13 strict methods (signed 4 + unchanged unsigned 9) passed, regenerated 2,166-file source closure checked.

| Positive divisor | Explicit variant | Magic | Final shift | Bias shift | ARM64 text bytes | Actual cases per device |
|---:|---|---:|---:|---:|---:|---:|
| 1 | identity | — | — | — | 4 | 4145 |
| 2 | power_bias_shift | — | 1 | 63 | 20 | 4145 |
| 4 | power_bias_shift | — | 2 | 62 | 20 | 4153 |
| 32 | power_bias_shift | — | 5 | 59 | 20 | 4168 |
| 4611686018427387904 | power_bias_shift | — | 62 | 2 | 20 | 4153 |
| 3 | abs_mulhi_shift | 12297829382473034411 | 1 | — | 48 | 4146 |
| 5 | abs_mulhi_shift | 14757395258967641293 | 2 | — | 48 | 4160 |
| 10 | abs_mulhi_shift | 14757395258967641293 | 3 | — | 48 | 4173 |
| 7 | abs_mulhi_add_shift | 2635249153387078803 | 2 | — | 56 | 4165 |
| 19 | abs_mulhi_add_shift | 12621456471485482685 | 4 | — | 56 | 4185 |
| 63 | abs_mulhi_add_shift | 292805461487453201 | 5 | — | 56 | 4179 |
| 65535 | abs_mulhi_add_shift | 281479271743490 | 15 | — | 56 | 4182 |
| 9223372036854775807 | abs_mulhi_add_shift | 3 | 62 | — | 44 | 4145 |
| 100000000000000003 | abs_mulhi_add_shift | 8137815841988765045 | 56 | — | 56 | 4185 |

Signed base corpus 4,145 values per divisor (49 explicit boundaries plus deterministic 4,096 signed words, seed1453); independently generated per-divisor signed boundaries around positive/negative d,2d,3d and greatest representable multiples. 254 extra unique boundary values per device; total **58,284 cases per device** including **28,363 negatives, 23,288 negative nonmultiples, 14 INT64_MIN**. The independent original signed reference is exact Python integer truncation `-(abs(n)//d) if n<0 else n//d`, not floating-point division. Base signed input LE i64 bytes SHA256 `9b0734bb4461e30673dd4ee4fceea43071e7e8cd1b64d65501cfb8b7f087c822`. Wide integers are represented as exact decimal strings in the public JSON projection.

## Real Mac and Razr executions

- Mac native ARM64: 14 separate exact original HIA Mach-O objects linked with independent C/assembly caller; **58,284 actual signed quotient and ABI rows**, 14 complete original/linked/loaded spans and 28 before/after RX mapping checks.
- Actual Razr Android ARM64: 14 exact direct HIA ELF objects linked by existing preinstalled Mac Android NDK only for independent observer. Exact transfer bundle, complete original linked symbol rechecked on operator and exact executable+signed binary corpus SHA identity before/after target calls. Three raw identity-command digests match exact prior independently retained physical target receipt; one authorized physical device identity stable across actual execution. **58,284 actual signed quotient and ABI rows**, 14 complete original/linked/loaded spans, 28 RX mapping checks. All own 28 target temporary files and directory removed; no system, app, or user data changes.
- **116,568 actual ARM64 signed quotient and ABI rows, zero mismatches**, including 56,726 negative inputs, 46,576 negative nonmultiples, 28 INT64_MIN. Every raw row checked full signed result bits, actual LR return, SP aligned and preserved, X18, X19–X29, low64 D8–D15 and NZCV. All 28 complete loaded body ranges equal exact original emitted objects, 56 RX rows. Deterministic signed case output streams match by construction; target execution/linked executable provenance separate.

Unchanged **ordinary x86_64 Linux HIA direct checked backend** independently executed identical 14 canonical signed sources and exact corpus on Dot, **58,284 additional actual signed quotient observations**, same negative and minimum counts and exact linked-file public wrapper text/loaded bytes before/after. Original HIA emitter/linked shared object path used, not a new signed x64 optimized profile; x64 original wrapper/internal layout differs, no all-input proof of that original backend, separate nonvolatile ABI harness or timing claim. Independent x64 re-read checked 42 preserved object/library/result-vector artifacts, full 58,284 result vectors against exact same signed oracle/source/corpus.

Private original receipts, independent re-read identifiers:
- Mac original summary `26749ec40a7fb764258f77ca66dd4cbb82106b6590979950f34cffc246e5ae08`; independent `5e60f1400fba5c9c93ef885773b8368d5e38bad0d1d24918645b49b534671358` (260 artifacts/44 commands).
- Razr original summary `1ab977f9b9f4c97b22eb74e948563af135d70797ab84e93ad083f07f99df0da6`; independent `84fc6b602eece5b0852d40ea166b872126538ec6619eaaff57614c6aacf0124b` (321 artifacts/116 commands including exact transfer chunks and all actual rows).
- Mac-to-operator exact transfer `eba3568630d4873879bcb642ce99b5ddea64d92c90d81134271d75382e2fbf53`.
- Original x64 actual reference `141e759d3211f5acc130a65cd696b93766810191e4efb25cf1263d3f196beb59`; independent persisted readback `02a44f2f42e660599879b69416d4dcfc7931ca3de0dfad3cd76c36a107134665`.

Complete scoped exact source, object, proof, corpus, text and actual output identifiers in [OBSERVATIONS.json](OBSERVATIONS.json). These are digest-linked public projections, not private raw artifact bytes; no private serial, host/account identities, local path or boot/build fingerprint published. No ROG or 4060 timing/work interference. No general signed divisor optimizer, full platform, standard runtime, production, full selfhost, GPU/NPU or absolute safety claims.
