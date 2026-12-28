# 64 MiB reads with overlapping scans and restartable cursor publication

The [earlier store](../hia_a64_store/README.md) retained an entire
file in memory and served up to 1 MiB. The [HIA streaming owner](bulk_owner.py)
now processes up to 67,108,864 bytes. It reads chunks of at most
65,535 bytes, carries UTF-8 decoder state across them and runs
the original incremental SHA-256 program. It copies only the selected
page for use after validation. The service still reserves its existing
384 MiB virtual arena. The owner does not allocate a 64 MiB file copy.

This experiment used three physical platforms. Android 36 ARM64 and
Linux x86-64 ran the complete local JSON-RPC and audit path. On a
Mac with Apple M5, a separate Mach-O program ran four of the same
ARM64 bodies from the normalized-arguments child continuation. It
called the HIA JSON decoder, file owner, streaming checksum and output
schema programs. The Mac checks exclude the SDK, dispatcher and audit
stores. The Apple command-line tools linked the HIA bodies without
changing them. No project setup, signing identity or device installation
was required. This Mac result does not establish iPhone execution.

## What the file and cursor tests prove

Each run constructs its files inside a fresh private test directory.
Its input unit consists of 65,533 bytes of the historical HIA history
program and the three-byte UTF-8 character 中. The character crosses
the first read boundary. Large files repeat the unit to exercise
specific sizes. Each platform processed 85,065,728 source bytes in
1,305 nonempty read and SHA update pairs per run.

| Test | Observed effect |
| --- | --- |
| Interrupted cursor writer | A 4 MiB scan stages the first offset and syncs the file. The process exits before rename, leaving no public reply. |
| Read during interruption | The uncommitted cursor is refused. The staged bytes are unchanged. |
| Two concurrent publishers | Both scan the same file. One verifies and publishes the stage left by the stopped process. The other publishes an identical cursor. Both return the same first page. |
| Continuation | The previously refused request now returns page two with a new offset. |
| Binary classification | An invalid final byte of a 128 KiB file selects Base64 even for the valid first page. |
| Tail corruption | A change at the final byte of a 1 MiB file prevents disclosure of the first page. |
| Limit plus one | 67,108,865 bytes are refused before any payload read or cursor write. |
| Exact limit | 1,025 reads and hash updates cover all 67,108,864 bytes before release of 65,536 bytes. |

On Android and Linux there are also six independent follow-up processes
per run. They read history, archive and usage from the two private
actor scopes. Per run, the original HIA owners leave five completed,
three failed and one unknown entry. The interruption remains unknown.
No automatic business retry or repair of that receipt occurs. Both
namespaces are checked against the full public responses and original
records, with 192 receipt and 126 payload, gate and cursor observations.
The two concurrent processes have a single joint checkpoint after both
exit. Their execution records remain separately verifiable.

## Concurrency and retained failures

The first Linux debug launch targeted a single actor directory. The
existing audit lock refused a second owner at stage 204. The
[retained diagnostic](pilot.json) records this limitation. The final
fixture gives each actor a separate private audit directory. Both
actors open the same private parent directory for content and cursors.
Only registered filenames are constructed from validated components.
The service checks the directory UID and mode before using its file
descriptor. This covers two actors sharing the same payload and
publication state. Concurrent users of the same audit directory remain
outside this result.

The [reader](bulk_owner.py) checks and opens a private lock file before
publishing. Its exclusive lock protects stage inspection or creation,
renaming the cursor and synchronizing the directory. The kernel closes
the lock descriptor on controlled exit. The next process acquires
the lock before inspecting a leftover stage. Native monotonic readings
mark scan start, lock request, successful acquisition and the point
after directory sync and before release. The checker requires overlapping
scan intervals, disjoint measured critical sections and exactly one
confirmed recovery. This does not establish that either writer waited
for an extended period, or that simultaneous writes to the immutable
payload are supported.

