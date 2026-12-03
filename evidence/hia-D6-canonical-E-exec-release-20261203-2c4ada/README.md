# Canonical E: original Native5 and the actual installed release entry

This evidence records two separate component gates against the same canonical-E omitted installation. Both passed on ROG. The complete parent campaign is not qualified by these component results.

## Exact source and installation

- Hepta D6: `c981ee2e9a51406803735c230177321c5cdf59b4`, tree `77e7e208f67ed5cfd6369548164e316feaf8cc17`.
- Runtime R6: `79cd6acdc6a412152a8fc80cc12097d1122a57f0`, tree `f59202a5a2f31fa12745205007d9569fff92829d`.
- Original canonical-E job: `1a23aae00e6-e37d-2f72`.
- This component's original job: `1a23aed49f9-e37d-33e5`, succeeded, exit 0, complete and durable output, no timeout.
- The source, cold report, generation index, all three compiler generations, producer record, complete wheel, original installation report and relevant actual installed/ordinary-depot entries were physically reread and remained unchanged.
- Original component work limit: 120 seconds per owned command, 3-second cleanup. Original observer limits remain unchanged.

The original omitted installation report independently states `passed=true` for `COMPLETE_NATIVE_WHEEL_PIP_INSTALL_AND_ORIGINAL_7_CLI`, with all installed native members identical, no hosted runtime files, and terminal inputs unchanged. The component was admitted against this complete installation while the parent campaign was still running. No gate was weakened to accept a running installation.

| Input | Bytes | SHA-256 |
|---|---:|---|
| Cold report | 259,661 | `315d2cd0f0bc2ed08b95a1f95c5c6f1fe1bcbd993bef5b3c78b727d983e9f11f` |
| Generation index | 1,612 | `6d6b18fa319f73cd9b49a751c6ab9a28b10891643b12e5200a93a2c31168d0f8` |
| Each B1/B2/B3 | 641,344 | `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9` |
| Original wheel | 299,885,312 | `bc7ea1a0341cd753141d7cdb4e5daf22ec6b173e0610d31ff14bea3d8c3865b1` |
| Wheel producer record | 324,043 | `f802d6555555f50e99ac86576a5bc68db2c569d55ad8a4a94aa6cffd95269aa0` |
| Original installed-package gate | 212,786 | `eccb71c98b36a245308563750b36125402f0594032de8145862e1923d10470f6` |
| Actual installed `hia-release` | 185,462 | `36825058c4fbf7b705d6beb6eddafab00aa96819d4c29d4ac80287168a07cb1f` |

The depot identity is `bb15a06f34401464522278c360ec0bc15008e6b271d1a7671fbffb1ca9ed56ab`. The actual pip-installed entry, ordinary-depot entry, and original wheel member have identical bytes. This is checked before and after the controls.

## What actually ran

The unchanged `tests.test_hia_exec_release.ExecReleaseNativeTests` group passed all five methods using canonical E's strict native cold inputs:

- 44 original owned commands.
- 12 installed-program executions.
- Two fresh complete original records.
- Eleven source, identity, syntax, profile and capacity refusals.
- Three real kernel-error controls.
- Existing-install refusal, physical corruption and restored verification, plus copied-native-runtime controls.

This original suite builds its specialized exec-release component from the admitted compiler. That fact is kept distinct from testing the package's installed entry.

The additional observer invoked the actual pip-installed `hia-release`, with no replacement helper construction:

- 26 owned commands.
- Ten calls to the actual installed entry and two calls to a byte-identical private copy.
- Twelve executions of programs created and installed by those calls.
- Two fresh original records, preserving the original input, error and corruption controls.

The two children took 15.790761428 and 11.888571482 seconds. The complete component supervisor took 32.674935469 seconds. These are component observations, not the duration or qualification of the parent campaign.

## Complete original evidence

The archive `hia-D6-canonical-E-exec-release-evidence.tar.gz` contains 716 regular-file members, totaling 51,722,228 uncompressed member bytes. It preserves all component commands, raw output, native receipts, generated programs, original installed role bytes, source/cold/compiler/producer bindings, and the exact observer scripts. The complete 299,885,312-byte wheel remains at its original pinned path and is identified by its full hash; the archive does not duplicate it.

- Archive: 4,618,120 bytes, SHA-256 `836e2194a45e0df5bef7b5b3dc6c6bceaa200f6ed7f4c6d733ebe86abc7f1233`.
- Raw tar: 52,387,840 bytes, SHA-256 `7df07d470529f409115fea58b7677a8d8e4ff107146ec005f8c503759a274f84`.
- `INDEX.json`: 440,409 bytes, SHA-256 `86e86248aad747d00e30e344cc37cd7f5fedc66050e354ded5b5aad623b68d7c`.
- `ARCHIVE_READBACK.json`: 1,690 bytes, SHA-256 `0a95780fe5e8e0626ecfa39069b0bfe00adf9f55c6f5d2f7934b0198ddccb777`.

The independent Mac archive reader checked every member against the complete index, then reread the decompressed archive and verified the raw-tar hash. Original ROG files and source identity were checked again after copying. Archiving made zero native invocations and performed no writes to the product installation.

`OWNER.json` is the retained external runtime's authoritative process-status response. It is not presented as a native product-generated receipt. The raw native receipts are separately preserved inside the archive.

## Qualification boundary

`parent_campaign_status_granted=false` and `whole_native_delivery_qualified=false` remain explicit in the original component reports. Neither this evidence commit nor successful component tests promote canonical E's parent result. Canonical D's previous failure, all prior CI failures, and all earlier evidence remain unchanged. This commit adds evidence only; it changes no product source, gate or budget.
