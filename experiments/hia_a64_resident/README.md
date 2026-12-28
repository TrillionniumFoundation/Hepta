# ARM64 compiler generations with on-device file handoffs

One upload supplies a freshly interpreted HIA compiler, a generated
Android shell driver and 126 data files. In a **single noninteractive
Android shell invocation** the phone creates, checks and launches 93
new native images. It also uses earlier HIA results to construct later
inputs for the selfhost compiler, Agent tools and scalar object writer.
There are no intermediate executable uploads or host decisions during
the chain.

The physical arm64-v8a API 36 device uses a fresh private directory per
trial. The [cold compiler](../hia_a64_cold/README.md) emits its own
entry code and observer directly. The initial 327,680-byte ELF is the
only native image uploaded. The first three replacements reproduce it
exactly, with SHA-256
4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f.
A source change establishes the separate edited fixed point before the
two-pass return to the original. All files selected for execution are
checked against precomputed, independently verified hashes. The Linux
driver keeps its reference executable bytes off the wire.

## Execution and coverage

| Per successful chain | Count |
| --- | ---: |
| Uploaded files including the driver and seed | 128 |
| Uploaded file bytes | 23,776,307 |
| Native programs including the seed | 94 |
| Native process launches | 212 |
| HIA calls including guarded exits | 689 |
| Timed returns | 655 |
| Expected status-86 exits | 34 |
| Request batches using previous response slices | 8 |
| Slices of actual response data used for later requests | 86 |
| Bytes reused across requests, including repeated use | 10,081,703 |
| Complete binary response stream bytes | 116,638,174 |

[The scheduler](plan.py) checks each program against the retained
cold-start profile and generates a closed list of dependencies.
[The Android script generator](flow.py) assigns numeric file names.
It takes the complete executable out of each observed result using
its known position, verifies the file and sets it executable only
after acceptance. For a request with a dependency, it joins static
protocol bytes with the exact slices of earlier responses and checks
the resulting request hash. Source text never appears in shell code.
The shell accepts three fixed modes. The two negative controls run
before the full chain in the same private directory.

* An incorrect expected seed digest exits with status 91 before
  starting HIA.
* An incorrect first-child digest exits with status 92 after one seed
  call and before the child has execution permission. The full chain
  generates that child afresh.
* The full invocation consumes only local files. Its stdin is closed
  on the Linux driver side. The returned binary stream includes each
  loaded HIA body, timed ABI observation, complete result and final
  body readback. Guard cases carry only the first body readback.

The chain exercises 93 complete source-to-executable calls. The earlier
cold trial measured three additional intermediate modes per image.
This trial uses mode 0 directly for each producer and includes all 596
remaining calls. They cover 96 original compiler and Agent requests,
eight isolated frontend probes, 62 call-graph partitions, 62 arithmetic
and depth cases, 20 refusals, 248 original role probes, 28 sparse
workspace probes and 72 scalar tool requests.

Examples of local dependencies include profile-framed compiler input,
four compiled components and their length records, three Agent
formats, frontend-produced HIA passed to compilation, binary output
passed back to dispatch, scalar lowering packets and machine-text
fragments passed to the ELF writer. The phone verifies the digest of
each assembled request against the prior observed wire before running
the next tool. After the shell exits, the host reconstructs the same
requests independently from the returned data, reruns all original
compiler and scalar checks and validates each HIA result.

These tests use bounded, Core-verified HIA sources. The historical
126-function selfhost compiler runs as ARM64 and still emits Linux
x86-64 products. The 62 role programs take isolated test inputs. No
action selector is followed, no service is contacted, and no application
is installed. The host still interprets the initial compiler from source
in Python and prepares the test schedule. The device uses standard shell
utilities for file extraction, checksums and process control. Production
toolchain routes and system configuration are unchanged.

## Retained measurements

The [first receipt](first.json) and [traced receipt](second.json) share
all fixed fields. All 178 returning process-stream digests differed with
their clock values. The [Linux process trace](trace.json) recorded one
Python, 60 read-only Git commands and 49 adb invocations, including one
push followed by the two expected failures and one full noninteractive
execution. Other adb commands bind the device, check files and manage
the private directory. This trace covers the replay's Linux exec calls.
It excludes an existing adb server, commands inside Android and unrelated
processes. Temporary trace data and device identities were discarded.

| Interval in milliseconds | First | Traced |
| --- | ---: | ---: |
| Host interpreted seed call | 611.110 | 587.508 |
| Android generation 1 | 65.588 | 64.392 |
| Android generation 2 | 64.287 | 64.981 |
| Android generation 3 | 64.578 | 65.983 |
| All 62 roles to static ARM64 ELF | 2,424.069 | 2,438.821 |
| Flat x86-64 M3 from the ARM64 selfhost | 1,689.828 | 1,704.584 |
| 96 compiler and Agent calls | 11,110.398 | 10,513.364 |
| Call-graph partitioner over all 62 sources | 390.717 | 764.864 |
| All 655 timed calls in the successful chain | 15,335.831 | 15,121.065 |
| Complete device session including controls and cleanup | 35,606.395 | 36,571.973 |

Rows overlap. Per-call values use Android monotonic-clock intervals
with ABI checks. The host seed interval includes the Python basic-block
translation. The last row is host wall time around staging, device
binding, the single upload, controls, execution, stream capture, file
checks and cleanup. It excludes host schedule generation and post-run
verification. Device scheduling varied noticeably, especially on the
partitioner. These are functional trials.

An [additional hardware replay](untraced.json) between these two
trials completed the same workload. Its external trace postprocessor
rejected the process classification because the adb invocation path
was a symlink to the pinned executable. Its output checks and elapsed
times are retained separately, without a successful external trace.
[The corrected classifier](trace_resident.py) resolves the actual path
before matching each invocation. The complete traced trial above was a
fresh run after this correction.

## Reproduction

Use the separate experiment export and historical Git checkout from
[the cold bootstrap](../hia_a64_cold/README.md). Include this directory
in the export. Receipt-only verification checks all three observations,
the accepted external trace, the exact source digests and the schedule.
The negative suite covers 34 invalid receipt and dependency cases.

~~~sh
dir=experiments/hia_a64_resident
python3 -IB "$dir/verify_resident.py"
python3 -IB "$dir/test_resident.py"
~~~

With the pinned historical checkout the offline verifier rebuilds the
interpreted seed, all 94 image identities, the script, complete upload
manifest, response slice schedule and the full response bytes of 531
calls per trial. It checks the remaining 96 compiler and Agent calls
and 62 partition calls against the earlier returned digests. The live
driver verifies all 689 actual returns and guarded exits. Temporary
binary streams are discarded after validation.

~~~sh
python3 -IB "$dir/verify_resident.py" --root "$ROOT"
~~~

Use an authorized, uniquely bound physical Android API 36 device with the
same pinned Linux tool profile, shell v2 and private adb/device manifest.
Use new output paths outside the checkout. The traced run requires Linux
strace. Replay never changes existing apps or system settings.

~~~sh
umask 077
work=$(mktemp -d)
python3 -IB "$dir/run_resident.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/first"
python3 -IB "$dir/trace_resident.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/traced"
python3 -IB "$dir/verify_resident.py" --root "$ROOT" --compare "$work/traced/results.json"
~~~
