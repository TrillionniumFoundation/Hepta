# Direct ARM64 checked constant-division: actual Mac + Razr qualification

Exact experimental source [#1429](https://github.com/TrillionniumFoundation/Hepta/pull/1429), `f0a1730c06490b7554d7689e27842285cac3fed7`, tree `feaf37a4a68ee8fb410e3d85734bb80a8527dd24`, exact #1427 parent `f4098b06769a157df2dfe02cd0509e54367e4fb8`. Only explicitly supplied nonzero unsigned magic and shift plans are admitted, over the original one-argument canonical primitive v8 checked-divide Core source. No default selector or production changes. This is evidence for the particular objects and finite target observations, not whole-language, compiler, OS, or universal ABI qualification.

## All-input object proof and exact corpus

For each of 5 original canonical sources on each target, complete supplied Mach-O or ELF object binding and independent ARM64 instruction decoder establish the sole defined return body and its exact operation fields: literal MOVZ/MOVK X9, UMULH X0,X0,X9, logical shift X0, then RET X30. The checker did not re-emit or consume the proposed plan. For each actual object, Z3 4.15.4 returns SAT for the unsigned parameter domain and UNSAT for both arithmetic extent and original checked quotient mismatch. Total 10 SAT domain, 20 UNSAT numeric proof obligations. The closed decoder structurally checks GPR writes only X0/X9, no stack, memory, flags or FP/SIMD effects, terminal return to LR. This model assumes valid LR and executable unchanged text and does not prove the full ISA. Four intentionally incorrect but legally encoded formula cases are SAT-refuted with concrete counterexamples and no publication; other malformed object/instruction/target/plan/owner cases refuse. Original and new 9 strict test methods passed, including the existing x64 20,545 native finite observations; generated 2,162-file support closure checked.

| Divisor | Explicit magic | Shift | ARM64 text bytes | Original x64 text bytes | Core SHA prefix | Mac calls | Razr calls |
|---:|---:|---:|---:|---:|---|---:|---:|
| 2 | 9223372036854775808 | 0 | 16 | 21 | 626e3e4b7370 | 4109 | 4109 |
| 3 | 12297829382473034411 | 1 | 28 | 21 | 18b34520598b | 4109 | 4109 |
| 5 | 14757395258967641293 | 2 | 28 | 21 | 3c1a1b09403b | 4109 | 4109 |
| 10 | 14757395258967641293 | 3 | 28 | 21 | 3c8aec1f565e | 4109 | 4109 |
| 16 | 9223372036854775808 | 3 | 16 | 21 | 25815fbb9cc9 | 4109 | 4109 |

The machine-plan magic values are exact u64 decimal strings in the JSON projection to prevent loss of precision by JSON readers.

The identical 4,109 x64-source test values per divisor contain the original 13 boundary values and 4,096 deterministic pseudorandom uint64 values (seed 1423). The actual target observer checks independently computed Python integer oracle n//d for each value. Shared little-endian input-byte SHA256 `164c3f627f194eb9ee65bb84debae5df6e524561a32186cbdc815981f3e856d7`. The five bodies total 116 target text bytes per ARM64 ISA; the five x64 bodies total 105 bytes. Cross-ISA byte count is not latency or throughput evidence. No timings were collected or claimed.

## Actual execution and loaded-byte custody

- macOS ARM64: five individually linked exact direct Mach-O objects, **20,545 actual calls**; five complete exported body spans verified against final binary and actual loaded nonwritable RX memory before/after, 10 RX mapping rows. Original machine code came only from HIA direct object encoder; compiler and linker were used only for the independent C/assembly ABI observer and executable linkage.
- Android ARM64 (actual Razr): five exact direct ELF objects independently linked by preinstalled Mac Android NDK clang/LLD for the observer/executable. Whole linked text checked on Mac and rechecked on the authorized target operator. Each original executable was pushed to a unique disposable target path and SHA256 checked before/after actual execution; five actual finite native invocation workloads, **20,545 actual calls**, 10 loaded RX mapping rows. The prior independently retained physical Razr receipt and the current unique target's three original raw identity-command digests (enumeration, boot, build) matched exactly before any native call. Two previous identity guard attempts refused before any target temp write/push/native call; those receipts were preserved, and only the corrected digest-bound guard allowed actual execution. Device identity stayed stable through checks, and all five disposable files and own temporary directory were removed. No install, app, system setting, or user data changes.
- **41,090 total actual calls, zero mismatches**. Every raw row independently checked exact X0 quotient, caller SP and alignment, returned X30, preserved X18/X19–X29, low 64 bits D8–D15, and NZCV canary. All ten complete linked and loaded exported ranges agree with original emitted object bytes. Deterministic case/mapping output payloads match across targets by design, but actual receipt provenance, executable bytes and target invocations are separate.

Independent persisted re-read verified Mac 92 artifacts / 17 commands / all 20,545 native rows and Android 112 artifacts / 43 commands / all 20,545 native rows. Physical summaries and independent readback digests are custody references to retained private original artifacts; this public document and JSON projection are not copies of those private bytes, and contain no hostnames, serials, boot IDs, local paths, or account identifiers. Full object, proof, text, linked, raw output hashes and target counts in [OBSERVATIONS.json](OBSERVATIONS.json).

- Mac original summary SHA256: `58a4b85f80adfa511b997b926baebe7a9906094390ab5bb22710c0cf81cae756`
- Mac independent readback SHA256: `eb9ef64d6359684e9ace1f75bcd87c11828e527563dd89f95b17b8343efcc388`
- Android original summary SHA256: `73d901ddfe525b46122af024aebf959f24f10acb5a8a836cd9e979e8dc3a81e5`
- Android independent readback SHA256: `e42c5733cc6a0d0d784fe549cd4a8d34e1f4772e0a3ade2aa30d5398129e2c86`

This closes the stated bounded constant-divide source/explicit machine-plan/physical observation for two ARM64 targets, not arbitrary divisors, optimizer selection, all instruction semantics, production Runtime delivery, whole HIA self-hosting, GPU/NPU, or absolute safety. No ROG activity was used.
