# Actual ARM64 power-shift / full-width reciprocal add-back division v2

Exact experimental source [#1440](https://github.com/TrillionniumFoundation/Hepta/pull/1440) `9a9781fce40837af6314b8e3e568ab29e31b446a`, tree `ba5227b94c1915e09a2826ce2b0269b6230b0c34`, exact ARM64 v1 predecessor `f0a1730c06490b7554d7689e27842285cac3fed7`. The original v1 encoder/checker remain unchanged and mutually refuse v2 objects. Exact x64 reference [#1433](https://github.com/TrillionniumFoundation/Hepta/pull/1433) `bd90516e488799e376243f6eb6dbe71e68438f67`, independently read original fixture blob `fc7bf187f4e77b6615c6d24aca32708664b221fd`. First ten reviewed plans are exactly the original x64 plan cases, plus three explicit high-divisor cases. No default route or automatic optimizer.

## Independent all-input proof and finite cross-target corpus

Both ARM64 direct object formats use an independently decoded complete supplied machine body and one fully bound public symbol, zero imports/relocations, no re-emission and no proposed plan as verifier input. The power-only variant is exact two-instruction LSR X0, RET X30. The add-back variant constructs exact magic in X9, UMULH X10, SUB X9, ADD shifted by LSR #1 into X0, LSR final X0 and RET X30. Each actual object proves domain SAT and two UNSAT numeric obligations (unsigned product and intermediate SUB / shifted ADD / result no wrap, and decoded full X0 equals original checked quotient). Thus 26 actual supplied ARM64 proof objects, 26 SAT domains and 52 UNSAT obligations; 10 intentionally incorrect but legal formulas SAT-refuted (including full-width cases), no publication on failure. Structural decoding verifies only X0 writes or X0/X9/X10 writes, no SP/FP/SIMD/memory/NZCV changes, exact terminal LR return. Model assumes valid aligned caller return and unchanged executable text; this is not a full ISA/ABI or whole language theorem. 9 scoped methods (new 5 + predecessor 4) passed and 2,164-file source support closure checked.

All targets use the exact same original canonical v8 Core for each divisor. All 13 retain the original 4,112 finite reference input prefix (seed 1427) plus independent exact boundary values around d, 2d, 3d and the highest representable multiple; 157 total additional unique boundary rows per target. Python exact integer quotient n//d supplies the independently generated expected result. Original input prefix LE u64 SHA256 `8467116cd3abadd6dc753517bc33bdb3440627335ede86605b5a591a9a7548a5`. All full-width divisors and magic values published as exact decimal strings in the JSON projection, not lossy numeric values.

| Divisor | Explicit variant | Magic | Shift | ARM64 text bytes | x64 reference text bytes | Actual calls per target |
|---:|---|---:|---:|---:|---:|---:|
| 2 | power_shift | — | 1 | 8 | 8 | 4113 |
| 4 | power_shift | — | 2 | 8 | 8 | 4119 |
| 32 | power_shift | — | 5 | 8 | 8 | 4132 |
| 9223372036854775808 | power_shift | — | 63 | 8 | 8 | 4115 |
| 7 | mulhi_add_shift | 2635249153387078803 | 2 | 36 | 28 | 4123 |
| 14 | mulhi_add_shift | 2635249153387078803 | 3 | 36 | 28 | 4128 |
| 19 | mulhi_add_shift | 12621456471485482685 | 4 | 36 | 28 | 4132 |
| 31 | mulhi_add_shift | 595056260442243601 | 4 | 36 | 28 | 4132 |
| 63 | mulhi_add_shift | 292805461487453201 | 5 | 36 | 28 | 4132 |
| 65535 | mulhi_add_shift | 281479271743490 | 15 | 36 | 28 | 4127 |
| 9223372036854775807 | mulhi_add_shift | 3 | 62 | 24 | 28 | 4116 |
| 100000000000000003 | mulhi_add_shift | 8137815841988765045 | 56 | 36 | 28 | 4132 |
| 18446744073709551615 | mulhi_add_shift | 2 | 63 | 24 | 28 | 4112 |

The added d=9223372036854775807 and d=100000000000000003 genuinely require add-back under the reciprocal remainder construction: with (p,r)=divmod(2^(64+s),d) and s=floor(log2(d)), d−r >=2^s, magic=(2p+floor(2r/d)+1) mod 2^64. UINT64_MAX is the additional maximum-width nonzero divisor case. Exact original quotient proofs and actual boundary oracles, not a heuristic, gate these specific plans. Total ARM64 text 332 bytes per ISA target vs x64 284 bytes for 13 bodies. Different ISA code sizes are not timing or throughput results. No timing evaluation was performed.

## Actual target executions

- Mac ARM64: 13 exact supplied Mach-O objects individually linked with independent C/assembly conformance caller; **53,613 actual quotient/ABI rows**, 13 complete code spans and 26 original/linked/loaded RX mapping rows. Original HIA divide bodies were generated solely by direct HIA object writer.
- Actual Razr Android ARM64: 13 exact supplied ELF objects independently linked with preinstalled Mac NDK clang/LLD for the observer; whole linked definitions checked before transfer and independently checked on receiving operator. Exact binary+independent case-file SHA256 before/after actual native execution on the one authorized physical phone, three current identity-command raw digests match the exact prior independently persisted actual Razr observation; stable unique target identity through execution. **53,613 actual quotient/ABI rows**, 13 complete code spans and 26 RX mapping rows. Own 26 temporary files and directory removed. No app installs, system setting changes, or user data changes.
- **107,226 actual ARM64 quotient/ABI observations**, zero mismatches, all 26 complete source object-to-linked-to-loaded symbol ranges exact, 52 RX mapping rows. Every actual row verifies X0 quotient, X18/X19–X29, returned X30, actual aligned SP, D8–D15 low64 and NZCV. Deterministic raw case output payloads agree across both target observations; original binary and target provenance are distinct.
- Independently re-ran unmodified exact #1433 x64 source on Dot Linux x64, all 13 canonical sources and identical finite cases, **53,613 additional actual quotient/loaded-byte observations**, exact loaded body per object, 13 SAT domain plus 26 UNSAT numeric reference obligations. This x64 reference check does not claim separate full ABI observer or timing.

Physical receipts separately retained and independently rechecked:
- Mac actual summary SHA256 `74ee040bb83816cf14698db407b2968814d2df5a8df74812ffc5eb00b9c716d3`; independent re-read `16a1a97fa4da299e050e25b0b5aaa8a6b5db9f2367013fa79b6f51da5ba72195`, 242 artifacts / 41 commands and all actual rows.
- Razr actual summary SHA256 `248b58b417230a9badd8a3b3b74d4157dcca2642cbee3506487e8175f36dec10`; independent re-read `5e9ab082cf90195c1464d5f6bc662f2d64f694e3cbec26d9c1a60d83b7e94157`, 298 artifacts / 109 commands and all actual rows, prior target identity raw digest equality and cleanup.
- Exact Mac-to-operator Android transfer bundle SHA256 `27d41e5c80b0cdfcffaa4aca39965ced9cec42737ded141398c073d8750cd40d`.
- Separate original x64 reference receipt SHA256 `afeba35d7debcd9b27b1d3eede3d424706d81769e6bd760751eff2bbcf15001d`.

Complete source, proof, object, linked, corpus and raw-output identities, scope and counts appear in [OBSERVATIONS.json](OBSERVATIONS.json). These digest references identify private retained original artifacts; this public projection is not the private receipt bytes, and reveals no private hostname, serial, boot ID, build fingerprint, local path, or account identity. No ROG activity. The result closes the stated explicit two-variant bounded ARM64 direct code, proof and actual target evidence; no generic optimizer, standard Runtime/default owner, full self-hosting, whole-platform qualification, GPU/NPU or absolute safety claims.
