# Explicit Android listener record publication v3

The original version 2 device gate failed at `Os.link`: the Activity returned `EACCES` before any TCP connection. Its same-signer upgrade, nine original receipts, all 48 closed ADB commands, original UNKNOWN outcome, and separately failed read-only summary are preserved in commit `c2d68927c58f61b960623dff333ddb1965b5da8c`. Nothing here upgrades those outcomes.

This source candidate adds a named version 3 profile. The complete version 2 producer, reader, builder and tests remain unchanged. The new normal builder captures 13 complete source files and retains the same 13 build commands, original 120+3 command bounds, original certificate, original signing-key custody and complete 67,992-byte native ELF equality gate. The historical business authority remains its original 13,463 bytes. The APK has versionCode 3; normal NDK/SDK compilation and actual device execution are still pending at this source checkpoint.

## Immutable record protocol

The fixed Android adapter creates the final record with `O_CREAT|O_EXCL`, `O_NOFOLLOW` and `O_CLOEXEC`. Each file is ordinary and single-linked; every read binds its held descriptor to the original inode and full current path metadata. There is no hard-link, rename, truncation, overwrite, removal or retry of an existing record. A failed or interrupted publication leaves the original partial or complete file in place.

The writer first writes the complete one-line JSON payload, synchronizes that file and its parent directory, and rereads all payload bytes through the same descriptor. It then appends the fixed 88-byte `HIALISTENER03` marker containing the payload length and SHA256, synchronizes the file again, rereads the complete framed bytes and closes its owned descriptor. Any failure propagates. This is a framed acceptance protocol, not an atomic whole-file replacement. A marker proves the writer reached the step after the initial payload and parent synchronization; it alone does not prove that the final sync or close returned successfully.

The explicit `listener_record_observe` Activity operation performs a separate read of the same existing inode, verifies the complete frame, synchronizes the record and parent, rereads every byte and closes the descriptor before returning a measured readback. It performs no business/native execution, record rewrite, session restart or automatic retry. Its reply explicitly leaves the original writer outcome unclassified. It returns before the existing `resumeLan` and native-dispatch paths. The current device gate must authenticate that new reply against the actual APK, complete two-line raw record, current process/boot and observer source. Pure Python parsing continues to report `device_qualified=false` and requires external physical authentication.

The payload retains the original v2 semantic schema; the storage and recovery-read profile is explicitly v3. Plain v2 JSON cannot be treated as a v3 committed record. The old v2 parser is preserved, and a new reader handles the framing. The original nine business IDs, 600-second session, 8-second connection, 96-connection ceiling and complete LAN handler remain unchanged.

## Actual finite controls

The new 21 controls passed in 1.145716903 seconds with all 17 observed input files byte-identical before and after. A real existing JVM compiled and executed the exact portable publication helper: 403 assertions covered ordered writes/syncs/readbacks, duplicate publication, partial body and marker writes, both file-sync failures, parent-sync failure, descriptor-close failure, independent subsequent sync-read recovery, every truncated prefix, every single-byte mutation, and ordinary real-file/symlink cases. Those are observer component controls, with zero ADB, TCP, NDK, Android device or business-native calls.

The complete v2-to-v3 generated Java relation has five forward/inverse changes. The original v2-to-original-business relation also inverts exactly. The new builder has 15 explicit changes; its complete `Gate.run` and `Gate.save` bodies are unchanged, and the constructor changes only the named report schema. An initial relation-harness assertion incorrectly compared that intentional constructor schema as unchanged; its failure is preserved. The corrected relation checks the original run/save bodies and the exact constructor inverse.

## Public API references

The fixed adapter uses documented `android.system.Os` and `StructStat` APIs: <https://developer.android.com/reference/android/system/Os> and <https://developer.android.com/reference/android/system/StructStat>. The AOSP Android 16 QPR2 application policy explicitly denies file hard-links to untrusted apps: <https://android.googlesource.com/platform/system/sepolicy/+/android16-qpr2-release/private/app_neverallows.te>. That policy is consistent with the observed EACCES; it is not a claim to have read the phone's exact loaded policy. No permission or SELinux setting is changed.
