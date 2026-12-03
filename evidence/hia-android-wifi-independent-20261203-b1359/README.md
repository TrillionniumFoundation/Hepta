# Independent Android Wi-Fi and cold recovery readback

The existing physical Android observation in [#1070](https://github.com/TrillionniumFoundation/Hepta/pull/1070) passed. This child adds a second, standalone reader of its retained originals. The reader independently parses ELF headers and sections, reconstructs the authenticated wire frames, checks the complete native receipts, and reads every archive member. It imports neither the original observer nor its native validator, and performs no device command, network exchange, model request, or business execution.

## Exact sources and result

- Installed business source: `0c58990a73875458c913a6639da910e5dac33af9`.
- Executed physical observer: `4a9955d9ef504fa67ebdef5a442fc88641462c82`.
- This evidence child starts from `3690b44f5a14878b9bdb58c618d5d345639e129a`, which already preserves the physical execution and its original independent readers.
- Portable reader: 24,549 bytes, SHA-256 `eee19c6ba7ca911603b3b4df61b7e74cf17a8679eb185b61cc6d5d3b5d673a1b`.
- Actual portable-reader result: 3,929 bytes, SHA-256 `96aee975e19e0201f37fc42df31560191fb30a6aca1184833798e46cf4da92d5`.
- Original physical report: 101,834 bytes, SHA-256 `1187460b9cc6e6388fcb9a87657cd0b54985bd4ec4734307d93016362cc3f0e7`.

The portable reader completed successfully in 0.121351583 seconds. Its durable process returned exit 0 with complete, durable output and no timeout. The original physical process was separately observed as succeeded, exit 0, with complete and durable output. This is readback time; the physical observation itself took 18.421963523 seconds.

## Independently checked evidence

| Record | Complete check |
| --- | --- |
| Frozen observer source | All three full source files, SHA-256, Git blob identities, and original guard-test output |
| Original command capture | 106 commands and all 212 raw stdout/stderr streams |
| Authenticated wire | All 20 request HMACs and all 38 response HMACs; original request identities and complete response frames |
| Offline request | Sequence 3 had no accepted connection and no response bytes |
| Server records | All 19 accepted connection identities, sequence inventory, endpoint pairs, and original watchdog bounds |
| Session recovery | Six original private session records; the same session, key, deadline and connection allowance across the offline cold restart |
| Original native results | Six distinct durable receipts, including both new executions and all four historical identities |
| Final native code | Both original AArch64 object text sections equal the complete final-ELF RX payloads and every before/after loaded-byte receipt |
| Native limits | CPU 2 seconds, address space 256 MiB, total wall 3 seconds, 2.75-second work and 250-ms cleanup reserve, actual child/owner and cleanup observations |
| Actual Wi-Fi loss | Complete adjacent radio-setting/WLAN-address polling pairs; the final pair observed radio disabled and address absent |
| Restoration | Original WLAN identity and address, unchanged phone boot count, new app process, disarmed recovery guard, and the owned listener stop response |
| Retained state | Original four receipts byte-identical; final v8, generation 4, six requests, and no pending execution |
| Public archive | All 294 members / 9,571,259 decoded bytes, complete gzip EOF/CRC, individual hashes, and comparison with original physical files |

The reader opened 346 distinct files / 11,536,183 bytes and reread them after verification to detect changes. Its original archive is 1,910,887 bytes, SHA-256 `4e047dbe66dd7ee8edc2a8ef950972c8e39a782b318d908fd1dfa7601c9c764d`, already preserved by the parent. No archive or private authority is duplicated in this child.

## Reproduction

Provide the retained original observation directory explicitly. It must contain its original `attempt-v1`, `source`, `export-v1`, preparation record and guard-test streams. Private session records are needed to independently recompute HMACs; the reader keeps their keys in memory and publishes no key, USB identifier, network name, or host path.

```sh
python3 -I -B readback.py --input-dir ORIGINAL_OBSERVATION_DIR --output NEW_READBACK_JSON
```

The output must be absent and outside the original evidence directory. The reader changes no original input. Running this reader is not a new physical-device execution.

## Retained earlier reader outcomes

`RETAINED_ATTEMPTS.json` records every attempt in this independent readback. Attempt v1 stopped because its suffix-based label lookup also matched a session-record label. Attempt v3 stopped because radio polling legitimately produced more than one observation. The final reader uses exact label names and preserves every adjacent polling pair before checking the terminating pair.

The v2 launch returned an unknown outcome. Observations of that original identity could not find its remote job directory, and a separate read-only check found neither its output directory nor any reader file. It remains recorded as launch-unknown. Later work performed only separate readback computations and never repeated a device operation.

The corrected v4 reader passed. The v5 portable form then passed with explicit directory arguments and no host-specific source path or child PID in its public result. All earlier original reports and failed reader records remain retained; they were not overwritten or relabelled.

## Scope

This supports the already executed physical Wi-Fi radio-loss and app-cold-recovery component on Motorola razr 60 Ultra / XT2551-3 for the exact installed APK. It does not extend the observation to phone reboot, radio interruption after authenticated acceptance, a physical AArch64 Linux distribution, an iPhone, or the common Runtime/Hepta installation. The original component budgets, source, APK, business objects, native verifier and overall delivery status are unchanged.
