# Native HIA paged reads and interrupted cursor publication

The [previous local reader](../hia_a64_read/README.md) recognized two
compiled-in references with fixed sizes and returned UTF-8 only.
This [HIA owner](store_owner.py) takes an issued reference, an optional
page size and an optional cursor from normalized tool arguments.
The file identities, sizes and page contents are external to its
program. It handles files up to 1 MiB in the private test namespace.

The same 21 JSON-RPC batches ran in 84 fresh processes across four
runs. Two used a physical ARM64 phone running Android 36. The others
used the identical x86-64 service on AMD Ryzen AI MAX+ 395 and Intel
Core i5-3230M hardware. Each run produced ten completed reads, four
typed refusals and one interrupted request. The six subsequent
queries checked history, archive and usage for two synthetic scopes.

## Cursor handoff and recovery

1. A request for the 72,720-byte HIA history program reads the whole
   file. HIA hashes the canonical arguments and tool name, then the
   file contents in chunks up to 65,535 bytes. It prepares the first
   65,536-byte page. Its next cursor binds the complete reference and
   the next byte offset by the original digest formula.
2. The local owner creates an exclusive private staging file containing
   the eight-byte offset, writes it, syncs it and closes it. The test
   controller stops the process at this continuation, before rename.
   The public stream is empty. Both audit stores retain an unknown
   reservation with no completion time. The staged file remains.
3. A new process requesting the second page gets `E_HIA_CURSOR`.
   The staged file has no public authority. A fresh explicit request
   for the first page finds the staged file, checks ownership, type,
   mode, link count, identity, size and offset, then atomically
   renames it and syncs the parent directory. The old audit record
   stays unknown. The new invocation records its own success.
4. The previously refused second-page request now succeeds unchanged.
   Another explicit request for page one yields the identical public
   payload. It leaves the same four live cursor names and bytes after
   the other paging cases. The [oracle](store_cases.py) reconstructs
   the private files and public payloads after every process.

The replay uses ordinary calls through the SDK, session, dispatcher,
input diagnostic and admission, followed by the local HIA file owner.
The original schema and response programs handle returned values
and select the final audit state. At each exit the driver reads every
receipt name and file digest from both audit stores and all payload,
staging and cursor names and digests. Each run covers 420 audit and
186 payload or cursor observations. The checker rebuilds the complete
native streams, including program text, timings, state and JSON-RPC
bytes. The sixty generated audit identities must all be distinct.

## Other cases

| Input or condition | Required observation |
| --- | --- |
| Text with a four-byte scalar starting at offset 511 | The 512-byte request returns 511 bytes. The next page preserves all scalars. |
| Binary with ASCII on page one and invalid UTF-8 later | Both pages use Base64. The file ends at 65,537 bytes. |
| 18,000 control bytes | Escaping the structured and text views exceeds the 230,000-byte budget. Two 9,000-byte pages retain all bytes. |
| Empty file | Empty UTF-8 content and no next cursor |
| Cross-file cursor | Offset 65,536 is in range. Recomputing the reference-bound digest causes rejection. |
| Missing registration or changed bytes | Identity or corruption error with no content |

The source-assisted checker also calls the historical
`HIAAgentService._hia_read` with fixture bytes and an in-memory
SQLite cursor table. Twelve checks agree, including first and final
pages, replay and two cursor refusals. This reference run substitutes
file loading. The observed service processes do their own real file IO.

An [additional replay](replay.json) ran the portable Linux driver on
the AMD host after a fresh rebuild. This independently exercises the
new-result comparison. Its 21 processes are outside the four-run totals.
The replay SHA-256 is
`6bcf146bfee4fe988bd0e41d97a768f9831048797b4d63c75d2568b50f9c63de`.

[The preliminary pair](pilot.json) used only 768 binary bytes. The
cross-file request correctly failed, but the offset exceeded the
second file size, so it never rehashed the binding. The trace checker
rejected that evidence on Android and Linux. The final fixture makes
this offset valid and the checker requires all three digest cycles.
The pilot retains the Android stream identity and cleanup flag and
the affected Linux header. Both pilots used the final service ELFs
and are excluded from successful totals.

