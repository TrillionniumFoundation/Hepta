# Standalone HIA compiler and scalar tools on physical Android ARM64

A phone produced a compiler that takes a raw numbered `.hepta` source
on standard input and writes a standalone ARM64 ELF on standard output.
Three native generations and a fourth invocation without diagnostic
arguments reproduced the initial file. The restored compiler built all
62 historical service sources and the original HIA compiler. The latter
produced Linux x86-64 executables **on Android**. On Linux these tools
regenerated all 74 ARM64 builds and repeated the planner workload.
The [two](first.json) [trials](second.json) each completed the round trip.

## How the compiler starts

The four text inputs total 237,203 bytes. They are
[cli.hepta](cli.hepta), [machine.awk](machine.awk),
[lower.awk](../hia_a64_awk/lower.awk) and [boot.sh](boot.sh) under
the name `seed.sh`. The existing Android shell, awk and standard file
utilities run the first stage. The program interprets 19,769,062
HIA operations and terminators. HIA selects the machine instructions,
resolves local branches, and emits a static ELF containing its own entry.
No previous executable, support object, assembler, external linker or
compiler is needed on Android. The new bootstrap also omits the earlier
observation request wrapper.

The resulting executable is 327,680 bytes. The 272,888-byte HIA body
is identical across all generations. SHA-256 of the entire compiler is
`eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f`.
A one-line HIA edit changes the register-transfer instruction after
calls. Its first product differs from its second, and the second and
third agree. Compiling the ordinary input under that changed compiler
then recompiling once under its successor restores the original file.

