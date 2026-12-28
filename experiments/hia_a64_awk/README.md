# Source-only Android ARM64 bootstrap with system awk

The phone starts from **four plain-text files** totaling 240,519 bytes.
It translates the verified HIA compiler locally, interprets that compiler
on its own source, constructs a native observation request and recompiles
itself three times. The first ELF and all three successors are identical.
Only after generation 3 has returned does the driver transfer the
[resident test suite](../hia_a64_resident/README.md). The phone moves
its own generation 3 into that suite and uses it to build and run all
93 further products. Neither upload contains an ELF file.

## Cold inputs and output

| First transfer | Bytes | Purpose |
| --- | ---: | --- |
| [cold.hepta](../hia_a64_cold/cold.hepta) | 224,876 | HIA reader, ARM64 compiler, assembler, ELF writer and observer |
| [lower.awk](lower.awk) | 7,850 | Lower retained numbered HIA to checked awk basic blocks |
| [machine.awk](machine.awk) | 4,213 | Integer arithmetic and bounded three-buffer runtime |
| [seed.sh](seed.sh) | 3,580 | Run and verify all four native images |

These files use the phone's existing shell, awk and file utilities.
The cold directory contains no support object, earlier compiler binary,
DEX, external C compiler or linker. Each native image has 327,680 bytes
and SHA-256 4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f.
The HIA text occupies 272,408 bytes. Its SHA-256 is
168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5.

The local translator validates numbered identifiers and emits only
fixed operators and numeric operands. It resolves block parameters,
passes parallel edge arguments and prevents re-entry into an active
function. The generated program takes 428,358 bytes of awk source.
The shell verifies its SHA-256 before use. The runtime holds each
unsigned 64-bit value in two exact 32-bit components. Multiplication
uses 16-bit limbs to avoid floating-point rounding. Checked shifts,
little-endian loads and stores, input protection and fill bounds use
the same three-buffer contract. The first interpretation evaluates
22,651,017 HIA operations and terminators under a 50,000,000-step limit.

The HIA program chooses the AArch64 instructions and resolves branch
fixups for both the user body and the freestanding entry. The shell and
awk runtime never supply a machine-code template. The shell builds the
224,940-byte observation wire locally. Each native call returns a full
ELF bracketed by the loaded HIA text and an ABI result record. Before
running each successor the shell checks both text readbacks, the complete
executable digest and direct byte equality with the first ELF. The host
then checks all 2,617,583 response bytes, including the three native
clock intervals, and compares the complete product with the repository
reference before transmitting any further test workloads.

The cold path is limited to the retained, Core-verified HIA compiler
vocabulary. Its call graph is acyclic. This small awk implementation is
a source bootstrap for that fixed profile. General Core validation,
workload preparation, independent byte comparison and adb orchestration
remain on Linux. The live route rejects attempts to execute the previous
Python bootstrap interpreter. Use the reviewed sources only.

## Workload coverage

The second transfer is a 127-file, 23,448,627-byte suite of test data
and a shell driver. The executable used to seed this suite already
exists on the phone. All driver and input hashes are checked. The
original one-invocation workload reproduces its separate edited fixed
point, rolls back and compiles all 62 service-role programs. Each trial
includes 212 suite processes with 689 HIA invocations. Of these, 655
returned and 34 exited through expected guards. Eight request batches
use 86 local slices from previous responses, amounting to 10,081,703
reused bytes. The [full schedule](../hia_a64_resident/README.md) covers
the compiler, Agent, partitioner, arithmetic, recursion, initial role
entry probes, sparse workspaces and scalar object tools.

The original 126-function selfhost compiler executes as ARM64 and keeps
its Linux x86-64 output target. The flat M3 product is 628,108 bytes.
The role probes stop at initial state selections. No service action
is forwarded. The experiment creates a temporary private directory,
rechecks the same transport, boot and build, and removes its files.
It leaves existing applications, system settings and production ABI
selection unchanged.

## Physical evidence and timing