## Generation and measurements

The clean historical input is
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. The 28 unchanged
HIA programs, two routers and local owner cover 4,864,299 source
bytes, 1,218 functions and 87,284 Core operations. Android starts
from four text inputs, reproduces three native compiler generations
and receives 62 further files totaling 14,768,044 bytes. The device
builds the linker, checksum and 31 program fragments. The resulting
5,373,952-byte static ELF hashes to
`b59dddd4ff5c929252be3bfc76681b208382ebf36ccc6bbe55d9c161f9849562`.
Both complete Android streams were 250,577,612 bytes. The [host
trace](trace.json) records one Python launch, 60 Git and 71 ADB calls.

The Linux direct HIA chain links 5,585,308 bytes of code into a
C observer. The [second CPU driver](ivy_runner.py) accepts only the
pinned bundle and a service with SHA-256
`72cb2f1dbe1b50cfb672eec05fb421a28e03e26c899e8198df383132f6d9084a`.
It checks the complete text before and after every invocation.

| Native intervals, ms | Android | Android traced | AMD | Intel |
| --- | ---: | ---: | ---: | ---: |
| All 21 invocations | 14,241.740 | 14,229.203 | 4,623.126 | 5,673.836 |
| Recover and publish | 896.037 | 907.555 | 238.258 | 353.079 |
| Read remaining source | 706.973 | 700.298 | 259.170 | 272.281 |
| Time in 130 sync calls | Unmeasured | Unmeasured | 2,169.135 | 95.964 |

The intervals include catalog processing and filesystem work.
They exclude startup and observer readback. Synchronization, host
load and storage costs differ. These single trials do not support
a CPU speed ranking. The Intel trial adds hardware coverage within
x86-64. The qualified instruction sets are ARM64 and x86-64.

## Limits

The private test namespace registers independent synthetic IDs and
URIs by complete reference. The program accepts only the registered
filename shape and opens regular private files. The tests have one
actor and no concurrent writers. The native cursor store uses files
in place of the original SQLite database. Requests and expected
cursors are precomputed from the reference formula. No real server
references, personal data or user applications are involved.
This does not verify external Worker transport, authentication,
arbitrary paths, the full 64 MiB service limit, power loss, a
partially written staging file, or atomic commits across namespaces.
The injected exit occurs after a complete staging write and sync.
The device runs install no application and verify cleanup.

## Reproduction

Use the integrated experiment tree. The first two checks run offline
and cover all four results and 2,742 mutations. The source-assisted
check requires the clean historical checkout, an executable private
temporary directory and the same pinned M3 and Agent as the
[Linux comparison](../hia_rpc_x86/README.md). It rebuilds the two
Android streams, both Linux streams and the second CPU bundle.

```sh
D=experiments/hia_a64_store
python3 -IB "$D/verify_store.py"
python3 -IB "$D/test_store.py"
python3 -IB "$D/verify_store.py" --compare-ivy "$D/replay.json"
python3 -IB "$D/verify_store.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native"
```

For independent trials use fresh private output paths outside the
checkout. The authorized Android device manifest and Linux strace
are needed for a new traced run. The second CPU command uses a
copy of the exact compressed bundle in a private working directory.

```sh
python3 -IB "$D/trace_store.py" --root "$ROOT" --manifest "$MANIFEST" --output "$PHONE"
python3 -IB "$D/store_x86.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --output "$LINUX"
python3 -IB "$D/verify_store.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --compare "$PHONE/results.json" --compare-linux "$LINUX/results.json"
python3 -IB "$D/ivy_pack.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --target "$BUNDLE"
python3 -IB "$D/ivy_runner.py" --source "$BUNDLE" --output "$IVY"
python3 -IB "$D/verify_store.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --compare-ivy "$IVY"
```
