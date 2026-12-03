# Physical Android freestanding-owner evidence

## Frozen product and scope

This record concerns product commit **3dcb1d00c25c9f68a2007f47b125caca198def26**, tree **7600cbe68415545b5a4aee064167088e93f314d3**, proposed in [Hepta #1047](https://github.com/TrillionniumFoundation/Hepta/pull/1047). Its sole parent is 4866761748e05c1e45d2575349db9db348777e51. Only the Android C caller and APK builder changed.

This evidence commit adds documentation and the external failure-injection observer. It does not change the product commit or imply that the APK was built from a later documentation commit.

The actual result is an installed **Motorola XT2551-3 (moto razr 60 Ultra), Android 16 / API 36, arm64-v8a, SELinux Enforcing** application running the original HIA SHA business objects. Complete machine-code and digest checks, application adoption/rollback, and old-request recovery passed. Bounded timeout and owner-cancellation controls separately passed on the private Android 34 arm64 AVD.

LAN recovery, physical-device fault injection, the common D5/R5 distribution and the fresh-Agent MCP milestone are explicitly outside these passing claims.

## Observed failure and the repair

The original APK installed and reached READY. Its native child then aborted with SIGABRT under the original 256 MiB address-space limit. The actual Android log recorded:

> Scudo ERROR: internal map failure (NO MEMORY) requesting 8650752KB

The original v8 ELF was 40,064 bytes, SHA-256 **5c04ebf8aa63ab5840a2e1d106ceaed19025a03c13b508af35fc7b33719dc91c**. It failed with the same byte/count arguments 65/64 in about 44 ms. The original APK, logs, emulator data and failed observations remain retained.

The repair removes Bionic/Scudo startup from the caller by using freestanding AArch64 Linux syscalls. NDK compiles the mechanical caller and observation code; the HIA Core, original objects and complete business instructions remain unchanged. The final ET_DYN images have no dynamic interpreter, needed shared libraries, runtime relocations or unresolved startup work. All author inputs, retained preprocessed C, actual compiler/linker/ELF-reader bytes and packaged members are bound.

The original limits remain:

| Limit | Actual bound |
| --- | ---: |
| Child CPU, soft and hard | 2 seconds |
| Child address space, soft and hard | 268,435,456 bytes |
| Child core size, soft and hard | 0 |
| Total native-owner wall ceiling | 3,000,000,000 ns |
| Normal child work deadline | 2,750,000,000 ns |
| Cleanup reserve inside the total ceiling | 250,000,000 ns |

The 250 ms reserve is included in the original 3 seconds. It does not add a cleanup interval after that ceiling. The child sets SIGKILL as its parent-death signal and rechecks its actual parent. The owner uses nonblocking waits, checks kill results, and refuses success if the child has not been reaped, ECHILD has not been observed, the process group remains populated, or the deadline was exceeded.

## Production construction

The production CLI ran from the clean product commit and completed all **22** final-container refusal controls.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Signed debug APK | 53,877 | 9471aeda6a40989fe9d7788ab98ad7552f69559d9d8ef4e10c6145ce0864f284 |
| v8 final ELF | 42,160 | 9f54549c544a0af818786d685f784e1052de6bdfb61ef914451e850229506164 |
| v9 final ELF | 41,504 | 29ed0c5589b0e310266779809412c68ae2c47d72f2eee609beebf39b3feda1b3 |
| Complete preprocessed caller | 29,621 | 77887051c0be09dfa8f04dac61b94c01fe1a38512fb5b2f916369609b76e9b4f |

Both APK ELF members exactly equal the independently constructed native components. The business bundle manifest remains **4fa75ba16c1a87cce90a99ddea92719c870c257eb476934360581d4facf507e9**. Detailed source, tool, object and payload identities are in [the machine-readable evidence](HIA_DIRECT_ANDROID_FREESTANDING_OWNER_QUALIFICATION.json).

## Actual physical application

The package was absent before installation. The exact APK was transferred over the existing configured SSH connection, hashed on both sides, installed on the named USB device, and hashed again at its installed path. No phone reboot, data clearing, uninstallation or system-network change was used.

The frozen matrix contains both v8/v9, byte values 0/65/255, and lengths:

0, 1, 55, 56, 63, 64, 65, 119, 120, 127, 128, 1023, 1024.

That is **78 actual native process requests**. Every request independently checked the complete 32-byte digest and all loaded business bytes before/after execution. The checks also bound the actual file-backed RX mapping, ELF/load bias, entry, inode, parent/child PIDs, original resource limits and completed owner cleanup.

The **93 application operations** additionally covered cold app restart and same-key replay, old-key conflict, invalid inputs, v9 adoption, stale-generation refusal, rollback to v8, and old v8/v9 request recovery after rollback. Final retained state is v8, generation 2, 78 completed requests, with no pending outcome.

All 39 v8 requests completed within 1,778,437–12,371,771 ns of owner wall time; all 39 v9 requests completed within 1,096,667–7,188,281 ns. The device reported 4096-byte pages. These are functional-run observations, not a controlled performance comparison.

A separate Mac reader verified the full archive and all **1,754 members / 827 raw command records**, then re-parsed all 78 actual receipts against the packaged ELF and original object using the ELF reader. Every digest, resource bound, loaded payload and retained-replay hash passed.

| Evidence | Bytes | SHA-256 |
| --- | ---: | --- |
| Production APK build report | 36,113 | 995a02ccfc1a3c151538f3f6f8675f863c727f8566843129cd457b1efe1382cc |
| Raw phone report | 623,284 | b30b6564ad2554fed2a16cc21d73c257fb77ca26e569848e0fa162aadffbc2e6 |
| Complete phone evidence archive | 4,665,344 | d8f0f50feb4b3d0f878e5643bec760de20087407acd2a1779f5e41fc3f89677f |
| Independent readback report | 75,096 | 5d46cdfcd16fd932e036f2b7108aced41999a60bf61c2f593410381a9142c937 |
| Final retained application state | 10,961 | 54025f8e4ac5926eef9c06d408209c324254858fb654ca01daf7166b3baf7ed3 |

The complete original reports remain in the task's retained evidence directories. This public index includes a hash of the device serial and preserves the original raw-report hashes.

## Actual failure injection

The [external observer](../tools/diagnostics/hia_android_owner_fault_probe.c) is the exact 8,897-byte source used for the successful controls, SHA-256 **12b8bff207d49a259bd73654d47bce1e764a8c63a42c36d4ce25545adb2425d7**. It is not linked into the APK. It executes the unchanged native ELF, verifies the actual child identity and original limits after exec, delivers a real SIGSTOP, waits for its signal-delivery stop, then detaches the child. The kernel-reported stopped child has no tracer.

The slow-child control let the original owner reach its own deadline. It returned the expected failure, child status 137, in **2,825,152,460 ns**, with actual reap, ECHILD, empty group and complete cleanup before the original 3-second ceiling. Both PIDs were absent.

The cancellation control externally killed **only the owner**. The child disappeared through its parent-death signal within **5,168,500 ns**; both PIDs were absent. No native PASS receipt was emitted.

The final fault-control report is 25,762 bytes, SHA-256 **5c66ccf1a2306af8ec79f817b99c6eb521d138bdd57ca2df556474e451d66edb**. The AVD completed guest sync and orderly shutdown with exit 0.

Earlier diagnostics remain recorded: an unsupported strace time suffix was rejected before product execution; a five-second ptrace delay retained the child and caused the product to correctly fail with reaped=false; a first external observer attempted signal injection at an exec-event stop and failed to observe a stopped child. None of those failed controls is counted as a passing cleanup result. No production source or resource ceiling changed between them and the successful control.
