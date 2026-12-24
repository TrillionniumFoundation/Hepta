# Actual negative i64 ARM64 checked constant division and isolated MIN/-1 trap

Exact experimental source [#1465](https://github.com/TrillionniumFoundation/Hepta/pull/1465) `33c41981ca166e2f6627cc9b5ff80d7f7d207567` tree `f5aa2428e5546cb4b5b5921c437a3740a5ab711b` parent exact signed-positive #1459 `6dfe2a291eafaf62c1c5e07583b2276a65bf282a`. Separate negative-denominator `INT64_MIN..−1` explicit primitive signed Core profile. Zero and every positive denominator refuse, no implicit alternate path. Prior signed-positive and unsigned/default routes untouched. Exact original checked quotient toward zero including negative nonmultiples; `INT64_MIN / INT64_MIN = 1` and `INT64_MIN / -1` must trap, not silently wrap.

## Independent complete actual machine proof

30 direct supplied Mach-O/ELF objects with one entire public text export, zero imports/relocations; independently decoded complete instruction/argument/register/shift/terminal effects, no proposed plan or producer input to checker. For nontrapping negative denominators, exact bias/ASR then NEG, or unsigned MIN-safe sign-mask/magnitude reciprocal/add-back and sign restore then NEG. Independent unsigned magnitude, signed restoration and actual wrap NEG (nonoverflowing input), no-wrap intermediate and full signed reference quotient lemmas. Negative power shift supports divisor −2^63 and exact negative dividend boundaries. No implicit optimizer.

Exact −1 plan: MOVZ X9 literal raw MIN, EOR X9,X0,X9, CBZ at byte8 with decoded taken PC byte20, fallthrough byte12 NEG X0, byte16 RET X30, sole byte20 BRK immediate 0x4d49. Independent QF_BV actual EOR/CBZ predicate equality iff raw word MIN; independent QF_LIA signed-domain trap partition iff original checked MIN/−1 overflow and exact normal quotient/representable result for every other signed input. No normal return on abstract trap path under explicit assumption uncaught/nonresumed machine exception. OS delivery/handler integration not inferred from this proof; actual trap signal checked separately. No stack/FP/SIMD/NZCV or explicit memory changes, only reviewed volatile GPR writes, LR/SP preserved on normal path. Valid caller return and unchanged executable mapping assumed. Total **64 SAT partitions, 128 UNSAT mathematical/bit-level model obligations**; 12 legal wrong nontrap formula cases SAT-refuted/no publication; exact branch target/literal/CBZ-vs-CBNZ/register/NEG/RET/BRK mutations, source/target and positive/zero refusals. 9 strict methods (new5 + prior signed4) passed, 2168-file source support closure checked.

| Negative divisor | Explicit plan | Magic | Shift | Bias shift | ARM64 bytes | Normal calls/device | Trap child/device |
|---:|---|---:|---:|---:|---:|---:|---:|
| -1 | checked_negate_minus_one | — | — | — | 24 | 4144 | 1 |
| -2 | negated_power_bias_shift | — | 1 | 63 | 24 | 4145 | 0 |
| -4 | negated_power_bias_shift | — | 2 | 62 | 24 | 4153 | 0 |
| -32 | negated_power_bias_shift | — | 5 | 59 | 24 | 4168 | 0 |
| -4611686018427387904 | negated_power_bias_shift | — | 62 | 2 | 24 | 4153 | 0 |
| -9223372036854775808 | negated_power_bias_shift | — | 63 | 1 | 24 | 4145 | 0 |
| -3 | negated_abs_mulhi_shift | 12297829382473034411 | 1 | — | 52 | 4146 | 0 |
| -5 | negated_abs_mulhi_shift | 14757395258967641293 | 2 | — | 52 | 4160 | 0 |
| -10 | negated_abs_mulhi_shift | 14757395258967641293 | 3 | — | 52 | 4173 | 0 |
| -7 | negated_abs_mulhi_add_shift | 2635249153387078803 | 2 | — | 60 | 4165 | 0 |
| -19 | negated_abs_mulhi_add_shift | 12621456471485482685 | 4 | — | 60 | 4185 | 0 |
| -63 | negated_abs_mulhi_add_shift | 292805461487453201 | 5 | — | 60 | 4179 | 0 |
| -65535 | negated_abs_mulhi_add_shift | 281479271743490 | 15 | — | 60 | 4182 | 0 |
| -9223372036854775807 | negated_abs_mulhi_add_shift | 3 | 62 | — | 48 | 4145 | 0 |
| -100000000000000003 | negated_abs_mulhi_add_shift | 8137815841988765045 | 56 | — | 60 | 4185 | 0 |

Same previous signed base values prefix (4,145 explicit+deterministic words); additional signed boundaries around d, 2d, 3d and maximum representable signed multiples. Exact independent integer oracle `abs(n)//abs(d)` with proper quotient sign; no floating-point or signed abs overflow. MIN / −1 removed only from ordinary-return case vector and exercised separately in a child. Each device: **62,428 normal input rows**, 30,379 negative, 25,304 negative nonmultiples, 14 normal MIN cases, plus one MIN/−1 trap attempt. Original source and exact normal signed binary corpus identical across actual three target/reference lanes.

## Actual executions and isolated trap outcomes

- **Actual Mac ARM64:** 15 exact direct HIA Mach-O objects separately linked with independent C/assembly observer. 62,428 normal native quotient+ABI rows, 15 complete original-file-to-linked-to-loaded spans, 30 pre/post nonwritable RX checks. One actual unhandled machine BRK in a single isolated fork child on `INT64_MIN/-1` produced **SIGTRAP**, child reaped by waitpid and subsequent ECHILD, core hard+soft zero, five-second child alarm and child signal defaults. Parent remained healthy and completed all checks.
- **Actual Razr Android ARM64:** 15 exact supplied ELF objects linked using preinstalled Mac NDK only for independent observer, exact transfer chunks and whole bundle, actual original executable and independent signed corpus hashes before/after target call. Current unique authorized device raw enumeration/boot/build command digests match retained prior independently persisted physical Razr evidence; same device identity stable throughout. 62,428 normal native quotient+ABI rows, 15 complete code spans, 30 RX checks; one separate actual isolated MIN/−1 child **SIGTRAP**, waitpid reaped, ECHILD, core zero, no lingering target child. Own 30 temporary target files and directory removed; no app installs, system setting or user data changes.
- **124,856 actual ARM64 normal signed quotient/ABI rows and 2 actual isolated trap children**, zero mismatches; 60,758 normal negative inputs, 50,608 normal negative nonmultiples, 28 normal MIN inputs. Every normal actual row checks full signed quotient bits, returned LR, aligned actual SP, X18, X19–X29, D8–D15 low64 and NZCV. Original object, complete final linked text and actual loaded bytes agree for all 30 objects, 60 RX rows. Deterministic raw normal/trap observation payloads match across ARM devices, with separate original target provenance and executable identities.
- **Original unchanged x64 HIA checked direct backend on Dot Linux:** exactly same 15 canonical signed sources and identical normal case corpus, 62,428 additional actual normal quotient rows, exact final linked public wrapper bytes vs actual loaded wrapper before/after. Actual original checked MIN/−1 isolated fork child produced **SIGABRT** (original x64 exception path), core zero and waitpid/ECHILD reaping. This is a distinct original backend OS outcome, not ARM BRK; no separate full x64 ABI observer, all-input x64 backend proof, or timing claim.

Independent original retained private receipts:
- Mac summary SHA256 `5dad54bfc03c29df446d147349696fcf5ae1f8eded8ee7a57a477ccfd98d8c2c`; independently re-read `a8626e609bc007799fa1b63531c18f9c60cab037b832d5a50035e3e9c2cfef0b` (279 artifacts/47 commands, all normal rows plus actual trap receipt).
- Razr summary SHA256 `e2405f4e65af36589277c2c34a989b4d53647d38d855195bb8ca7d17a5d0b4f3`; independently re-read `d7d61ecc7dce8481560ebff4f53bacf6fe58a0125a201623deeca9869d0d06ae` (343 artifacts/123 commands, full transfer chunks, all actual normal/trap rows and cleanup).
- Exact Mac-to-operator bundle SHA256 `59d85eb7b785235f854f3c466eecbe420984e70e2a2af073301d0852f8dc70a8`.
- Original x64 native reference summary `0c61d51ab636ca6e60824a80c635344af5b0257f6077fcc7a8223a22240b6bfb`; independent re-read `bb48963331930b0ad4a703bd47aa3c0f2dde76803b748b5ce077dbbea3e4a5b6`, 45 retained artifacts, all normal vectors and original child trap receipt checked, no second trap invocation in independent readback.

Complete exact object/proof/Core/normal corpus/linked/raw observation identities in [OBSERVATIONS.json](OBSERVATIONS.json). Digest-linked public projection only, not private raw bytes; no private device account, host, path, serial, boot ID or build fingerprint published. No ROG/4060 work, no generic optimizer/default Runtime, production trap integration, arbitrary OS trap handling, full ISA/platform/selfhost, GPU/NPU or timing claims.
