# Android v3 exclusive-record recovery gate source

This source-only child of `de3cfa8693fafba5dc14f3d48ff0e49f20b28c9f` adds an explicit device observer for the already-built v3 APK. It does not rebuild the APK, alter the HIA payload, or qualify a physical device. All pre-existing product leaves and modes are preserved.

## Original evidence and scope

The product is PR #1184. The original normal build and its complete 109-file, 13-command readback are retained at `d6ae2afa65d72555bc38bee43e10a389338bc5ed`. The selected APK is 66,240 bytes, SHA256 `8c53a3c28b7f53a428a01198286b8fc0f1085360ae0fa3a0f10d337558c30411`. It retains the original certificate, 67,992-byte ELF, full 40,472-byte HIA payload, and 13,463-byte historical business authority. Current publication source identity is separate from that historical business authority.

The previous v2 gate and subsequent read-only effect query are retained as failure evidence at `c2d68927c58f61b960623dff333ddb1965b5da8c`. The new observer requires all original 217 gate files and 42 effect files, their whole bytes and physical identity, all 48 and 7 original ADB owners, and the exact earlier 369-file original-business history before any new device mutation. The original public `Os.link` EACCES remains a failed/unknown outcome. The older sequence 24 remains UNKNOWN. No original request is replayed, replaced, or given a new deadline.

## Explicit new attempt

One separately registered attempt keeps the existing 600-second gate plus one 3-second cleanup interval, unchanged ADB `NPROC=0`, the existing server identity, the same APK signing identity, all nine old request IDs, and the original 24 fixed TCP exchanges. Missing old business state or any old receipt refuses execution. The recovery APK does not execute a missing business request. The new installation and new listener session are explicitly new candidate qualification effects; historical costs and deadlines remain separate.

The record format is v3 framed publication. Four independently observed record reads bind the complete raw two-line bytes, current reader PID/boot/source, explicit file and parent fsync, unchanged full bytes after observation, and the original v2 semantic record. A parseable frame is not a terminal grant. Unknown observation, partial frame, changed inode/source/process, incomplete owner cleanup or an unresolved TCP effect prevents PASS. Force-stop still does not manufacture a terminal for the killed listener instance.

## Source relation

`SOURCE-RELATIONS.json` and `SOURCE.patch` retain the complete 29-change forward/inverse relation to the original 44,393-byte observer. Twenty-seven original functions, the original 24-command function, and the complete original ADB owner are unchanged. New source files copied from the earlier observer candidate are copied at their existing full Git blob identities, not re-authored.

`CONTROLS-RESULT.json` records 21 actual finite controls, no skips, including complete original build-archive parsing. The initial syntax-only test failures and exact initial source remain. No ADB, TCP, compiler, target, model or device operation occurred in these controls. They do not substitute for the future unique physical device gate.

The test archive inputs are the immutable original build ZIPs already named in the test and report. Private device identities, IP addresses, session tokens, original command arguments and private inventories are deliberately absent from this public source evidence.
