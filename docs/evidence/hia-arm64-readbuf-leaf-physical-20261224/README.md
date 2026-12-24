# Actual Mac and Android ARM64 guarded borrowed-byte leaf observations

Evidence-only snapshot from exact [Hepta source `cc742fef482fc64414136566495ec2529a28373d`](https://github.com/TrillionniumFoundation/Hepta/tree/cc742fef482fc64414136566495ec2529a28373d), [draft #1403](https://github.com/TrillionniumFoundation/Hepta/pull/1403), tree `3380a27a80d48fe51b0f05c67a7dc4618b919920`. This adds Android physical evidence to the [earlier Mac-only evidence](https://github.com/TrillionniumFoundation/Hepta/tree/ec4346b3c98ec1a7fdbe3de049eb30615f57f1be/docs/evidence/hia-arm64-readbuf-leaf-macos-20261224). Neither source backend, generic discovery, installed owner, native selfhost nor production deployment is changed.

Both separate emitted objects are a single 76-byte direct guarded readonly leaf, zero imports/relocations, one public symbol, and identical text digest
`0e60b48f7739ef5510e5a5e0f29ad4ed2c5ed96a8cfec3b8becfabda58a00a51`. The supplied-object SMT proofs are separate numerical/byte-array proofs, four UNSAT obligations per actual object, with explicit external caller allocation liveness/immutability premises. No arbitrary pointer validity assertion follows.

## Actual finite target outcomes

| Actual target | Cases / correct results | Full integer ABI and buffer/canary check rows | Whole code extent | Code RX map rows |
|---|---:|---:|---:|---:|
| Mac ARM64 | 93 | 93 | 1 | 2 |
| Android arm64-v8a device | 93 | 93 | 1 | 2 |
| Total new ARM object actual execution | 186 | 186 | 2 | 4 |

Each target performed exactly one actual native invocation of its original unmodified direct object linked into the independent caller. Each corpus included 88 real live allocated-pointer cases and five explicit null/empty/extent refusal cases. The caller's independent deterministic byte pattern and both surrounding canaries remained unchanged after every call. The actual allocation was private and guarded; data write permission was closed before invoking the function. Actual whole text matched original object → linked → loaded, before/after, in RX mappings. Packed status/Core result, full X0, restored aligned SP, X18 and X19–X29 canaries were observed. Actual X30 value was not separately recorded, nor FP/SIMD.

On the Android physical device the independent freestanding observer also read actual complete /proc/self/maps snapshots and checked the whole left/right 64KiB guard regions `---p` and middle readonly region `r--p` before and after (six additional actual mapping observations). It used Linux AArch64 mmap/mprotect/munmap only on its own disposable process allocation, and unmapped the owned range on exit. A separate operator performed the small cross-link with the 24 original mapping parser controls and no native invocation; the exact linked image and original object/source/proofs were transferred via an already configured authenticated route to the device operator. Same unique authorized device, exact full target executable before/after, terminal exit zero and owned temporary file/directory cleanup were verified. No app/UI/settings/accounts, release installation or fabricated overflow pointers. Numeric pointer wrap remains a proof-only check; actual cases never dereferenced arbitrary invalid pointers.

The new independent Android caller fixture [android_readbuf_observer.c](android_readbuf_observer.c), SHA-256 `6c1cb59db53cf2c2e201b0201a88e63a4f965d626cc5bf3a4a67b253c46648fd`, was used solely for the disposable diagnostic. It includes the original unchanged observer body except the exact frozen workload assertion from 11 targets/868 cases to 1 target/93 cases, in the disposable include copy; the retained original assembly and independent mapping parser/control suite were not weakened. The fixture's original scalar entry is renamed and not invoked; it calls the actual HIA leaf directly through the original ABI assembly observer.

Both physical terminal outcomes succeeded exit zero, complete durable logs. Independent persisted-file readback rehashed 18 Mac and 62 Android retained artifacts, recomputed the 186 actual results and ordinary integer ABI rows, and independently rebound original/linked bytes and loaded code/maps. The original Linux x86-64 borrowed-byte reference's 93 allocated/null/empty/status cases are **separate** reference-backend native calls and are not included in the 186 new ARM-native calls.

[OBSERVATIONS.json](OBSERVATIONS.json) contains sanitized digest identifiers for privately retained summaries, raw observation logs and independent readbacks. Those are identifiers of private records, not public artifact bytes or raw public custody. No private host names, paths, IPs, serials, boot IDs, absolute addresses or accounts are included.

This is not a model for general readbuf/mutbuf, arbitrary pointer liveness, aliasing/exclusive mutable ownership, general FFI/CFG/loan transfer, native ARM64 selfhost, installed Worker/MCP, Bionic/JNI/application delivery or whole ISA/ABI/safety/production qualification.
