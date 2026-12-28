# Nonempty HIA service calls on Android ARM64

One fresh ARM64 process consumes a batch of 16 JSON-RPC lines, emits
15 ordered replies and records 176 calls to the service components.
The silent initialized notification accounts for the difference.
Two fixture owners see different histories, archive pages and usage
totals. A third process restores the original result. Each run uses
[the Android source bootstrap](../hia_a64_awk/README.md).

## What runs on the phone

The first transfer contains the four retained plain-text inputs.
System awk and shell start the HIA compiler on Android 36 arm64-v8a.
The phone verifies three whole native self-generations before the
second upload. Generation 3 receives only HIA source frames. It emits
a prefix generator and 12 independent bodies. The generated HIA
utility assembles the service entry, resolves branch labels and writes
the 8,192-byte ELF prefix on the phone. The shell concatenates those
bytes with the compiled bodies and zero padding. The expected digest
is checked before execution.

| Component | Size |
| --- | ---: |
| 12 HIA sources together | 2,088,030 bytes |
| Functions and Core operations | 479 and 37,162 |
| AArch64 service bodies | 2,316,916 bytes |
| Complete static ELF | 2,359,296 bytes |
| Original JSON tool catalog | 451,950 bytes |
| Second upload including shell and case frames | 4,927,317 bytes |
| Observations returned for the service suite | 38,500,712 bytes |

The service ELF has SHA-256
`a7b5a770e2bb0c19d4a32ec2f0b84730fcabf15d750d1c2daa5d2bf1686a934c`.
No ELF, object, prebuilt native fragment or response is uploaded. Host
Python authors the control and prefix HIA, computes the private call
table from independently encoded lengths, checks Core and builds a
byte comparison reference. It supplies the expected sizes, program
layout and digests. The code-generating and linking steps run on the
phone. This is a qualification fixture with a precomputed layout.

### Original components and test boundaries

The historical sources and public catalog are pinned to
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. Ten complete HIA
programs run unchanged. They cover stream framing, SDK request
decoding, session, dispatch, response, reply, canonicalization,
service JSON decoding, catalog serialization and live history.

[controller.py](controller.py) supplies two additional HIA programs.
One handles memory ingress, partial writes, completion and the call
sequence. It admits only the three local metadata tools. In place of
the production scheduler it hands the parsed request directly to the
original dispatcher. It returns zero on a worker-bound tool and emits
no buffered response. No planned service syscall runs here. The other
program replaces the archive query's file-facing entry with a loop
over four synthetic, preloaded metadata records. It compares the
entire assembly from function 1 onward with the original archive
source before use. The 58 remaining functions include the original
selection, usage and page rendering logic.

The fixture opens no network connection, performs no live credential
validation, writes no audit archive and dispatches no worker. The
metadata record states are synthetic. Session negotiation, page
decisions, canonicalization, dispatch, error recovery, short-write
continuation and draining occur in the HIA programs. These results
cover the in-memory slice of service behavior. Production audit
retention, filesystem watches, process scheduling, SSH, cancellation
and external tool behavior remain separate work.

### How the result is checked

* [service_layout.py](service_layout.py) creates a closed set of
  targets. Each physical role invocation checks all three lengths
  and offsets against a 384 MiB plus 4 KiB lazy arena, then checks
  non-overlap for every pair of nonempty slices. A process accepts
  one batch so that the next owner starts with fresh memory. ABI
  sentinels, input integrity and outer buffer canaries are checked
  across the call. Loaded HIA bytes are read in full from the private
  executable mapping before and after each invocation of the service.
* [service_reference.py](service_reference.py) evaluates each
  Core-checked program as bounded Python basic blocks on a separate
  arena. Every reply byte and trace word must match. This reference
  shares the HIA application source with the native path.
  [semantics.py](semantics.py) adds independent JSON, identifier,
  session phase, record, cursor, total, error and ordering assertions.
* Discovery lists all 15 tool names. The two full owners see three
  and one records respectively. The first owner's history spans two
  pages. An archive query limits its first page to one result. Usage
  counts reflect one active, one complete and one failed observation
  for the first owner and only a failed observation for the second.
  Invalid limits, foreign cursors, an unknown tool and an extra
  argument are refused. A valid history and ping follow the errors.
  Six responses per batch are forced through a 127-byte first write.
* Separate processes test the refused worker path, a length mismatch,
  a short report buffer and a restored first-owner request. A bad ELF
  extent is also refused. The boot image and generated utility are
  each challenged with an incorrect expected digest before the full
  run. The two challenges return 91 and 92 without publishing data.
* Each run binds to one existing authorized Android transport, boot
  and build. After measuring, the driver rechecks the binding, removes
  only its private files and requires successful directory removal.
  It installs no package and changes no device configuration.

## Physical observations

| Interval | [First trial](first.json) | [Traced trial](second.json) |
| --- | ---: | ---: |
| System awk cold start and three native generations, wall seconds | 26.662 | 26.313 |
| Service upload, controls, execution and return, wall seconds | 5.264 | 6.805 |
| Compilation of the 12 service bodies, sum of native ms | 578.824 | 596.337 |
| First owner, native ms | 578.283 | 577.864 |
| Other owner, native ms | 576.043 | 581.768 |
| First owner restored in a fresh process, native ms | 582.151 | 581.603 |

Native intervals use the device's monotonic clock around the linked
program. They include catalog parsing, service dispatch and response
construction in memory. They exclude loader startup, ADB transport
and the outer code and canary checks. The tables describe individual
observations, with no claim about sustained network throughput.
The [second system trace](trace.json) records the host launch sequence
of one Python process, 60 Git commands and 55 ADB commands. The
drivers use an existing explicit device manifest and read-only Git
inputs. The host never launches a native compiler or linker.

For the first owner the comparison interpreter charges 243,579,200
HIA operations and block terminators. The historical program makes
catalog serialization and canonicalization the largest consumers.
The receipt field `reference_blocks` counts the operations plus one
terminator per basic block evaluated, grouped by role.

## Reproduction

From the integrated repository, use the same historical checkout and
ADB manifest as the [cold qualification](../hia_a64_cold/README.md).
Set `ROOT` to its absolute read-only Git path. Use a separate output
directory that does not exist yet. Verification of retained evidence
and the first set of negative tests do not require the phone.

```sh
D=experiments/hia_a64_service
python3 -IB "$D/verify_service.py"
python3 -IB "$D/test_evidence.py"
python3 -IB "$D/verify_service.py" --root "$ROOT"
python3 -IB "$D/test_reference.py" --root "$ROOT"
```

The root-assisted checks rebuild both boot and service transcripts
byte for byte from the pinned programs, expected results and measured
clock values. The negative suite also mutates individual returned
bytes, owner IDs, states, records, JSON replies, bounds and call-table
layout. Results support local replay verification against pinned
versions. Remote attestation falls outside this qualification.

To repeat on the previously bound physical device, supply the same
authorized `MANIFEST` to the isolated driver. Only its ADB and device
entries are used. The second command rechecks the new observation.

```sh
python3 -IB "$D/trace_service.py" --root "$ROOT" --manifest "$MANIFEST" --output "$OUT"
python3 -IB "$D/verify_service.py" --root "$ROOT" --compare "$OUT/results.json"
```

The traced form also needs Linux strace. The equivalent untraced
entry is `run_service.py`. Keep device binding data and temporary
directories private. The checked-in records contain no device serial,
physical directory name, user payload, process dump or binary.
