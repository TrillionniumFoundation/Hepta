# Explicit AArch64 host profile and Android native compiler evidence

This is an independent development successor. It does not replace the frozen F2 / D2 / R3 release tuple, the original one-MiB construction profile, or the queued native Linux ARM workflow.

## Exact source

The seven new source files are published at commit `684d70d06bd1b3b6638bbf492e466f0c2ada94b6`, tree `a72880f17dd7b9bd8727be22641d0a8a1de36f26`, sole parent `f1defcc186dbc44e87307be0b6e5a3b75ca95f68`. Their complete bytes were read back and checked against the actual construction inputs. The source commit adds a separately named four-MiB image/output and packing profile. Source and workspace bounds remain one MiB, and the original function/block/operation limits remain unchanged.

The one-MiB host attempt actually returned NO_SPACE when compiling the compiler itself. Its original failures and receipts remain in `original-one-mib-component-evidence.tar.xz`; the new result does not qualify that old bound. A later construction attempt also failed because the local filesystem was full, after native construction and 13 controls. The successful run uses a new private directory and preserves that failure.

## Actual component construction

The complete explicit 610-file development closure was read before and after the construction. It is not a whole-repository readback. Four actual HIA native compile/pack calls produced this AArch64 ELF without LLVM, an assembler, or a linker for the compiler implementation:

- Bytes: 2,895,188
- SHA256: `cb8ad87f48cc19ac8aa5b3e7313d254724ccd6c6a8dcadf8a53b5bc18506c047`
- ELF64 ET_EXEC, machine 183, entry 4,194,480
- Original 600-second construction owner: 5.602461449 seconds
- Boundary controls: all 21 passed, including exact four-MiB packing, over-limit refusal, original one-MiB refusal, invalid profiles and poisoned image relationships

The freestanding image sets and reads back both soft and hard limits before its first input read or allocation: CPU 10 seconds, address space 256 MiB, stack 8 MiB, output file size 16 MiB, 32 file descriptors, zero core size, and non-dumpable state. The external wall remains 20 seconds. The original device attempt exited 134 before compiling its first input because a dynamic Android timeout process was launched after its parent applied the address-space limit. That failure is retained. The independent startup control reproduced the same failure with the ordinary true command. The new profile starts the external timeout first and has the freestanding compiler itself apply and verify the original limits.

## Actual Android execution

Named device: serial ZY22LS7WZT, XT2551-3, Android 16 / API 36, arm64-v8a, actual aarch64 kernel. No pairing, device settings or third-party files were changed.

Original durable job `1a24aed4695-e37d-13a7c` succeeded with exit zero, complete durable output and no retry:

- All 34 frozen projected Core JSON inputs were compiled on the device by the HIA-built AArch64 compiler.
- Every output object was byte-for-byte equal to its separately prepared native-HIA object.
- All four native negative controls passed: empty input, invalid JSON, forbidden argument, and input exceeding the eight-MiB wire limit.
- 50 actual commands, 4.005057413 seconds before the terminal report write.
- The original report is 68,495 bytes, SHA256 `a9fd3451287de69d2889c36a7a07449ec45d14bd5d4d9eed85f60163886ead9b`.

These are compiler-component results. They do not establish execution of the 354 positive business rows or 25 traps on this successor, an installed package or MCP service, physical Linux board qualification, or disconnect recovery. Those claims remain false.

## Complete retained evidence

`android-complete-evidence-v2.tar.xz` is 729,920 bytes, SHA256 `33b24ee76ab3a66a356f7f238dd71243d9006b389cf249ac32d8178de861719c`. All 355 members were read back and checked against its full member manifest. It contains the original failed device run, successful native-limits run, both complete input packages, both original owners, source pins, native outputs, command intents, stdout/stderr, component receipts and boundary-control reports.

The first data-only archive job failed because its full stat equality mistakenly treated access time as immutable. Its original request and failure remain in the successful archive. An isolated filesystem control confirmed a normal read changed access time while all stable identity fields and bytes remained unchanged. The replacement data-only archive records access times and checks dev/inode/mode/UID/GID/link count/size/mtime/ctime plus exact content instead; it does not rerun any device operation.

`original-execution-and-data-receipts.json` retains the actual requests, launch acknowledgements, terminal observations and startup diagnostic. All costs unavailable from these tools remain unavailable; no model invocation or performance superiority is claimed.

The original GNU Linux ARM consumer for the same prepared objects remains separately pinned at workflow commit `665e9989cfc567bf47c4c2abb143801481ab00dc`, run `47636312293`. Its latest observation during this publication was queued, with no execution or qualification credited to this evidence.
