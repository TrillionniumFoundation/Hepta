# Source to static ARM64 executable in one HIA call

[The native compiler](native.hepta) ran twice from independently generated
restart kits on a physical arm64-v8a Android API 36 device. In each run
it reproduced its complete executable over three generations and generated
**all 62 programs** in the historical service-source corpus. All 62 images
were invoked. This test covers compilation, process startup and bounded
entry probes. It does not establish an operational MCP service.

The integrated HIA program takes one source and two support objects. Within
one invocation it parses the source, indexes the SSA, emits ARM64 machine
instructions, constructs an ELF64 relocatable object, resolves relocations
and returns a static executable. None of the intermediate products has to
cross the device boundary. Three extra observation modes independently
return the SSA packet, text and ELF object for full-byte comparison.

## Physical results

| Per trial | Count or bytes |
| --- | ---: |
| Android processes after restart | 129 |
| Native calls including controlled exits | 818 |
| Newly generated executables | 81 |
| Original role sources | 62 |
| Role source bytes | 8,209,909 |
| AArch64 role text bytes | 8,861,144 |
| Complete role ELF object bytes | 8,903,408 |
| Complete role executable bytes | 11,206,656 |
| Largest source by bytes | 569,966 |
| Largest role executable by bytes | 720,896 |

The largest source is `agent_response_schema`, with 186 functions and
2,404 blocks. The compiler itself has 60 functions, 793 blocks, 4,048
operations and 233,553 source bytes. Its guarded text is 268,384 bytes.
The 327,680-byte executable SHA-256 is
`cb3d940eb32cac8c45768108b7e923438edb3e4e0e8e31fda464806e1585152f`.

### Timings

Each value is the sum of device monotonic-clock intervals in milliseconds
around the indicated calls, including integer ABI observation. Process
startup, buffer preparation, transport and host verification are excluded.
The corpus row counts only the 62 complete source-to-executable calls.
The intermediate observation modes run separately.

| Work | Trial 1 | Trial 2 |
| --- | ---: | ---: |
| Rebuild the native compiler once from the restart kit | 70.549 | 68.577 |
| Compile all 62 role sources to static executables | 2,365.222 | 2,389.412 |
| Compile the largest role source | 166.160 | 166.091 |
| Compile original selfhost to an ARM64 executable | 137.067 | 136.711 |
| Use that executable to generate flat x86-64 M3 | 1,702.853 | 1,696.170 |
| 96 compiler and Agent requests combined | 11,147.613 | 11,165.843 |
| Run the partitioner over the 62 sources | 812.002 | 812.303 |

### Scope of execution

The 818 invocations include 324 compiler invocations for 81 programs,
96 historical compiler and Agent requests, eight direct frontend probes,
62 partitioner requests, 42 valid division and remainder pairs, 14
successful recursion cases, six arithmetic and depth traps, 18 malformed
or capacity controls and 248 role probes. Outputs are published only
after a successful return and complete byte comparison. Eleven of the
18 compiler refusals altered internal scratch bytes.

The original 126-function, 468,872-byte `selfhost.hepta` compiled to
582,352 bytes of ARM64 text in a 589,824-byte executable. Running that
compiler still generates **Linux x86-64** products. The flat M3 was the
reviewed 628,108 bytes, both on the first call and after process restart.
The previously measured 96 requests matched all input and response hashes
and return codes. They cover profile framing, full M3, the edited compiler,
the three Agent formats, malformed inputs and two frontend paths. Private
[HIA adapters](workload.py) initialize the JSON and dispatch workspace fields
formerly set by their C observer. The original frontend sources also
compile and run independently.

The role probes use four deterministic inputs and a fresh 1 MiB workspace.
[An independent Core evaluator](evaluate.py) computes return values,
returned bytes and expected guards for these inputs. There are 220 returns
and 28 controlled status-86 exits. Seven programs access workspaces outside
this 1 MiB contract. Their first failing offsets span 23,068,752 through
234,881,072 bytes. The affected programs are `mcp_job_bridge_process`,
`mcp_job_bridge_provider`, `mcp_job_bridge_status`,
`mcp_request_audit_archive_query`, `mcp_request_audit_batch`,
`mcp_service_dispatch` and `mcp_service_response`. These isolated probes
never connect to a service, process a real job or perform service actions.
The four probe inputs are deliberately simple and many functions return
a refusal or an internal action selector.

## Origin and restart

