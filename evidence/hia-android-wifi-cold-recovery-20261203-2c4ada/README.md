# Physical Android Wi-Fi loss, cold restart, and original receipt recovery

**Executed component PASS.** The original observer source is `4a9955d9ef504fa67ebdef5a442fc88641462c82`, on the independently qualified Android source `0c58990a73875458c913a6639da910e5dac33af9`. No product code or installed APK was changed during this observation.

The named device was Motorola razr 60 Ultra, model XT2551-3 / leap, Android 16 API 36, arm64, with SELinux Enforcing. The original APK remained 62,069 bytes / SHA256 `fd913c0a86c42c4cfe9a7c8b45904399a7c1ca056d15d353edfae652afebd628`.

## Original physical execution

AI395 job `1a23b2abaa3-e37d-3a0d` returned exit 0 with complete, durable output. The observer completed in 18.421963523 seconds; the measured Wi-Fi disable-to-enable interval was 11.057940947 seconds.

The actual sequence established all of the following:

- A new v8 request executed over the actual WLAN before Wi-Fi was disabled.
- Wi-Fi setting zero and absence of the original WLAN address were observed. The original 10-second client failed before acceptance while the radio was off.
- The app was stopped and cold-started while offline. Its process changed from PID 10788 to PID 27508; phone boot count remained 84.
- The original session, key, address, deadline, sequence and connection allowance survived. After the same network/address returned, the listener resumed.
- Old v8/v9 identities returned their original receipts. v9 was adopted, a second new native request executed, v8 was restored, and the old identities replayed.
- The four historical app-file receipts stayed byte-identical. Final state selected v8, generation four, six requests and no pending execution.
- The owned listener closed and the original enabled Wi-Fi/network state was restored; cleanup errors were empty.

There were 20 client exchanges, 19 actual accepted server connections, and 106 observer commands with 212 complete captured streams. The offline exchange did not consume a server connection. The original 600-second / 96-connection session, 8-second server watchdog, 10-second client limit, and native CPU 2-second / address-space 256 MiB / total 3-second limits were unchanged.

The independent recovery guard published durable READY before the radio operation and exited after confirmed normal restoration. Three separately executed process controls also covered disarm, actual owner death, and refusal of a substituted USB identity. The guard's 60-second total includes its restoration reserve; it does not claim survival of host failure or termination of its whole containing runtime unit.

Original physical report: 101,834 bytes / SHA256 `1187460b9cc6e6388fcb9a87657cd0b54985bd4ec4734307d93016362cc3f0e7`.
Final state: 975 bytes / SHA256 `ad47c921e1539a6b75b15b1c6112479085007a5b025e2eda5b466667c8baae4d`.

## Independent verification of the originals

On AI395, a separate reader checked every original command stream, all 20 canonical request frames, all 38 response-frame HMACs, complete response EOF, actual socket tuples, and the unchanged six retained private session records. Private session keys, USB serial and network identity remain in private custody. Public artifacts were checked against those actual values before export.

On a separate physical Mac17,2 arm64 host, job `1a23b5a771a-e37d-3ea8` returned PASS in 1.850344083 seconds. It read all 294 public archive members through complete gzip EOF/CRC and all eleven frozen input assets. Its exact reference source comprised 8,581 physical current files / 560,417,727 bytes, all matching Git objects, with no alternates or promisor packs. Reference preparation verified 8,759 objects and passed strict full Git fsck.

The unchanged final-ELF validator from the original `0c58990` source independently checked the original business objects against both final ELFs, their instruction/symbol ranges, RX mapping, actual entry, non-executable stack, and complete before/after loaded payload bytes. It verified nine authenticated-wire receipt observations and all six distinct app-file receipts, including all four historical identities. All twelve concrete changes to a final payload byte or actual entry address were rejected. It also bound each original request input and durable state entry to its complete receipt.

| Native request | Version | Actual child | Loaded business payload |
| --- | --- | --- | --- |
| `wifi_v8_20261203_2c4ada_v1` | v8 | 26646 | 22,772 bytes / SHA256 `c4d0f298488767c2738ba62c967d7690eed9cc91c6c7ba92ce09dc5055e50542` |
| `wifi_v9_20261203_2c4ada_v1` | v9 | 28625 | 22,116 bytes / SHA256 `4e291d2e54a3b88f9bea8cd57c80cd4a3a9fe685f24728b19095501093012e3e` |

Independent HMAC report: 8,139 bytes / SHA256 `5b9f7af9e8c7b1dd1f2b7d857accce2d7c36335477d4ad5d292fb9432bac69a5`.
Independent final-ELF/readback report: 32,897 bytes / SHA256 `5f281c247de44cfd847475944daf54f789dea6c054b7631503413f302a83856c`.

## Complete retained evidence

`android-wifi-originals.tar.gz`: 1,910,887 bytes / SHA256 `4e047dbe66dd7ee8edc2a8ef950972c8e39a782b318d908fd1dfa7601c9c764d`, Git blob `7fbfb1ab56274584229810a2e0249c901f31ae4a`. Its full 294-member inventory is `INDEX.json`.

`complete-reference-readers-and-originals.zip`: 2,051,968 bytes / SHA256 `686037252e611af336ff79c9fafe892cb3acf0ebf020bf8a05629adc2a32f4af`, Git blob `1b3ee6bf34e903a9923d0cd8839f4f6d57589474`. Its 79 members retain the exact reader/preparation sources and every retained top-level reference-preparation/readback record, with the complete object inventory.

Earlier reference attempts remain HOLD: the intentionally sparse original checkout was insufficient for a complete reference tree; cloning from that sparse donor failed; a public Git fetch timed out; and two local donors lacked exactly four objects. The final reference copied only exact original Git objects, obtained those four complete text blobs from the pinned public commit, verified all object identities and then materialized the full current tree. No authentication material was copied and no source object was fabricated.

The earlier final reader also retained a HOLD for an overly broad assumption that all human-readable command labels were unique. The final reader requires uniqueness of the exact selected app-file observations while preserving the complete original command inventory. It did not rerun the device, change the native validator, or relax any business execution check.

## Qualification boundary

This evidence closes the physical Android radio-loss / app-cold-recovery component for the exact installed APK and business payloads. It does not claim a phone reboot, an inflight radio cut after an authenticated acceptance, physical AArch64 Linux distribution qualification, iOS qualification, or a common Runtime/Hepta installation PASS. The original TCP-reset and receipt-commit crash profiles keep their separately retained scopes. `whole_delivery_qualified` remains false.
