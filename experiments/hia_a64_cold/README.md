# Android ARM64 cold bootstrap from HIA source

Two independent runs on a physical arm64-v8a Android API 36 phone
reproduced the complete compiler executable over three generations.
Each run starts with [cold.hepta](cold.hepta) and needs **no start.o,
runtime.o, earlier compiler binary, Clang or host linker**. HIA now
emits both the program and its freestanding Linux arm64 caller.
A Linux Python interpreter still executes the first HIA pass. The
successors run as native Android processes.

## Origin of the executable

The checked 224,876-byte HIA unit has 59 functions, 552 blocks and 4,054
operations. The [bootstrap interpreter](interpreter.py) translates its
verified numbered operations into bounded Python basic blocks. It uses
fixed operators and integer identifiers with no input-provided Python
expressions. This interpreter handles the retained compiler vocabulary.
Its first invocation runs 22,651,017 HIA operations and terminators, with
the same HIA source as data. Only after it returns the static ELF does
the driver compare all bytes with a separate reference implementation.

[The authoring code](cold.py) composes the reader and guarded compiler
of the [earlier integrated tool](../hia_a64_native/README.md) with a
static entry, ELF headers, an assembler and local branch fixups.
[The caller source](observer.py) describes register operands, labels and
operations. Each statement becomes four 16-bit fields in the HIA source.
HIA selects instruction encodings, resolves actual branch distances and
writes the caller directly. No assembled caller or relocatable input is
included in a request. [The reference](layout.py) uses the same logical
caller description with independent operand checks and encoding. The
repository ARM64 emitter supplies the comparison program body. Only the
actual HIA results are selected for execution.

The input consists of the tag HIA64CF1 followed by a little-endian u64
mode, two zero u64 fields, a u64 source byte count and that exact source.
The old object-length fields must both be zero. Mode 0 returns a complete
executable. Modes 1, 2 and 3 return the SSA packet, AArch64 text and
single-entry ELF64 object independently. Each of 93 successors was
built in all four modes. The driver verifies the complete object against
the observed text and the entire executable against the reference.

| Compiler artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Source | 224,876 | ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6 |
| SSA packet | 303,952 | e7909750bad8669be9a18034a2ca556b4018fd956930cf56fd722d915cae1cec |
| HIA machine text | 272,408 | 168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5 |
| Caller | 2,696 | 03cc418ed025855ea944f6d660257dd24f626efe7f0018c3858ca839b82166d6 |
| Entire static ELF | 327,680 | 4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f |

The ELF entry is 0x4000f0. HIA text begins at 0x402000. Load segments
are 64 KiB aligned with a separate writable zero region at 0x500000 and a
non-executable stack. A one-line edit to call-result lowering replaces
a register move with addition of zero. The first edited executable
differs from the second. Edited generations 2 and 3 coincide at
0ac381ee4c8b88c216c28915679f1cc871e97929b9e106f9133b4fa7c04eb774.
Compiling the original twice restores the exact initial ELF.

## Hardware observations

Each run executed all 94 images in 144 processes. The 968 calls comprise
934 returns and 34 intentional guarded exits. The earlier program bodies,
packets and objects match across 73 ordinary programs. Their enclosing
static executables use the new HIA-generated caller.

| Per trial | Calls | Checks |
| --- | ---: | --- |
| Native compiler | 372 | 93 successors times four modes |
| Original compiler and Agent | 96 | Same requests, return codes and output hashes |
| Two frontends | 8 | Fresh workspace probes |
| Call-graph partitioner | 62 | 8,209,909 source bytes and 200,888 output bytes |
| Arithmetic and depth | 62 | 42 division and remainder pairs, 14 recursion returns, six traps |
| Compiler refusal | 20 | 18 malformed inputs and two short buffers |
| Original role entries | 248 | 220 returns and 28 bounds guards |
| Large-workspace role entries | 28 | All returned with 4,980,736 accessible bytes checked |
| Scalar packet, lowering, encoding and object tools | 72 | Complete responses including 11 ELF objects |

The 62 role sources produced 8,861,144 bytes of AArch64 text and
11,337,728 bytes of static executables. Each role was called on four
bounded inputs. A 3,064-byte alternative caller emitted by HIA reproduces
the [sparse 256 MiB experiment](../hia_a64_arena/README.md) on seven
programs. The same four inputs now return with identical HIA text. These
are initial state transitions. No action selector was forwarded to a
service or executed. Nine of the 20 compiler refusals changed output
scratch bytes. No refused output was published. The 868 scalar reference
cases ran in the Core evaluator here. Execution of those scalar objects
on the phone was covered separately by the
[static linking trial](../hia_a64_static/README.md).

