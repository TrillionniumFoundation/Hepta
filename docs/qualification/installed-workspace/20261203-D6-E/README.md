# D6 / R6 canonical E: actual installed multi-module witness

This evidence records the actual omitted-installation artifact from canonical E. It grants component qualification only. The parent installed campaign remains independently authoritative; this component does not grant its PASS and invokes no model.

## Frozen inputs

- Hepta D6: `c981ee2e9a51406803735c230177321c5cdf59b4`, tree `77e7e208f67ed5cfd6369548164e316feaf8cc17`.
- Runtime R6: `79cd6acdc6a412152a8fc80cc12097d1122a57f0`, tree `f59202a5a2f31fa12745205007d9569fff92829d`.
- Canonical E omitted cold: 259,661 bytes, SHA-256 `315d2cd0f0bc2ed08b95a1f95c5c6f1fe1bcbd993bef5b3c78b727d983e9f11f`.
- Generation index: 1,612 bytes, SHA-256 `6d6b18fa319f73cd9b49a751c6ab9a28b10891643b12e5200a93a2c31168d0f8`.
- B1, B2 and B3: each 641,344 bytes, SHA-256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
- Actual wheel: 299,885,312 bytes, SHA-256 `bc7ea1a0341cd753141d7cdb4e5daf22ec6b173e0610d31ff14bea3d8c3865b1`.
- Ordinary depot: `bb15a06f34401464522278c360ec0bc15008e6b271d1a7671fbffb1ca9ed56ab`.
- Installed workspace compiler: 1,835,668 bytes, SHA-256 `19e4c81c614115fccfacd88e0fd1737b16fbc68f1f1ebff81232dd2b138528f5`.
- Installed HIA direct shared linker: 198,008 bytes, SHA-256 `e58c4e6c13adc470c3473ee8cd5ae88b32deb90fbedd506cfb3d9c752ed6d985`.

The actual wheel members, ordinary-depot files and installed files were compared byte for byte. The main witness uses these installed roles directly; it does not build replacement helpers. Independently rebuilt source-control components were subsequently checked against the installed bytes.

## Actual results and limits

| Gate | Result | Original work / cleanup |
| --- | --- | --- |
| Three-module SHA v8/v9 build, install, restart, adopt, saved requests, restart and rollback | 55 complete SHA-256 results across five fresh processes; wrong-image identity refused | 0.967120018 s / 0.001607663 s |
| Original shared-linker and workspace control modules | 25 tests; zero failures, errors or skips | 26.094837277 s / 0.122164769 s |
| Original standalone direct-shared compatibility class | 3 tests; zero failures, errors or skips | 0.856889827 s / 0.041101081 s |

Each owned process retained its original 120-second work and 3-second cleanup limits. The complete observation took 33.298713595 seconds. Original H job `1a23af1587d-e37d-3451` terminated succeeded / exit 0 with complete durable output and empty stderr.

The main witness disables the replaced host payload decoder, materializer, renderer, checker and code generator. Its native compile and link calls retain empty PATH, one exec and no host file-open or child creation. It preserves the v8/v9 modules, all saved requests, full 32-byte digests, sealed image loading and rollback. The standalone direct-object compatibility class still uses its original host reference to emit direct objects; it does not claim that reference has been replaced.

The earlier D5/D observer's optional `hia-core-json` build-file binding returned 64 and remains a retained historical HOLD. This E observer uses the previously corrected original interface: `hia-core-json` has a stdin-only, argc-one contract. No optional build-file binding was supplied, and none of the three original direct tests was removed.

## Independent readback and complete original evidence

The independent observer reopened every input pin and owned-process receipt, checked complete stdout/stderr bytes and cleanup, independently recomputed all 55 SHA-256 results, and rechecked the original cold source identity. It did not reexecute the product.

- Original component report: 24,958 bytes, SHA-256 `134472e7e94d0654afa8810d9f362140b1ccd6b1bdae969867db4d50c6dd3c5e`.
- Independent report: 7,352 bytes, SHA-256 `ea68ed03f893ed1bfed5dc8127ebf238e32a2f4ad50eb3f6351a7e0355533004`.
- Complete archive: 7,577,391 bytes, SHA-256 `b293d8962a6663ad6f6dc377c62a3a534e17308098f711e82c85050dc5b3a7de`.
- Archive: 198 regular members, 40,305,534 uncompressed bytes. All members were read back against original ROG files, then independently reread on Mac after strict SSH transfer.

The archive includes the original observer and its exact derivation, complete three-process receipts and streams, all module/build/load/replay evidence, actual installed executable bytes, the original cold/index/B1/B2/B3, producer and installation reports, and exact relevant source inputs. The 299 MB wheel is bound by its original digest and installed-member readback; it is not redundantly embedded in this component archive.

The parent campaign, real fresh Agent, MCP lifecycle, full loaded-machine-code campaign, hosted runner budgets, and mobile/ISA claims remain separate gates. This evidence changes no product source, test, protocol, budget or earlier outcome.
