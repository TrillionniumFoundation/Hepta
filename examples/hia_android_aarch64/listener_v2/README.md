# Android listener terminal observation and original-request recovery

This is an independent recovery APK source candidate, based on the actual a0fc Android build and the nine original committed receipts observed by the 9ff device observer. It is not an update to the common Hepta/Runtime product pair.

The original listener sequence 24 remains **UNKNOWN**. Its client received no bytes and later read-only observations did not establish the cause. Nothing here rewrites that result, restarts its deadline or resends its packet.

## Exact compatibility boundary

The old signed APK is 53,801 bytes (SHA-256 `1c3e37703218befda404e39b213a040114bc3808ca4ca39b590c66f778ad8fa0`). Its native ELF is 67,992 bytes (`275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0`) and contains the complete original 40,472-byte HIA business payload. The normal original C/object/NDK recipe is retained. The new builder must rebuild the entire ELF byte for byte before it may package the new Java observer.

The historical `android-manifest.json` remains the exact original 13,463 bytes (`aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc`). Existing state and receipts bind those bytes. That file still describes the historical a0fc build; it is **not** relabeled as a current source manifest. A separate `listener-observer.json` binds the new source manifest, generated Java, pure listener accounting class, fixed recovery inventory and unchanged numeric limits.

The package remains `org.hepta.directarm64.v9`; business version remains 9 and Android versionCode becomes 2. The builder requires an explicitly supplied existing private debug keystore. It never generates or replaces a key. Both the original and new APK must actually pass the SDK apksigner checks with the original single certificate SHA-256 `2a11172073c86d820df94b00c87fe0b2795471082acc5b100b5ea14e60fe801c`. Before/after reads bind the complete key bytes and physical identity without publishing the key. These are build acceptance requirements, not a claim that the new APK has already been built or signed.

## Listener records

Each new listener instance receives a random 128-bit instance ID. It writes a separate origin, optional lifecycle stop request and terminal record. Names are confined to the private application directory. Publication writes an exclusive temporary file, syncs its contents, atomically hard-links it to a previously absent destination, syncs the parent directory and reads back the entire published record. An existing destination is never replaced.

Origin and terminal records bind the same session and key **digests**, historical business authority, current observer manifest, actual app PID, boot count and original session start/deadline. They retain the actual stage, exception class/message digest, committed connection count, last committed sequence and actual monotonic end. The sequence is explicitly the value persisted before the transport-accepted reply; it does not assert delivery of that reply.

A controlled `onDestroy` or `lan_stop` first records a stop request and closes sockets. Only the listener loop's final path writes its terminal. A terminal claims closed listener/active sockets, and explicitly does not claim that the Java thread has returned or the app process has exited. The reader never promotes a serialized record into authenticated device qualification. External full APK, physical record and original operation custody remain necessary.

Unexpected process death can prevent a terminal from being written. An absent record remains absent/UNSETTLED. The source does not reconstruct an old cause from later process or port absence. A configuration that cannot be reread is recorded as unverified with the last known counters, never fabricated zero counters.

## Recovery only

`RECOVERY_INVENTORY.json` commits the exact nine original IDs, bodies and whole receipt hashes, including the independent original prefix readback reference. On every entry the new Java observer requires the existing state, generation 1, all nine original records and their complete receipt bytes. Missing, changed or pending data is a refusal.

The existing original native verifier and native execution body remain byte-identical, but this candidate inserts an explicit refusal before the new-execution branch. Only existing committed IDs can return `REPLAYED`. The closed recovery operation domain excludes selection changes. There is no new native business execution in the proposed recovery gate.

## Original limits and new gate scope

The listener retains 600 seconds per session, 96 connections and 8 seconds per accepted connection. It resumes a session with its original absolute deadline and remaining count. The existing native 2-second CPU / 256 MiB / 3-second outer envelope remains in the original unreachable new-execution body. The existing ADB NPROC 0 and one absolute 3-second cleanup allowance remain requirements for the future device observer.