The [authoring and comparison code](cli.py) retains the bounded
[numbered assembly profile](../hia_a64_native/README.md#bounded-implementation)
and reuses its reader, emitter, checked calling convention and ELF layout.
In a pilot, the ARM64 tool booted but the original x86-64 selfhost rejected
both output profiles of its source. Five basic blocks carried more than
the supported 16 arguments. The new version reads four immutable packet
fields after validating the operand list. This reduces the maximum from
18 to 16 without expanding the original compiler limits. The
[source-assisted verifier](verify_cli.py) regenerates the pilot and
requires both refusals. The two recorded trials use the corrected source.

## Raw executable interface

Within the private working directory, after `seed.sh` succeeds, an
additional self-compile uses ordinary redirection.

```sh
./stage3 < cli.hepta > fresh
cmp stage3 fresh
```

A returning program receives the original three disjoint buffers.
The executable reads through EOF, including a one-byte overrun probe,
with a 1 MiB input bound. By default the output and scratch capacities
are each 1 MiB. A successful return value is the number of output bytes.
`--cursor=N` selects a different existing convention with exactly N
output bytes of capacity and one u64 of scratch. In this mode success
requires a zero return code and a cursor at most N. Plain execution
produces only the returned payload and leaves stderr empty on the
successful trials. The optional leading `--audit` writes the entire
private RX text, a 24-byte return, nanosecond and buffer-status record,
then the complete text again to stderr. A premature oversized input
has only the first observation. The mapping, integer ABI, input and
guard checks also run in plain mode.

The application must implement the selected convention. Exit 69
rejects invalid options, 74 rejects excessive input and 75 rejects
the HIA status or an out-of-capacity result. All 26 planned refusals
produced empty standard output. Ten of the 17 HIA refusals changed
private output scratch. No bytes from that scratch could be used as a
successful product. The echo tool accepted zero through exactly
1,048,576 bytes in four cases and refused 1,048,577.

This is an explicit development interface for already-verified subjects.
Its parser enforces structural limits. Full Core verification and
instruction comparison remain on the build host. The standalone
programs retain the private register, stack, CPU and Linux mapping
assumptions of the cold profile. Use only admitted inputs and check
both the exit status and expected file identity before starting a
generated program. No installed compiler, Worker or release policy changes.

## Workload and cross-architecture checks

Every [scheduled request](tasks.json) identifies the label, producing
program, input length and digest, cursor capacity, process status, HIA
return value, output length and digest, and the flag for a separate plain
rerun. A zero return field for a process rejected before HIA runs is a
placeholder. The [subject inventory](subjects.json) records source length
and digest, Core digest, text length and digest, and ELF length and digest.

| Per successful trial | Observations |
| --- | ---: |
| Cold native compiler calls | 3 audited and 1 plain |
| Main Android requests | 234 including 26 expected refusals |
| Separate plain Android reruns with exact comparisons | 145 |
| Verified ARM64 builds | 74 including edited and restored builds |
| ARM64 ELF output bytes over those builds | 14,221,312 |
| Historical service source bytes in 62 programs | 8,209,909 |
| ARM64 service text bytes | 8,861,144 |
| Complete ELF bytes for the services | 11,337,728 |
| Partition outputs compared across CPUs | 62 totaling 200,888 bytes |
| Separate Linux process comparisons | 153 |

The four original HIA scalar owners run as independent executables.
The packet producer consumes verified Core JSON. Its binary response
feeds the lowering tool directly. The object owner consumes actual
lowering results or the concatenated payloads of 31 native instruction
calls spanning all ten encoding commands. The phone constructs all
eleven scalar ELF objects totaling 10,088 bytes. The 72 scalar requests
include eight refusal cases. The build host compares every byte with
the repository encoder and checks the 868 reference cases in the
Core interpreter. The generated scalar objects and the 62 service
images receive construction checks here. For separate earlier execution
measurements see [static linking](../hia_a64_static/README.md) and
[service invocation](../hia_a64_bulk/README.md).

After a complete Android run and verified cleanup the driver exports
eleven data files under `products/` with mode 0400. They include the
ARM64 compiler, original selfhost, planner, echo, four scalar tools and
three Linux executables. The [Linux replay](cross_cli.py) first checks
the independently supplied M3 and re-creates all three Linux products
from source before running any phone-produced image in its temporary
directory. The x86-64 M3 reproduces itself, the planner, the
ARM64-targeting compiler and the flat M3. The latter digest agrees with
the [earlier cross-compiler](../hia_compiler_android/README.md).

The x86-64 ARM64-targeting compiler has SHA-256
`b661331ed7a02d0f725d6b2b44f3e08c82cbd86112234a862ca0b6299bc8ceb6`.
It and the independently checked edited variant reproduce all 74
Android ELF products. The [first](cross1.json) and [second](cross2.json)
Linux results also pin the eight malformed-source refusals and all
62 planner calls. Regenerated ARM64 ELFs are compared on Linux and
stay off the Android transfer path.

| Milliseconds | Android 1 | Android 2 |
| --- | ---: | ---: |
| Source boot including the four native compiler calls | 22,458.164 | 22,572.278 |
| Three audited native self-compiles | 175.978 | 175.004 |
| All 62 direct service builds | 2,178.707 | 2,187.164 |
| Planner over the 62 service inputs | 867.985 | 859.411 |
| Original compiler emitting x86-64 M3 executable | 1,689.969 | 1,584.278 |
| Original compiler emitting x86-64 ARM64-targeting compiler | 771.792 | 775.036 |
| All 72 scalar requests | 33.078 | 36.408 |
| Complete second-stage suite | 43,168.076 | 43,301.519 |

Boot and suite rows are host wall-clock intervals for these stages.
The other rows sum inner Android monotonic-clock intervals including
integer ABI observation. Plain reruns are outside those sums. The
[host trace](trace.json) of trial 2 covers one Python, 60 read-only
Git and 77 ADB launches. Linux cross-execution runs separately after
the cold trial. Each verification reconstructs the 2,948,143-byte cold
stream and the 83,105,185-byte workload stream when given source and M3.

## Reproduction

From the integrated experiment tree run offline validation, 3,978
receipt and schedule mutation checks, and local awk interpretation.
The local test compares the complete ELF without starting it.

```sh
D=experiments/hia_a64_cli
python3 -IB "$D/verify_cli.py"
python3 -IB "$D/test_cli.py"
python3 -IB "$D/test_boot.py"
```

The full replay uses the clean historical Git tree
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`, a Linux x86-64 host,
the [reviewed M3 executable](../hia_compiler_android/pins.py) as
`$M3`, and an executable private temporary directory. Keep the driver
export separate from the checkout. The first two commands below rebuild
source files and verify both complete streams without an attached device.
The last three run a new hardware trial with the private authorized ADB
manifest. Outputs must be fresh and outside the checkout.

```sh
umask 077
work=$(mktemp -d)
python3 -IB "$D/cli_seed.py" --root "$ROOT" --output "$work/source"
python3 -IB "$D/verify_cli.py" --root "$ROOT" --compiler "$M3"
python3 -IB "$D/trace_cli.py" --root "$ROOT" --manifest "$MANIFEST" --output "$work/phone"
python3 -IB "$D/cross_cli.py" --root "$ROOT" --compiler "$M3" --trial "$work/phone" --output "$work/linux"
python3 -IB "$D/verify_cli.py" --root "$ROOT" --compiler "$M3" --compare "$work/phone/results.json" --compare-cross "$work/linux/cross.json"
```

The Android replay checks the device, transport and boot binding again
before removing its own files. No app or system setting changes. The
[separate Apple check](apple_status.py) found the iPhoneOS 27.3 SDK
and [two paired CoreDevice records](apple.json). Neither was connected
or had developer disk image services available. First-launch status
returned 69. The read-only check reports aggregate counts only. This
experiment makes no iPhone execution claim.
