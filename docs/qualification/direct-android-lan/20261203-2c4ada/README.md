# Direct Android authenticated LAN qualification

## Qualified source and device

The separately installed `org.hepta.directarm64.lan` application from commit
`0c58990a73875458c913a6639da910e5dac33af9` completed this profile on a physical
Motorola razr 60 Ultra (XT2551-3, device leap), Android 16 / API 36, arm64-v8a,
with SELinux enforcing. The installed APK is 62,069 bytes, SHA-256
`fd913c0a86c42c4cfe9a7c8b45904399a7c1ca056d15d353edfae652afebd628`.

Its v8 and v9 final ELF bytes are identical to the freestanding native caller
qualified at `3dcb1d00c25c9f68a2007f47b125caca198def26`. The shared business
manifest is `4fa75ba16c1a87cce90a99ddea92719c870c257eb476934360581d4facf507e9`.
Both original business objects, every payload symbol, the complete linked
business text, and the complete live RX bytes before and after each of this
profile's four native calls were independently read back.

## Actual execution

The original driver completed in 8.720106581 seconds. Its terminal record has
exit code zero, complete durable stdout/stderr, no cancellation, and no timeout.

| Observation | Actual result |
| --- | --- |
| Authenticated business exchanges | 25 |
| Complete server socket events | 31 |
| Fault and refusal controls | 10 |
| Original native executions | 4 |
| Final selection | v8, generation 2 |
| Retained requests | 4, no pending execution |
| Physical device boot count | 84 before and after |

The client connected directly to the phone's selected private WLAN address.
Client and server socket tuples and request hashes were cross-checked for every
accepted request. No ADB TCP forwarding or reverse tunnel carried the business
requests. Existing authorized ADB access installed the isolated debug package,
provisioned its private session authority, and observed process/state custody.

The connection-loss case read the authenticated acceptance frame and then closed
the actual client TCP socket with zero linger. It recorded the business outcome
as UNKNOWN and read no final result bytes. A later request with the same business
identity returned the original execution receipt. The complete original receipt
and retained state remained byte-identical during replay.

A separate application process stop and restart resumed the original session,
key, sequence allowance, connection allowance, and elapsed deadline. After v9
adoption and v8 rollback, old v8 and v9 identities still returned their original
receipts. A stale selection generation and conflicting old request were refused
without changing business state.

The local debug fault hook killed its own application process after the original
execution receipt completed its AtomicFile write and before the state commit.
The observer saw both the retained receipt and unresolved pending entry before
restart. Recovery checked the original nonce, bundle, input, version/generation,
raw child and owner records, complete loaded bytes, digest, image identity and
cleanup guards, then committed that original receipt. Its native child identity
and receipt bytes did not change. A subsequent LAN replay returned that receipt.

## Authentication and resource boundaries

The listener binds one actual private IPv4 interface. Requests use one canonical
bounded frame, a mandatory request half-close, a strictly increasing sequence,
and HMAC-SHA256 over a domain-separated header and payload. Authentication and
closed-command validation precede acceptance and execution. The on-device
session retains its original 600-second elapsed deadline, boot identity and
96-connection allowance across application restart.

Actual negative frames covered an invalid MAC, a different session, an old
sequence, trailing bytes, an oversized length and an unreviewed operation.
None obtained acceptance or changed business state. Authorized local debug
operations require Android's DUMP permission. The receipt-commit fault flag is
available only through that local debug operation.

Every native call retained CPU soft/hard limits of 2 seconds, address-space
soft/hard limits of 256 MiB, zero core size and parent-death SIGKILL. The original
3-second native total includes 2.75 seconds of work and a 250 ms cleanup reserve.
All four owner receipts proved child reaping, ECHILD, an empty process group and
cleanup within the original deadline.

The server's 8-second watchdog closes its own connection. The client uses a
10-second whole-connection deadline. These are transport/observer bounds. The
native 3-second limit remains separate and unchanged. Complete response claims
require observing EOF; the dropped connection retains a captured-prefix claim.

## Independent custody

The independent readback finished in 1.721382292 seconds and verified all 420
archive members, 256 complete command streams, 25 client exchanges, 31 actual
socket events and all four native receipts. The original reader
`hepta.hia_program_aarch64_android.validate_final_payload` from source
`3dcb1d00c25c9f68a2007f47b125caca198def26` admitted the actual APK ELF, original
business object and original child record for each call.

Request and response HMACs were independently recomputed on the original client
host. The private session key stayed on that host and is excluded from the
exported archive. The second machine independently read every exported byte and
performed the original ELF and loaded-payload validation.

| Retained artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Original physical report | 116,782 | `ae2366863cc00fa788cdca5a9b4b2c97971fae4fad10f3030ecc74db0954471e` |
| Complete original archive | 2,249,394 | `b44f111db603274218787ef073efb4fbdbce97ff66a21f701b12b3ae97d5ab99` |
| Independent final readback | 5,785 | `767f92f0734a32f3010e52ea8e4876b665cad7d8cf6cd19296e9aa7a39bcdfc3` |
| Independent HMAC readback | 13,343 | `08cb530cff936086539dd8eee0854a943053e92d03dc57f13ac589ca698775ea` |

The two independent JSON reports here are their exact original bytes. The full
original archive remains in private custody with the machine-specific driver
and all raw observations. `QUALIFICATION.json` records the exact source, APK,
business inputs, terminals, bounds and claim scope.

This profile covers a real WLAN TCP connection reset and application process
recovery. The phone radio stayed enabled and the phone was not rebooted.
The earlier 78-case Android native matrix retains its own source and evidence
scope. Linux distribution qualification, iOS device qualification, and the
common x86 Runtime/Hepta installation campaign retain their separate gates.
