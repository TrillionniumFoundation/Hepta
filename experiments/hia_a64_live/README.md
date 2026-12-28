# Request-driven HIA audit sessions on Android and Linux

Two physical Android 36 ARM64 runs and a Linux x86-64 run used
the same ten JSON-RPC batches in fresh processes. The caller supplied
a tool catalog, synthetic session scope, test stop flag and request
lines. **The original HIA session owner created the request records.**
No input contained a prepared receipt, server request ID, timestamp
or outcome.

The [earlier persistence test](../hia_a64_rpc/README.md) drove the
write owners through a direct test interface. This experiment removes
that ingress. The original SDK, session and service dispatcher parse
each ordinary `tools/call`. Their request to begin auditing runs the
original `mcp_request_audit_session` begin sequence at phase 100.
The response owner chooses the completion status and requests the
original session completion sequence at phase 200. Those entries
exercise retention, file validation, entropy, publication, actual
clock reads, ticket checks and both namespaces.

[The HIA transport](route.py) supplies a single local slot and
generation, a real process ID and an exclusive directory lock. The
same HIA process holds the ticket across begin and completion. Only
the actor's own private test files are visible to the experiment.
The adapter translates Linux plans to Android system calls and uses
the previous no-replace mapping. The [Linux companion](live_x86.py)
uses the x86 observer with an additional getpid mapping. The two
controllers have no SSH, socket daemon, scheduler, configured
Worker or live credentials. This is a local in-process binding of
the original programs at their continuations. Authentication and
the production daemon's shared-memory transport remain separate.

## What happened on each run

| Tool | Public behavior | Durable observation |
| --- | --- | --- |
| `hia_describe` | Missing section, JSON-RPC error -32602 | Failed with elapsed time |
| `hia_read` | Missing catalog identity, JSON-RPC error -32602 | Failed with elapsed time |
| `hia_artifact` | Valid input shape, changed catalog rejected | Unknown with elapsed time |
| `hia_describe` in a second scope | Controlled stop after durable begin, before processing | Unknown with no elapsed time |
| History, archive and usage for each scope | Six fresh processes independently query the original owners | First scope sees three entries, second sees one |

Each run generated four distinct 256-bit request IDs with the real
system entropy source. The twelve IDs across the three runs are all
different. Each accepted time comes from the realtime clock. Durations
use the monotonic clock. After every process exit the driver reads
the names and SHA-256 digests of every hot and archive JSON file.
This yields 68 file observations per run. The [checker](live_stream.py)
reconstructs every compact JSON receipt, all public responses, and
both owner-specific reports. It checks that the files and user-visible
views agree, including every elapsed value and missing value.

The tool for artifact submission carries the full 24,442 UTF-8 bytes
of `examples/hia_bootstrap/sha256.hepta` from the historical checkout.
The original HIA input validator returns 0. Admission returns the
specific catalog mismatch code 4294967265. The original streaming
SHA-256 program processes the canonical request in three invocations.
Its digest matches an independent calculation over the tool name
and complete arguments. The original output-schema validator accepts
the resulting typed rejection. Both the text and structured views
carry the same request identity and refresh advice. The original
response policy records unknown for this class of operation. It
does not upgrade a catalog refusal to a successful effect.

The second scope submits a manifest request. The process returns
only its private observer state at the controlled stop. It publishes
no protocol reply. No completion, tool dispatch beyond the reservation,
automatic retry or replacement ID occurs. The files survive process
exit and fresh independent readers see the original unknown state.
This checks interruption between durable reservation and processing.
It does not test power loss, forced termination within a filesystem
operation, rollback or cross-store transactionality. No successful
business operation or artifact publication is claimed.

## A retained preliminary failure

Both preliminary runs returned an apparently correct changed-catalog
code and request digest. Their [captured admission traces](pilot.json)
showed the generic parser error 4294967295 and a different error
message. An earlier frame-size substitution also matched digits
inside an address used to write the synthetic context. The last
context bytes went to the wrong location. Address expressions now
use symbolic bases expanded after frame authoring. A guard rejects
ambiguous literal text. The final checks require the exact admission
code, digest phases, output validation and all reply bytes. The pilot
summary retains both original result hashes and complete compressed
observations of the affected calls. The pilots are excluded from
successful totals.

