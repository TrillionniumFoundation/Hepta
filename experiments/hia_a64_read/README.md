# Successful HIA service reads with durable audit on two architectures

The same four ordinary `tools/call` requests and six follow-up queries
ran in fresh processes on physical Android 36 ARM64 twice and Linux
x86-64 once. The [earlier session experiment](../hia_a64_live/README.md)
covered rejection and interrupted reservation. Here three reads per run
completed and one failed after a real single-byte change on disk.

| Process | Scope | File state | Public result | Persisted state |
| --- | --- | --- | --- | --- |
| 1 | A | Original `bytesum.hepta` | 1,116 source bytes | completed |
| 2 | B | Original `sha256.hepta` | 24,442 source bytes | completed |
| 3 | A | One byte changed in the first file, length unchanged | `E_HIA_ARTIFACT_CORRUPT` without source bytes | failed |
| 4 | A | First file restored | Same reply as process 1 | completed |
| 5–7 | A | Both originals | History, archive, usage show A's three events | unchanged |
| 8–10 | B | Both originals | Same queries show only B's event | unchanged |

The requests in processes 1, 3 and 4 are identical. The hash of the
canonical arguments and tool name determines the public request key.
Every new invocation gets its own native audit record with a fresh
random ID. Different identifiers in the two stores would fail the
check. The twelve audit IDs across the runs must all differ.

## Scope and checks

* The original SDK, service session, dispatcher, schema diagnostic,
  canonicalizer and admission run before the file read. Admission
  returns the 337-byte normalized request. The original output schema
  checks each result before dispatch resumes. The original response
  owner chooses audit completion. The two HIA routers drive both
  original audit namespaces using the same private session mechanism
  as the previous experiment. No request supplies a completed record.
* A [new HIA owner](read_owner.py) serves the child continuation
  in process. It accepts two predeclared artifact references. Each
  file has a fixed private name and mode 0400. It checks UID, type,
  mode, link count and expected size. It reads to EOF, checks the
  descriptor and filename identity again and closes the descriptor.
  The original HIA streaming SHA-256 runs separately over the request
  and all actual file bytes. A content mismatch produces a typed
  rejection before any source text is included in a reply.
* The [independent checker](read_stream.py) verifies the complete
  text and structured replies against the expected contract, pinned
  source lengths, source digests and public request key. Every native
  process returns the HIA text before and after execution. After
  each exit, the driver observes both active file digests and every
  hot and archive receipt name and digest. Each run includes 20
  asset and 68 receipt observations. Fresh metadata queries must
  agree with every recorded ID, state, timestamp and duration.
* This is an isolated local backend for two single-page ASCII source
  files, using synthetic session scopes. It has no remote Worker,
  authenticated transport, dynamic catalog, arbitrary paths, shared
  production storage or pagination. Restoring a private test file
  demonstrates recovery on the next read. It does not test rollback,
  sudden power loss or transactionality across stores. No application
  was installed. Both Android runs verified device binding and cleanup.
* An initial Linux debug run failed immediately after the native
  UID query. Its return value went to ordinary owner dispatch. The
  [router](read_route.py) now marks a pending IO continuation and
  resumes the local owner with the syscall result. The checker
  requires a complete trace through two digest cycles, file access,
  output validation and both audit transitions on every read. The
  preliminary failure contributes no successful observations.

## Build and timing

The historical input commit is
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. The 28 unchanged
programs, two HIA routers and local reader comprise 4,817,754
source bytes, 1,203 functions and 86,421 Core operations.
The Android driver transfers four bootstrap texts, checks three
device compiler generations and sends 48 suite inputs totaling
9,598,515 bytes. Android builds the layout and checksum tools,
31 fragments, and a 5,308,416-byte static ELF with SHA-256
`7c629ed5b74acffa8430ebaf847dd25d5bdcd926eb730657a369e658f795a430`.
It rejects a wrong seed, changed child, invalid fragment size and
invalid digest. The [Linux build](read_x86.py) uses the previous
pinned direct HIA chain for the identical Core. Its C observer links
5,536,817 bytes of HIA bodies. The host ABI adapters differ.

| Native intervals, ms | First Android | Traced Android | Linux |
| --- | ---: | ---: | ---: |
| All ten processes | 6,005.043 | 6,002.273 | 11,533.379 |
| Second, longer file | 700.009 | 697.502 | 1,967.801 |
| Content mismatch | 601.762 | 597.577 | 2,669.362 |
| First file restored | 604.961 | 610.775 | 1,915.334 |

The intervals include catalog processing and synchronous filesystem
operations. They exclude startup and observer readback. The Linux
observer recorded 8,314.074 ms inside 36 sync calls, so this run
cannot isolate CPU or compiler speed. The two Android suite streams
contain 131,681,821 bytes each. The [host trace](trace.json) counted one Python
process, 60 Git and 70 ADB calls. The [negative checks](test_read.py)
reject 564 alterations, including simultaneous changes to both views
of the same reply with recomputed result digests.

## Reproduction

Use the integrated experiment tree. The first two commands need
only retained evidence. A clean historical checkout at the commit
above enables byte-for-byte Android reconstruction. The pinned M3
and Agent and Linux tools from the [x86 comparison](../hia_rpc_x86/README.md)
also enable complete x86 reconstruction. Set a private executable
temporary directory for that check.

```sh
D=experiments/hia_a64_read
python3 -IB "$D/verify_read.py"
python3 -IB "$D/test_read.py"
python3 -IB "$D/verify_read.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native"
```

A new physical run uses the prior authorized device manifest and a
fresh private output outside the checkout. The trace variant requires
Linux strace. A separate Linux output is required for an x86 trial.

```sh
python3 -IB "$D/trace_read.py" --root "$ROOT" --manifest "$MANIFEST" --output "$PHONE"
python3 -IB "$D/read_x86.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --output "$LINUX"
python3 -IB "$D/verify_read.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --compare "$PHONE/results.json" --compare-linux "$LINUX/results.json"
```

The verifier rejoins the compact [first](first.json) and
[second](second.json) results with their [first](first.sessions.json)
and [second](second.sessions.json) observations before checking
original hashes. Session IDs and timings must be fresh. The Linux
and Android responses match byte for byte on the ordinary requests.
Metadata responses must incorporate each run's own IDs and times.
