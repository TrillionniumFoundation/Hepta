# Original same-signer Android listener build

Product source: 7d8c1a077bc055b01d11e89507b6e7f0998d2487, tree 27e33e188876f20e06bb0d54b27ff80df9f08a8d. This directory is evidence only. The source files and historical failed build are unchanged.

The one normal Mac build job 1a242f1eb29-e37d-b56d completed with authoritative success, complete durable output, and no timeout. All 13 original commands returned zero and ECHILD under their original 120-second work / 3-second cleanup limits; the aggregate request remained 600 seconds. The old 5544 build's six passing commands and javac failure remain separately preserved, giving 20 original command receipts.

The signed APK is 62,144 bytes, SHA256 6317ab0206d80dc253d15f328646b42160009521c81f2c3552b9004c02f1afca. Both original and new APKs were fully verified by apksigner against certificate 2a11172073c86d820df94b00c87fe0b2795471082acc5b100b5ea14e60fe801c. No new key was created or exported.

The normal NDK rebuild produced the exact original 67,992-byte ELF, SHA256 275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0, including the original 40,472-byte HIA payload. The 13,463-byte historical authority asset remains separate from the current listener source manifest.

The collector double-read 160 original files (2,518,069 bytes), their physical identities and complete inventories. Its 754,695-byte ZIP contains those 160 files and the full collection manifest. The independent reader read all 161 ZIP members/CRC, all source and command receipts, all APK members, both signatures, complete ELF and payload, and current Java/source-manifest bindings. It executed no native tool, compiler, ADB or device request. An initial local chunk-reader assertion used the wrong result-field name; the original chunk was retained and validated against the documented chunk_sha256 field without a remote replay. Generic GitHub Fetch refused binary decoding; supported base64 file readback is recorded separately once completed.

No device installation or new-version LAN qualification is inferred. The original sequence 24 remains UNKNOWN and is not replayed. The named recovery-only gate must use the nine existing receipts, reject new native execution, preserve all historical intervals/costs and run in its own declared 600+3 interval.