[The preceding four tools](../hia_a64_static/README.md) first compile
the integrated compiler on the phone. That compiler emits a distinct
successor with call-depth guards. Only that phone-generated successor
and two frozen support objects, `start.o` and `runtime.o`, enter each
restart kit. The kits are byte-identical. The previous hosted seed ELF,
individual reader, compiler, object writer and linker objects are absent
from the restart directory. The original cold preparation still needs
Clang for support code, the hosted direct emitter for the first tools and
one hosted link for the first linker.

The kit, generations 1–3 and restored product agree exactly. A source edit
changes call-result selection from a register move to addition of zero.
Its first product differs from the second, and edited products 2 and 3
agree. An ordinary-source pass under the edited compiler and another
pass under the resulting compiler restore the initial fixed point.
The restored product then builds the workload tools.

The Linux driver sends inputs, compares independently reconstructed bytes,
and selects approved executables to run. The CPU executing all HIA stages
is on the phone. In the traced second restart, the replay process tree
launched one Python, 60 read-only Git commands and 1,432 adb commands.
The Python audit hook's corresponding spawn counts describe the same adb
launches. No host compiler or external linker ran in the restart tree.
This observation excludes seed preparation, kit creation and unrelated
processes. The host still performs Core admission and uses the repository
encoder for independent byte comparison. The production backend, public
ABI, packaging and release profiles remain unchanged.

## Bounded implementation

[compose.py](compose.py) regenerates the retained HIA source by composing
the reader and code generator from the earlier fixed point, a single-entry
ELF writer and the three-object static linker. The reader emits a bounded
private SSA packet. The packet and compiler tables use disjoint ranges
of one arena. The driver checks extents before reusing either buffer.
The wire is the tag `HIA64BN1`, four little-endian u64 fields for mode,
startup bytes, observer bytes and source bytes, then those three inputs.
Mode 0 returns the executable. Modes 1 through 3 return the packet,
text and object respectively.

* The numbered v8/v9 source profile requires the existing verified
  three-buffer entry. Only unsigned integer and boolean operations in
  [wide.py](wide.py) are admitted. The device parser assumes the host
  has already validated the complete Core semantics.
* Limits are 192 functions, block IDs below 256, 6,200 combined label
  slots, 5,000 fixups, SSA IDs below 2,240, 16,000 packet rows,
  858,112 packet bytes and 786,432 code bytes. Frames reserve 32 KiB
  or 36 KiB plus a frame record. High slots use an extra page address.
  Local branch displacement is computed after the actual argument moves.
* The closed internal calling convention reserves x16 across private
  calls. At most 127 active non-tail calls are permitted below the entry.
  Direct tail self-calls reuse the current frame. Checked unsigned division
  and remainder guard zero divisors. The integer observer checks x18,
  x19–x29, aligned restored SP, buffer canaries, input preservation and
  private RX text readback. Deliberate exits have only the first readback.
  No general ABI equivalence or untrusted machine-code execution is claimed.

## Reproduction

Offline verification reconstructs two original receipts from
[metadata](results.json), [generations](generations.json),
[workloads](workloads.json), [corpus](corpus.json), [probes](probes.json)
and [the second-trial timing delta](second.json). The only differences
are clock readings and hashes of streams containing them. The two
[initial](handoff.json) and [repeated](handoff2.json) kit-build receipts
and the [host trace](trace.json) are checked separately.

```sh
dir=experiments/hia_a64_native
python3 -IB "$dir/audit.py"
python3 -IB "$dir/test_evidence.py"
```

For hardware replay use the clean historical checkout, private authorized
device manifest and separate export described in
[the static-link experiment](../hia_a64_static/README.md). Add this
directory to the export. Use the pinned Linux x86-64 tools and a fresh
private output directory. Keep the kit and manifest private.

```sh
umask 077
work=$(mktemp -d)
dir=experiments/hia_a64_native
python3 -IB experiments/hia_a64_static/prepare.py --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/seed"
for i in 1 2
do
    python3 -IB "$dir/handoff.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --seed "$work/seed" --output "$work/build$i"
done
python3 -IB "$dir/resume.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --kit "$work/build1/kit" --output "$work/trial1"
python3 -IB "$dir/trace_resume.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --kit "$work/build2/kit" --output "$work/trial2"
python3 -IB "$dir/audit.py" --compare "$work/trial1/results.json"
python3 -IB "$dir/audit.py" --compare "$work/trial2/results.json"
```

The following offline check uses a verified kit to reconstruct all 81 new
outputs, every compiler-mode stream and all four-input role probe streams.
It writes the two full retained receipts to a fresh directory.

```sh
python3 -IB "$dir/audit.py" --root "$ROOT" --kit "$work/build1/kit" --recover "$work/receipts"
```
