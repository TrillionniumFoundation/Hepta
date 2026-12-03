# iOS durable request and Apple caller components

This change is based on source commit 53b78cdba3a6d4300c083f70e2e625a45709183d. It preserves that source's directly emitted SHA business objects and its original evidence. It adds a durable request journal to the unsigned iOS shell and verifies every loaded payload byte both before and after each native call.

## Request behavior

The journal stores three append-only files for each stable request key: pending identity, retained native receipt, and a commit marker. File contents and their directory entries are synced. New records use exclusive publication; an existing record is never truncated or replaced.

The complete request identity is id, version, byte, size, core_sha256, and prepared_manifest_sha256. A key with a different identity is refused. A new request must match the currently installed app identity. Existing completed requests retain their original identity and can be read after an app upgrade or rollback.

A process exit after retaining the receipt but before publishing the commit marker is recovered from the exact retained bytes without executing the native function again. A pending request without a complete receipt remains HOLD, with its original record preserved. A committed request that has lost its receipt also fails closed. The old launch counter no longer chooses reusable capture names: raw captures and launch reports use fresh UUIDs and exclusive creation.

The app exposes three integration entry points:

- HIARequestDispatch(key, request): create or resume the exact request.
- HIARequestReceiptForKey(key): read only an existing complete receipt; it never executes native code or repairs a commit marker.
- HIARequestStatus(): read current app identity and the explicit capability limits.

The app's existing eleven SHA fixtures and the inspection request use the same dispatcher. Reports distinguish executions performed now, replayed receipts, and recovered receipts. Replayed inspection data is retained evidence from its original execution; it is not presented as a new live readback.

## Actual validation

The production REQUEST_STORE_SOURCE was compiled with Foundation and exercised through fresh macOS processes. All 33 storage controls passed across 41 recorded commands. These include real process exits after pending, after the durable receipt, and after the commit but before the response; six identity conflicts; malformed requests and keys; missing, truncated and corrupted records; symbolic links and hard links; and a competing process holding the journal lock.

The callback used by these storage controls is explicitly synthetic. These results demonstrate the actual file, lock, process-exit and recovery behavior; they do not claim iOS execution.

The strengthened Apple caller was linked with the original immutable v8/v9 macOS business objects and actually executed for all 22 finite SHA requests. Each execution compared the complete loaded payload with the final file before entry and again after entry, retained the executable descriptor across the call, re-read the file, and checked file identity and the actual RX region. The independent original Apple reader checked every non-relocation byte and the complete relocation inventory. The original --inspect and 32-byte output interfaces also passed four actual compatibility calls. Eleven additional receipt corruptions, including a Boolean in an integer field, were refused.

Both v8 and v9 iPhoneOS arm64 containers were compiled and linked successfully with the new caller and UIKit/journal shell. The final files have platform iPhoneOS and no code-signature load command. The complete original SHA object bytes were retained. These iPhoneOS files were not signed, installed or executed.

## Source and original evidence pins

| Item | Bytes | SHA-256 |
| --- | ---: | --- |
| Original prepared Apple manifest | 11404 | 4fa75ba16c1a87cce90a99ddea92719c870c257eb476934360581d4facf507e9 |
| iOS builder | 40659 | 72b5cb39d8e85aa4eac7fe1fdfce221bce46e7f06fe9b5dbf9b5211c19dfd505 |
| Apple caller | 9594 | 6e3ed7684128dc333c6702fe7f90715cd6362121878fa80fa89a51412f546381 |
| Storage-control report | 33041 | c25e0e122a5c3818cb94e927cf5c02b261a213d8cae8576d48bebce3ee7f2833 |
| Caller / iOS compilation report | 50387 | 4baf699b21eeabca454eb15fd688ce9ff9350162f7460c93a5222cf1bc734e25 |

Original storage job: 1a23a5614d3-e37d-28f3. Final caller/compile/compatibility job: 1a23a5bbbca-e37d-293e. The preceding caller-only pass remains recorded as 1a23a57b079-e37d-2908. Both finished with exit 0, complete and durable output, no timeout and no supervisor stderr. An earlier launcher syntax error, before any source write or qualification execution, is preserved in OWNER.json.

The full reports are retained under evidence/hia-ios-durable-request-20261203-2c4ada/. The original immutable business bundle is separately pinned by its manifest; the new caller and shell are explicit new component sources, not relabeled original bundle files.

## Remaining scope

This component does not grant iOS signing, provisioning, installation, execution or real-device qualification. Its journal preserves unknown outcomes; it does not implement a hard iOS CPU, wall-clock or address-space owner. Its report flags remain false for these limits, network recovery, and whole native delivery. LAN transport is being developed separately and is not included in this commit.

The source build command continues to require a newly prepared, clean source bundle before creating a new unsigned app package. It does not accept edited source bytes inside the old pinned bundle.

The Linux common D5/R5 source, native authority, original 180 + 3 second cold budget, release controls, and installed image are untouched.

## Portable receipt reader and complete retained artifact

The separate `portable_receipt(module, binary, original, metadata, observed, request)` adapter checks the exported final Mach-O, the original object, the complete before/after loaded bytes and the actual request digest. The original same-machine `complete_receipt` gate still requires a supplied physical stat and is unchanged. The portable adapter requires positive integer PID/device/inode observations and an exact final-file size, but always returns `remote_stat_independently_verified=false`. It never substitutes a local export's inode for the remote file's identity.

Four read-only test methods passed against all 22 retained original receipts, with 15 corrupt-receipt cases, four invalid request cases, and the preserved same-machine stat requirement. This readback performed zero native calls. Original job `1a23a64458d-e37d-29f2` completed successfully in 0.054 seconds for the suite. The preceding launcher fixture-path failure is retained in OWNER.json and did not run the controls.

The complete original source, command streams, final binaries, receipts and storage states are in `evidence/hia-ios-durable-request-20261203-2c4ada/hia-ios-durable-request-evidence.tar.gz`: 1,579,148 bytes, SHA-256 `2a49d9576193948fb662ff96f9648c9b41b415f1d1dd9b9a31ccca3510fdc546`, Git blob `b6ab03ed9ac3a4f719dd8557d43aa9af8b0de14f`. Its 389 regular members contain 8,027,576 uncompressed bytes. Every member was read back and compared with its captured original, followed by another physical check of all originals. The two deliberately created symlinks used by refusal controls are preserved as metadata only; the archive does not recreate them on extraction. The original prepared manifest is retained separately with its unchanged pin.

The offline reader controls can be run with `python -m unittest tests.test_hia_direct_ios_portable_receipt`. They verify the entire archive and manifest pins before reading the retained actual observations. This remains historical Mac execution evidence plus portable reader validation; it does not grant a new iOS execution or remote filesystem observation.
