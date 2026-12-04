# Original macOS arm64 finite execution and complete file readback

Product candidate: `e6d538f82ad201d3dd432435c3053c69f732eb84`, tree `f1dd1673a1ebfa144ddd25231c78db6a1935c7b4`. This evidence-only child preserves all 8,688 candidate files and their Git modes. The original qualification belongs to that exact product commit.

The first complete original macOS gate is durable job `1a24179ec38-e37d-9f67`, request digest `9118341f73e346371c6669f9104008882fdc7edbb8387cf5fa39a20cd0e7b924`. It ended successfully in **27.262245292 seconds**, with all **36 scenarios, 447 positive calls, 25 expected trap processes and two observer negatives** completed. All **111** original child commands have complete original stdout/stderr and terminal ECHILD receipts. The original outer 1,200-second and discovery/caller/link/execute 30/35/45/25-second limits were retained.

## Complete retained original bytes

`ORIGINAL.zip` contains all 517 native-output files, 7,753,772 uncompressed bytes. Its 1,187,253 bytes have SHA-256 `62641bd4717317043a41755d995eecd6649113f19dcd73d3de2f6fa7329c346b`. The complete original `REPORT.json` is 5,184,886 bytes, SHA-256 `cd99390a769b5f8740c372cbe0706cd9ea6b5bf91c60612649b9949d0e48403c`.

`ORIGINAL-INVENTORY.json` preserves the original exact integer filesystem observations. It is 207,174 bytes, SHA-256 `5273acc89aec4e09b6501a855d9175762055c4d59a82d32ec653ad6b05b70573`. The read-only collector read every original file twice, checked unchanged file and directory identities, and independently verified the resulting ZIP members, CRCs and original modes. No target was executed by that collector.

The prepared inputs are the original artifact 15850846350 from [preparation run 47352417248](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47352417248), job 145108020059. All twelve original source controls passed, with zero skips. The 13,594,606-byte original artifact ZIP SHA-256 is `fc2d3c06abe727f70a8aa45ff4c1a07c279ee552d13c8bb2cdeaf9ab70fa417d`; its complete 4,397-file extracted inventory was independently admitted before the Mac execution. The exact BUNDLE manifest SHA-256 is `f25d17b0579a397b39f8cc225331b49f422f22b283bd814488b4290edb57e48a`.

## Independent complete readback

`read_original_native.py` imports no product code and starts no subprocess. Its original `INDEPENDENT-READBACK.json` is 276,772 bytes, SHA-256 `f9d2c79265ef9f407ca955a3328364dffd74a5d084aa2c85cde5faa66b2a433d`. The reader checked:

- Every original output byte, SHA-256, ZIP CRC and mode; all original command intents, receipts and complete streams.
- All 3,927 prepared source files, 53,271,340 bytes, against the candidate Git blobs and modes; the complete prepared input inventory and its before/after physical identity.
- Every actual scalar result and cumulative resource observation, including the wrong-result 113 refusal and retained-resource negative.
- All 36 complete final executable files and their ordinary arm64 Mach-O platform, segments, UUID and PIE/stack declarations.
- Every byte of all 36 final-file HIA atoms: 513,732 bytes. The only allowed changes from the original emitted objects were their exact 1,736 closed runtime ARM64 BRANCH26 relocations. Every original HIA symbol retained its position within the indivisible atom.

To repeat the read-only verification, provide the complete original prepared bundle and the files in this directory:

```sh
python3 read_original_native.py --archive ORIGINAL.zip --inventory ORIGINAL-INVENTORY.json --prepared /absolute/original/hia-apple-aarch64-prepared --source-map CANDIDATE-SOURCE-MAP.json --output /absolute/new/INDEPENDENT-READBACK.json
```

The actual finite macOS execution is established. Physical-device qualification, iOS execution, signing, installation, MCP, actual mapped-memory bytes and whole-backend refinement remain false. This file-only comparison does not grant any of those qualifications.

Both earlier original native failures remain preserved in the product history: missing LC_UUID at cc2a72a, followed by the incorrect expected negative result at 7a6cb89. Their original jobs, outputs and executable bytes were retained; neither failed result was rewritten or relabeled.