The first Android pilot ended during the large-file request. Its
observer imposed a 20-second CPU limit on itself. The captured shell
diagnostic matches `Killed` and cleanup was confirmed. The [long-file
observer](bulk_layout.py) sets a dedicated 180-second CPU budget
for this private executable. The earlier service, compiler generations,
system settings, stack and memory restrictions and all issued HIA
program bytes remain unchanged. Both successful exact-limit requests
exceeded 20 seconds elapsed. The original failed histories contribute
no passes.

## Measurements

| Native interval, ms | Android 1 | Android 2 | Linux | M5 1 | M5 2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 64 MiB request | 69,843.742 | 56,757.310 | 9,886.921 | 31,122.025 | 22,431.488 |
| Overlapping scans | 4,220.654 | 4,079.121 | 584.385 | 1,899.113 | 1,406.643 |

The complete Android and Linux intervals include catalog, audit and
filesystem operations. The Mac intervals begin at a child continuation
and use the [Darwin ABI adapter](darwin.c). All exclude process launch
and readback. Different work and platforms preclude a direct CPU speed
ranking. The two Mac invocations linked identical 1,042,200-byte
Mach-O executables with 996,832 bytes of HIA text. The on-disk
SHA-256 was
`4415b70dfef7d8f5efcf34494c9aaa90036f153f8f746e068ea983dd48f503a0`.
The adapter checks that generated object code avoids the Darwin
platform register and returns the actual resident text before and after
each operation. Its C layer translates the bounded HIA system-call
requests and stat layout. HIA determines paging, digests and writes.

The two phone runs start from the previous four bootstrap text files
and produce three native compiler generations each. The phone then
receives 51 inputs totaling 11,992,913 bytes and constructs the layout
and checksum programs and all 31 fragments. These cover 4,900,494
source bytes, 1,227 functions and 87,925 Core operations. The static
ELF hashes to
`6d3295f9275b5f0ab0f4d2327aac1d54688f28e0a9583a779168b341f211ca95`.
Each complete run produced 187,932,795 bytes. The [host trace](trace.json)
accounts for one Python, 60 Git and 85 ADB launches. Both phone runs
verified binding and cleanup. The Linux x86-64 companion rebuilds the
existing direct HIA chain, checks identical Core and links 5,628,701
bytes of HIA bodies. Across all platforms the experiment covers
63 process launches, with 45 complete local service invocations
and 18 Mac child invocations.

The comparison still assumes one private owner for each audit
directory. Cursor interruption is a controlled exit between a complete
staging write and rename. Power failure, partial-file recovery,
external authentication, live Worker transport, concurrent artifact
replacement and atomic cross-store transactions remain separate.

## Reproduction

The integrated experiment tree supports offline verification and
2,090 negative checks. Source-assisted reconstruction uses historical
checkout `c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`, a private
executable temporary directory and the [previous M3 and Agent
pins](../hia_rpc_x86/README.md). It rebuilds all Android and Linux
observation streams, the ARM64 bundle and both Mac streams.

```sh
D=experiments/hia_a64_bulk
python3 -IB "$D/verify_bulk.py"
python3 -IB "$D/test_bulk.py"
python3 -IB "$D/verify_bulk.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native"
```

For a fresh comparison, use independent private outputs outside the
checkout. The authorized bound device manifest is required for Android.
The Mac needs the command-line developer tools. Copy the pinned packet,
`darwin_run.py` and `darwin.c` to the Mac for its command. Return the
small JSON observation to the build host for verification.

```sh
python3 -IB "$D/trace_bulk.py" --root "$ROOT" --manifest "$MANIFEST" --output "$PHONE"
python3 -IB "$D/bulk_x86.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --output "$LINUX"
python3 -IB "$D/darwin_pack.py" --root "$ROOT" --output "$PACKET"
python3 -IB "$D/darwin_run.py" --source "$PACKET" --output "$MAC"
python3 -IB "$D/verify_bulk.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --compare "$PHONE/results.json" --compare-linux "$LINUX/results.json" --compare-mac "$MAC"
```
