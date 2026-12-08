# Bootstrap discovery: complete finite-domain development evidence

The second isolated development run completed successfully with `PASS_FINITE_ONLY`. Its durable job ended with exit code 0, no timeout, complete durable logs, confirmed terminal publication and no log truncation. All six owned child processes exited naturally with code 0; their process groups were empty and reaped at terminal observation.

This result applies to one **595-file physical source snapshot** and an explicitly selected development component. It grants **no fresh cold-build, installed-release, whole-current-service, whole-repository, whole-language or hardware-ISA qualification**. Later changes expanding the Bootstrap source inventory to 600 files require their own final-source qualification.

## Original denominators and actual execution

| Original gate | Actual completed domain | Observed result |
| --- | ---: | --- |
| Original base lane, first and second executions | 232 cases × 2 | Both completed; original observations agree |
| Original expanded lane, first and second executions | 15,830 cases × 2 | Both completed; full original authority produced |
| Native candidate against the original authority | 15,830 cases | Full raw bytes, complete late bytes and all case terminals agree |
| Current public dispatch control | 8 initialization cases + 12 program cases | `PASS_CURRENT_INIT_AND_PROGRAM_PROCESS_ONLY` |

The native candidate took 107.212727 seconds. Its report records 1,358,722 native-or-VM entry events; that is an event count, **not** an additional test denominator. The final late-difference count is zero. The current-dispatch process took 0.742609 seconds and explicitly retains `complete_current_semantics_qualified: false`.

## Exact source and artifact identities

The original authority, candidate, current-dispatch report and combined finite report all record the same complete source map before and after execution. An additional readback checked that all four maps equal the 595-file transfer map.

| Evidence | Bytes | SHA-256 |
| --- | ---: | --- |
| Complete source map, canonical JSON without terminal newline | 78,111 | `5a55147beabcab8441a9193c124fb8884a4a2c48735d57182d87b6c09f7041a8` |
| Candidate `source-before.json` and `source-after.json`, each | 78,112 | `d97bae9d79fdf32969d0480245676d605f7f0eff6d782ad38ed4060015b757d5` |
| `originals/authority.json` | 1,184,573 | `4cbb70c3a00768284e45b019cb415e9bd14ae9d3127b50edabd6dbea6c1ace1f` |
| `native/report.json` | 1,180,282 | `5bf251dd91f61074637bc9b3b9efe4995391196f15c69ed773882fa37047656e` |
| `native/candidate/report.json` | 1,180,455 | `e2dd146544efa2e86bca1e578420f0aa9f033db34f7e94f28a39572b0796be0a` |
| `native/current-dispatch/report.json` | 170,689 | `7a89cdaf29827c825955114ab7598ad7f46ba24a7e811f31b4867510995cc2d9` |
| Development component manifest | 358 | `29444027c6af932db8847bae03f98d89cde96741b390ec112818e23b4a2a7cc1` |

Development compiler image SHA-256: `0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2`. Equal bytes to a separately qualified compiler do not turn this development run into a fresh cold build.

The reused **base transfer archive**, SHA-256 `056f134e5cb28ce8d62a55c345677a12d9dee81cd33a441ac6f0443a7e2a0999`, is not by itself the complete second-run snapshot. After extraction, the launch verified the observer's old SHA-256 `9ea37aa0509672dfd93c4d689633231299d1ee3158719c1d9a9d24caab3bd133` and applied exactly one import replacement, from `tools.hia_bootstrap_source_history` to `tools.hia_bootstrap_discovery_source_history` for terminal `unchanged`. The post-update 595-file source-map hashes above are the authoritative identities for the second run.

The second run's observer source SHA-256 is `57453fad1336f14ff5aec4e448a34192a0c71da465ba11fb6a2d6acf890c0631`. It uses the current discovery source-history reader for the terminal `unchanged` check. Both original and candidate authorities were generated afresh for this exact snapshot.

## Retained first-run failure

The first remote run completed all 15,830 candidate cases in its progress record but **failed** after 108.875187 seconds at the terminal source check. The observer incorrectly sent the new current capture to the old fixed reader, which rejected it. That run ended with exit code 1, without a timeout, and is not counted as a pass.

Its unmodified result is 1,663 bytes, SHA-256 `849365e3d9c1ad0ab9bb9013315fc902d553086f9e03e51d0303e2f1f62f6ace`; its stderr is 1,252 bytes, SHA-256 `cd4ccb741122b21d200623551ba3846c8b43a1b5bdbe519bc0893b66ec61d185`. The one-line consumer fix preceded the independent second-run source snapshot. No failing output or original test denominator was rewritten.

The companion JSON preserves all child exit statuses, timings, artifact pins, source-map identity and explicit scope flags without operator usernames, addresses or private filesystem paths.