## Build and measurements

The programs come from commit
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4` and two new HIA
controllers. In all, 28 unchanged programs and two controllers
cover 4,691,207 source bytes, 1,177 functions and 83,972 Core
operations. [The Android generation](live_plan.py) starts with
four text inputs, checks three whole native compiler generations
and transfers a further 44 files totaling 9,465,849 bytes. The
phone generates the digest and layout programs and 30 fragments.
The checked static ELF has 5,136,516 fragment bytes and 5,177,344
bytes in total. Its SHA-256 is
`2dfe6e2165b02a71531f1cbda71c50a5e7a1d151653f377126f7397dfa0951d8`.

The [Linux run](linux.json) rebuilds the original M3 and Agent's
identical shim, then the wide and bounded compilers under the
[direct x86 profile](../hia_wide_direct/README.md). Three cyclic
programs use explicit HBR1. The 186-function response-schema owner
uses the wider ordinary profile. All 28 original programs retain
their prior direct product hashes. The x86 observer links 5,407,404
bytes of HIA bodies. The 32 measured sync calls agree with the
HIA owners' reported counts. Every test process in both architectures
reports the entire HIA text before and after invocation.

| Native intervals | First Android | Traced Android | Linux |
| --- | ---: | ---: | ---: |
| All ten requests, ms | 5,973.149 | 5,977.464 | 1,479.358 |
| Artifact submission, ms | 701.894 | 703.496 | 115.957 |
| Interrupted request, ms | 595.201 | 588.071 | 256.692 |

Each native interval includes catalog processing, the HIA controllers
and real filesystem operations. Host loads, storage and observers
differ. Timing excludes process launch and readback. Each Android
suite returned 128,434,394 bytes. [The second host trace](trace.json)
contains one Python launch, 60 Git and 70 ADB calls. Both phone runs
verified device binding before cleanup and removed their own files.
There was no installation or change to an existing application.

## Reproduction

Use the integrated experiment tree. The first two commands need
only retained evidence. A clean historical checkout at the commit
above enables byte-for-byte Android reconstruction. The pinned M3
and Agent and Linux tools from the [x86 comparison](../hia_rpc_x86/README.md)
also enable complete x86 reconstruction. Set a private executable
temporary directory for that check.

```sh
D=experiments/hia_a64_live
python3 -IB "$D/verify_live.py"
python3 -IB "$D/test_live.py"
python3 -IB "$D/verify_live.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native"
```

A new physical run uses the prior authorized device manifest and a
fresh private output outside the checkout. The trace variant requires
Linux strace. A separate Linux output is required for an x86 trial.

```sh
python3 -IB "$D/trace_live.py" --root "$ROOT" --manifest "$MANIFEST" --output "$PHONE"
python3 -IB "$D/verify_live.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --run-linux "$LINUX"
python3 -IB "$D/verify_live.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --compare "$PHONE/results.json" --compare-linux "$LINUX/results.json"
```

The verifier rejoins the compact [first](first.json) and
[second](second.json) results with their [first](first.sessions.json)
and [second](second.sessions.json) observations before checking
original hashes. Session IDs and timings must be fresh. The Linux
and Android responses match byte for byte on the ordinary requests.
Metadata responses must incorporate each run's own IDs and times.

## Full reconstruction and fresh Linux comparison

The integrated verifier binds the ARM64 qualification helper before loading
the historical producer. That producer imports a build module which adds
a second directory containing another qualify.py. In a fresh isolated
interpreter the partition qualifier could previously shadow the ARM64
input checker. The historical producer, its source digest, the original
Linux observer and the two Android streams remain unchanged.

A fresh Linux run used the recovered b348e7a private Agent and compiler
with the original source revision above. Its 39,144-byte report had
SHA-256 `1638cd1aa500d3837da7b7cc3d66146f4269d07ca0c41429b57a451d10cb53b2`.
The verifier reconstructed both retained Android responses and both
Linux responses, checked session independence and passed 433 negative
cases in the separate test driver. No new phone execution is counted here.
Use the --run-linux form above with a fresh directory for a new comparison.