The original 126-function selfhost compiler ran as AArch64 and continued
producing **Linux x86-64** outputs. The 628,108-byte flat M3 matched
b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
on both the first invocation and restart.

| Measured operation in milliseconds | Trial 1 | Trial 2 |
| --- | ---: | ---: |
| Host interpreted compiler invocation | 610.158 | 602.436 |
| Android generation 1 | 64.401 | 64.247 |
| Android generation 2 | 64.237 | 65.093 |
| Android generation 3 | 59.456 | 65.284 |
| All 62 role sources to static ELF | 2,373.131 | 2,378.199 |
| Largest role source | 167.100 | 167.363 |
| Original selfhost to ARM64 ELF | 137.078 | 140.873 |
| ARM64 selfhost to flat x86-64 M3 | 1,687.508 | 1,688.114 |
| 96 original compiler and Agent calls | 11,135.995 | 11,103.280 |
| 62 partitioner calls | 827.719 | 815.208 |

The host interval covers the interpreter call including Python block
translation. Other rows sum device monotonic-clock intervals around HIA
calls with integer ABI observation. Timings exclude process launch, file
transfers, setup and host verification. Rows overlap. Source-to-ELF times
exclude the three additional observation passes.

## Boundaries

The Linux driver verifies Core, prepares requests, transports each
generated file across adb and compares outputs. It uses historical
source and receipt hashes for custody. The [second run trace](trace.json)
recorded the Linux replay tree from its first Python launch, including
the initial bootstrap. It observed one Python, 60 read-only Git and
1,597 adb executions. The Python audit hook's spawn count describes
the same adb invocations. The temporary replay manifest contained only
the bound device and adb entries. This is an executable-launch trace.
It does not record file reads, an existing adb server, unrelated
processes or commands executed on the phone.

The private verified numbered v8/v9 profile, three-buffer entry, internal
calling convention and capacity limits are inherited from the earlier
integrated compiler. The device reader assumes prior full Core admission.
The caller limits CPU and stack, checks x18, x19–x29, SP, canaries and
input preservation, verifies the private RX range in /proc/self/maps
and returns the loaded HIA text before and after the calls. Controlled
status-86 exits carry only the first readback. Each device session
rechecked the bound transport and removed its own private directory.
The experiment leaves the production backend, public ABI, system
configuration and application installation unchanged.

## Reproduction

[The verifier](audit.py) reconstructs the first receipt from
[metadata](results.json), [generation](generations.json),
[workload](workloads.json), [role compilation](corpus.json),
[probe](probes.json) and [extended](extended.json) groups. The
[second receipt delta](second.json) contains only changed clock fields
and the corresponding response-stream hashes. Both complete receipts
and the timing-independent digest are pinned. The negative tests
exercise 35 independent substitutions and malformed observations.

~~~sh
dir=experiments/hia_a64_cold
python3 -IB "$dir/audit.py"
python3 -IB "$dir/test_evidence.py"
~~~

For source replay set ROOT to a clean, separate Git checkout of
c462f377d6c8da77b61e2f1ede73a70ddd1b59a4. Run from the separate
experiment export with hepta/hia_v9_aarch64.py and directories
hia_native_partition, hia_v9_arm64, hia_compiler_android, hia_a64_self,
hia_a64_static, hia_a64_native, hia_a64_arena and hia_a64_cold under
experiments. The verifier rebuilds all 94 images and checks complete
response streams for 810 invocations per trial. The remaining 96 compiler
and Agent calls and 62 partition requests are checked by retained output
digests and return values. The source tests also exercise all four
interpreter modes, malformed requests, observer operands and both caller
variants.

~~~sh
umask 077
work=$(mktemp -d)
python3 -IB "$dir/audit.py" --root "$ROOT" --recover "$work/receipts"
python3 -IB "$dir/test_evidence.py" --root "$ROOT"
~~~

For a new physical run use the same authorized Linux and Android profile,
pinned adb, shell v2, private device manifest and a fresh output directory.
Keep the manifest private. The traced replay requires Linux strace.
A live comparison checks stable fields and fresh timings on this profile.

~~~sh
python3 -IB "$dir/run_cold.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/trial1"
python3 -IB "$dir/trace_cold.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/trial2"
python3 -IB "$dir/audit.py" --root "$ROOT" --compare "$work/trial1/results.json"
python3 -IB "$dir/audit.py" --root "$ROOT" --compare "$work/trial2/results.json"
~~~