`RECOVERY_GATE.json` declares one **new-version first qualification**: a same-signer upgrade; complete original data readback; one new session; intentional TCP RST/retrieval; an actual app process restart; all nine original ID/receipt replays; a known altered-body refusal; and controlled listener stop. It has 24 declared TCP attempts and its own 600+3-second owner, with all historical failed costs retained separately. It does not claim the original 41-connection gate passed, nor an OS reboot, whole Runtime pair or self-hosted Android compilation.

The plan is not an executed device result or a substitute for a bounded concrete runner. Unknown upgrade, Activity or LAN outcomes retain their original operation IDs and stop mutations; later observations are recorded separately.

## Actual finite validation

The first candidate source gate ran 32 tests with zero skips in 3.068431150 seconds under the original 60+3-second control owner. It included 20 actual pure JVM accounting assertions, full reads/CRC of the original 125-member public build archive, complete source inverse relations, original numeric-budget equality, actual old signer-output parsing, and negative record/custody boundaries. All source bytes/modes/physical identities were unchanged; the owner observed ECHILD and an empty process group.

Independent review then identified a socket-close observation error: a failed close erased the only active reference. The author also checked the [official Android 34 FileOutputStream contract](https://android.googlesource.com/platform/prebuilts/fullsdk/sources/+/refs/heads/androidx-transition-release/android-34/java/io/FileOutputStream.java), which leaves a supplied descriptor owned by its caller. Three new captured-statement JVM controls failed against that first candidate. Their complete failing outputs are retained.

The final source changes only those two resource paths: the supplied descriptor now receives an explicit owner close in `finally`, before publication; the active socket reference is cleared only after `isClosed()` confirms closure. A persistent close failure therefore prevents a successful terminal record. The same three controls plus the original 32 unchanged methods passed, 35/35 with zero skips, in 6.321338483 seconds under the same 60+3-second owner. The controls exercised normal writing, write/stream/constructor/owner-close failures, transient and persistent socket-close failures, and already-closed sockets that throw. The descriptor control uses the documented Android ownership contract in a neutral JVM double; it is not execution of Android libcore. ECHILD, empty process group, complete original source admission and terminal physical equality were all observed.

This was ordinary Python/JVM source and data validation. It ran no ADB, APK, target ELF, network listener or model. Full MainActivity compilation against the actual Android SDK, a normal new APK build, signing and physical-device qualification remain required.

## Files

- `tools/hia_android_listener_recovery.py`: exact original artifact reader, reversible Java transformation, compatibility producer and strict reported-terminal parser.
- `tools/build_hia_android_listener_recovery.py`: independent normal NDK/SDK build with full native equality and existing-signer upgrade checks.
- `HiaListenerState.java`: pure monotonic accounting for one listener instance.
- `RECOVERY_INVENTORY.json`: fixed complete nine-receipt commitments.
- `APP_SOURCE_PINS.json`: exact 11-file current source inventory.
- `tests/test_hia_android_listener_recovery.py`: original 32 finite source/data/JVM controls.
- `tests/test_hia_android_listener_resource_closure.py`: three actual captured-statement JVM resource controls, with the original failures retained.

## First actual SDK build and public API repair

The first normal build of source `5544d937b3afe09e03edf0791188a3b4c53ce23f` completed its six original NDK/readelf commands and the complete original ELF/image equality check. Its seventh command, the real Android SDK 34 `javac`, failed because `Os.unlink` and `OsConstants.O_DIRECTORY` are not public SDK APIs. The complete 196,023-byte failed report and original compiler stderr are retained; it produced no new signed APK or device result.

This source child uses public `Os.remove` for the exclusive temporary file. It opens the parent with `O_RDONLY | O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC`, then requires `S_ISDIR(Os.fstat(directory).st_mode)` inside the existing close-finally scope before syncing. The nonblocking flag preserves bounded refusal for an incorrect file type. Full module and generated-Java inverse checks prove that these are the only changes. Both captured JVM resource-control fragments and all 35 previous test methods remain byte-identical; those controls were not rerun or relabeled. The next normal SDK build is a new attempt with the same command budgets, original key, native ELF and historical authority requirements.
