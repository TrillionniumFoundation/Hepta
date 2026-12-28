# Building the HIA compiler and Agent on Android arm64

The full 126-function HIA compiler ran on a physical Android arm64-v8a
device at API 36. It compiled its own original 468,872-byte source into
the same 628,108 bytes as the reviewed Linux x86-64 M3. It also produced
a compiler object, a standalone compiler, the four Agent components and
the [partitioner](../hia_native_partition/README.md). HIA running on the
phone handled the command selectors, JSON and v2 frontends, record
framing and final ELF packing.

**Android arm64 is the execution host. Linux x86-64 is the generated
target.** The resulting compiler and Agent executed on a separate Linux
x86-64 host. The compiler has no AArch64 output backend here. Producing
a successor that can run on the phone remains open.

## What ran

Two full trials each built and linked six fresh tools, started 13
temporary Android processes, made 96 calls and repeated the builds
afterward. Both trials used the same physical device. The two complete
receipts differ only in per-call clock measurements and digests of
streams containing those clock measurements.

| Unmodified HIA source | Core | Functions | A64 text bytes | CALL26 sites |
| --- | ---: | ---: | ---: | ---: |
| selfhost | v9 | 126 | 822,612 | 1,948 |
| assembly_v2_frontend | v9 | 21 | 174,460 | 133 |
| core_json_frontend | v8 | 40 | 306,692 | 464 |
| agent_stdio_dispatch | v8 | 7 | 57,364 | 117 |
| agent_rebuild | v8 | 3 | 48,500 | 30 |
| agent_stdio_packer | v8 | 4 | 50,456 | 223 |

The producer uses the [explicit v9 path](../hia_v9_arm64/README.md) for
the compiler and assembly frontend and checks that the existing ordinary
path still refuses both. The other four use the ordinary Linux AArch64
v8 profile in freestanding processes on Android's Linux kernel. Each
tool exposes the existing borrowed `f0` with a 1 MiB limit per buffer.
The JSON frontend retains two ordinary public scalar wrappers.
Clang compiles the C observer and startup assembly only. The direct HIA
backend emits all six HIA objects. The independent relocation checker
reconstructs 2,915 call sites and checks all 1,460,084 text bytes, using
each public symbol in turn as an address anchor.

The Linux host controls process sequencing, pushes exact input files,
checks returned data, and uses those data for the next stage. No
precompiled x86-64 Agent, compiler or planner is supplied to the phone.
The observer uses bounded freestanding system calls and a byte fill
routine. Each process returns its entire linked HIA text from a private
readable, executable, nonwritable mapping before and after calls. The
observer checks input preservation, guard bytes around all three ranges,
stack alignment and restoration, x18 and x19 through x29. Each run
rechecks the tool and device pins and removes only its own temporary
device files and directory. This is a shell-process test. It makes no
Android package installation or production routing change.

## Cross-checks per trial

1. The native framer selects executable source profiles. Android HIA
   compilation reproduces all six reviewed compiler, framer, packer and
   Agent digests in [pins.py](pins.py). The Agent profiles are three
   distinct 1,030,627-byte Linux executables. Their names describe their
   output modes.
2. The host inspector verifies all seven executable headers and the
   compiler ET_REL. Its only export is `f0`. It has a 78-byte entry
   wrapper, a nonexecuting stack note and no external references. Its
   entire text equals the flat compiler. Only digest-approved images run.
3. The host's reviewed selfhost child checks all 55 Android compiler
   calls, including the 37 malformed sources and two short buffers.
   The matching executables check all applicable compiler, framing and
   packing calls. Together these cover 70 requests. The two short-buffer
   calls use the flat child because the CLI fixes the capacities.
4. Both the ordinary and edited first-generation flat compilers came
   from the phone. The host executes each twice to reach generation
   three. The ordinary chain stays identical. A 64-to-80-byte source
   edit gives a distinct first product and then two matching successors.
   All six hashes match the [reviewed M3 run](../hia_m3_agent/c462f37.json).
5. The [native rebuild](../hia_agent_rebuild/rebuild.sh) starts from
   the phone-produced exec Agent and reconstructs the Agent three times.
   All ten artifacts per generation match the phone outputs byte for byte,
   including the four component records. Capabilities also match.
6. The generated planner passes the 62 real source records, eight
   additional graphs and eight refusals on x86-64. Its original v1 source,
   a 43,176-byte v2 spelling and 118,084-byte canonical Core JSON all
   produce the same 64,014-byte executable on the phone. The host Agent
   passes 20 CLI checks covering all six commands, including five exact
   negative diagnostics.

There were 38 content results, eight dispatch values and 50 expected
refusals per trial. In five refusal cases the writable output buffer
changed internally. The malformed record and four JSON controls returned
no payload. The consumer must check the return value before publishing
any bytes. The ordinary compiler's negative cases left the output
preimage unchanged.

## Device timings

These are monotonic-clock observations in milliseconds around native
calls, including the integer ABI observer. They exclude process startup,
transport, buffer setup and host checks.

| Call | Trial 1 | Trial 2 |
| --- | ---: | ---: |
| Compiler producing itself | 1,402.660 | 1,371.036 |
| Same compilation in a fresh process with workspace filled with 0xa5 | 1,409.773 | 1,390.773 |
| Compiler producing ET_REL | 1,410.610 | 1,393.193 |
| Planner Core JSON to assembly | 180.958 | 180.563 |
| Planner v2 expansion | 18.188 | 18.930 |
| Compiling the JSON frontend's planner output | 137.228 | 137.205 |
| Compiling the v2 frontend's planner output | 136.668 | 136.571 |
| Packing the exec Agent | 37.570 | 38.673 |
| Sum of all 96 observed calls | 9,286.416 | 9,196.272 |

Two initial checks were corrected during development. The complete
planner JSON fits the existing workspace, so the capacity control now
supplies only 128 bytes to the frontend. The Agent's rejection path
writes a structured diagnostic on stderr. The verifier now requires the
exact bytes, exit code 2 and empty stdout on those five cases.

## Verification and replay

From the repository root, run the offline controls. The optional
`--reconstruct` argument takes a fresh file path for the complete
second receipt. The [differences](second.json) and the [first
receipt](results.json) reconstruct the original second file exactly.

```sh
dir=experiments/hia_compiler_android
python3 -IB "$dir/audit.py"
python3 -IB "$dir/test_evidence.py"
python3 -IB "$dir/repeat.py"
```

For physical replay use a clean [c462f37](https://github.com/TrillionniumFoundation/Hepta/commit/c462f377d6c8da77b61e2f1ede73a70ddd1b59a4)
checkout as `ROOT`. Use an independent export of the same revision
with `hepta/hia_v9_aarch64.py` and the experiment directories
`hia_native_partition`, `hia_v9_arm64` and `hia_compiler_android`
added for the actual driver. Run from that export on Linux x86-64 with
a private, pre-observed tool and physical-device manifest accepted by
`tools/qualify_hia_android_arm64_scalar.py`. The fresh directory must
allow executable files and be outside the clean checkout.

```sh
dir=experiments/hia_compiler_android
python3 -IB "$dir/audit.py" --root "$ROOT"
python3 -IB "$dir/run.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$FRESH"
python3 -IB "$dir/repeat.py" --compare "$FRESH/results.json"
```

The comparison requires identical tool hashes, API level, code,
artifacts, request contents, call order and results. Receipts omit
private device IDs, paths, binary payloads and tool manifests. Offline
verification checks the retained observations. Physical observation
requires running the device procedure.
