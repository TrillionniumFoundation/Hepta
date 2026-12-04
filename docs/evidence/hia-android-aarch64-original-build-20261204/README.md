# Original Android AArch64 APK build: source a0fc5746

This evidence-only child retains the original failed and successful normal builds of the separately named Android package `org.hepta.directarm64.v9`. It does not change any product source and does not qualify device installation, Android execution, LAN recovery, a self-hosted Android compiler, or the common Runtime pair.

## Actual source and build identity

Product commit: `a0fc5746d7866b01cb0823b2e6aea02f27172a83`; tree `2b505b67ce2c1be534d62e5b49ab80bd740d5cbe`. Its sole parent is `ab538cc9ec8c758505136a6a72933210207ca8ad`. The child restores the retained builder's Java 8 source/target plus ordinary Android classpath; it changes only the builder and its exact source-manifest pin. All HIA business Core, the original object, allocator, observer and Java source remain unchanged.

The normal repaired Mac build was authoritative SUCCESS/exit 0, full output and durable terminal: job `1a241e8906b-e37d-a8e0`, original request digest `eef43d47c9f3a19a575dc0d18730b3d3d72b5c734d706e2540393ec63e75a052`. All 13 original commands returned 0 with ECHILD; every command kept 120 seconds plus 3 seconds cleanup. The recorded first-command to last-command interval is 5.516890167 seconds (sum of command intervals 5.492227959 seconds); neither number is the complete external caller cost.

APK: 53,801 bytes, SHA256 `1c3e37703218befda404e39b213a040114bc3808ca4ca39b590c66f778ad8fa0`. Native ELF: 67,992 bytes, SHA256 `275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0`. The complete original 40,472 business bytes and all 131 CALL26 relocations were checked against the original Linux object (118 internal and 13 fixed host allocator/trap calls). The linked ELF is byte-identical to the first build's ELF; the repair affects Java compilation only.

## Preserved failures and independent byte readback

The first source stage, job `1a241df9d6a-e37d-a866`, reached its original 45-second timeout after writing all seven source inputs; the original Linux ZIP was absent. This does not establish stdin failure. A separate bounded binary transfer supplied the exact pre-existing Linux artifact.

The original ab538 build, job `1a241e3920b-e37d-a8a7`, returned 1 without timeout. Its first six commands and native ELF checks succeeded. Command 7, javac, returned 3 with the original LambdaMetafactory error. The exact original stderr, command intent/results and whole failed report are retained in the ZIP. No old request was replayed under a new key.

`original-builds.zip` is 520,826 bytes / SHA256 `a7265a2f7e8c3fafb5f0ab3213f9bab71974d9696aa5d79d75e7ae4450a7c935`: 124 original files / 1,964,667 bytes plus the collection manifest. The private debug keystore is explicitly excluded and was never read by the collector. The archive contains all 20 original command intents/results/stdout/stderr (7 failed-build commands plus 13 repaired-build commands), both complete reports, sources/objects, and the final APK. The collector itself was authoritative SUCCESS0, job `1a241ecce6b-e37d-a923`.

The retained independent reader reads every ZIP member through CRC, checks all names and full hashes, binds every command to its original intent and build report, preserves the javac failure and reads all eight APK members. Its first source registered the APK count as nine and correctly refused; the corrected count is eight, with both reader versions and attempt scopes retained. The successful reread executes zero target instructions. `BYTE-READBACK.json` additionally records the original full ELF relocation comparison. The 26 unchanged source controls passed on the repaired source; their complete output and source pins are retained.

The root independent source review records its original ab538 scope; it is not relabeled as a fresh execution or a device gate. The source-stage/build intents and authoritative process-state observations are kept separately. Device serials, private LAN sessions and keystore contents are not part of this public evidence.

To repeat only the archive byte reader:

```sh
python -B read_original_builds.py original-builds.zip NEW-READBACK.json
```

That command reads data only. It does not execute the APK/ELF, install anything, open a device connection, or renew any original build budget.