Both post-fix observations used physical arm64-v8a Android API 36 and
system awk version 20240728. [Trial 1](first.json) and
[trial 2](second.json) have the same semantic digest
62cbc6b8a369e0b8dcbd655d45a302aa472cececfdf5a769a020147537cb62bc.
The [Linux exec trace](trace.json) for the second run shows a source
upload, invocation of seed.sh, the workload upload, two expected
digest refusals and the complete suite invocation in order. It observed
one Python, 60 read-only Git and 75 adb launches. This trace covers the
Linux replay process tree. It excludes file reads, unrelated processes,
an existing adb server and processes inside Android.

| Interval in milliseconds | Trial 1 | Trial 2 |
| --- | ---: | ---: |
| Source boot through generation 3 | 27,548.187 | 27,395.799 |
| Native generation 1 call | 66.041 | 65.090 |
| Native generation 2 call | 67.475 | 65.865 |
| Native generation 3 call | 64.757 | 66.258 |
| Workload session | 36,934.227 | 38,515.282 |
| All 655 timed workload calls | 15,767.010 | 15,851.204 |
| 62 role compiles | 2,445.144 | 2,436.414 |
| 96 compiler and Agent calls | 11,089.443 | 11,182.326 |
| Original selfhost to flat x86-64 M3 | 1,686.702 | 1,700.716 |
| Partition all 62 role sources | 821.243 | 811.192 |

The first interval is host wall time for the single seed.sh invocation,
including device-side source translation, controls, three native generations
and the returned stream. Workload session time includes upload, local
handoff, controls, execution and file checks. Preparation, final host
verification and cleanup are outside both. Other rows are overlapping
sums of Android monotonic-clock intervals around the HIA calls with
ABI checks. This is a functional qualification on the bound hardware.

[An earlier pilot](pilot.json) completed the real workload. Additional
unaligned-store tests then exposed a runtime error. For an unaligned
64-bit write the final partial word had preserved its old suffix using
the number of remaining bytes instead of the number of replaced bytes.
The runtime now preserves the untouched suffix. The pilot is retained
separately and excluded from the two post-fix trials. The startup script
checks all eight possible starting offsets and verifies every neighbouring
byte on each run. It also checks a full-width product and a 63-bit shift.
An unknown opcode, exhausted interpreter budget and invalid compiler
mode must fail. The two resident digest controls reject the wrong seed
and wrong successor independently before executing either rejected image.

## Verification

Use the experiment export described in
[the earlier cold start](../hia_a64_cold/README.md) with both
hia_a64_resident and hia_a64_awk added. The retained receipts require
no device to verify. The awk arithmetic and exact-output suite uses a
byte-oriented local awk implementation in the C locale. It was tested
with mawk 1.3.4. It exercises 480 arithmetic and memory cases and 15
refusals, and compares all four compiler output modes with the original
phone results. The local test never launches the emitted binary.

~~~sh
dir=experiments/hia_a64_awk
python3 -IB "$dir/verify_awk.py"
python3 -IB "$dir/test_evidence.py"
python3 -IB "$dir/test_machine.py"
~~~

With the original clean historical Git checkout, rebuild the three
complete generation streams, all 94 workload images, both upload
manifests and 531 full suite responses per trial. The remaining 96
compiler and Agent calls and 62 partition calls use historical output
digests. Live qualification verifies the complete received data.

~~~sh
python3 -IB "$dir/verify_awk.py" --root "$ROOT"
~~~

For a new run use the pinned Linux profile and the private manifest
of the authorized, uniquely bound physical device. The traced replay
requires Linux strace. Keep the manifest private and outputs separate
from the checkout. No Android SDK build tools, APK installer or signer are used.

~~~sh
umask 077
work=$(mktemp -d)
python3 -IB "$dir/run_awk.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/first"
python3 -IB "$dir/trace_awk.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/traced"
python3 -IB "$dir/verify_awk.py" --root "$ROOT" --compare "$work/traced/results.json"
~~~

The isolated cold interface runs as sh seed.sh inside the private
Android directory containing exactly the four inputs above. Its binary
stdout is the step report and the three observed streams. The device
driver supplies that directory, validates the outputs and removes only
its declared files. Use the driver for repeatable hardware qualification.
