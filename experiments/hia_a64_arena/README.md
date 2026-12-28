# Large workspace probes on Android ARM64

Seven programs from [the 62-source native compilation](../hia_a64_native/README.md)
accessed workspace offsets beyond 1 MiB on their initial call. Two trials
on physical arm64-v8a Android API 36 reproduced **all 28 earlier bounds
guards**, then returned normally on **all 28 matching probes** using a
sparse 256 MiB workspace. Input bytes and generated HIA text were identical
in the paired cases. Each trial compared 4,980,736 bytes of workspace
readback, covering every byte made accessible to the seven programs.

| Original program | First failed workspace offset | Accessible KiB per call | Returned u32 |
| --- | ---: | ---: | ---: |
| mcp_job_bridge_process | 33,554,432 | 128 | 6 |
| mcp_job_bridge_provider | 234,881,072 | 128 | 4 |
| mcp_job_bridge_status | 234,881,072 | 128 | 4 |
| mcp_request_audit_archive_query | 23,068,752 | 448 | 1 |
| mcp_request_audit_batch | 23,068,768 | 128 | 2 |
| mcp_service_dispatch | 50,331,736 | 128 | 0 |
| mcp_service_response | 100,663,296 | 128 | 5 |

These are initial state transitions. The four probes per program use
the earlier empty, JSON, request and binary inputs with fresh zeroed
workspace. Each program returned the same action code on all four inputs.
No returned action was forwarded to a service or executed. Full protocol
progression, service integration and real job completion require separate
tests. The output sample is the first `returned_u32` bytes of the output
buffer. The workspace capture includes every accessible byte, independently
of the action code.

## What changed

The original three-file kit generated the same seven ELF images again.
A second pass replaced the freestanding observer input object and compiled
the same source bytes. Each pair matched in SSA packet, AArch64 machine
text and complete program object. Their static executable files differ
because the observer, its relocations and the surrounding segment layout
changed. The HIA compiler, source programs, calling convention and default
1 MiB negative controls are unchanged.

[The additional observer](arena.c) reserves a fresh anonymous private
mapping for each invocation. All 256 MiB are initially inaccessible, as
are the two 64 KiB guard regions outside the workspace. Only the sorted
64 KiB regions containing a predicted read or write become readable and
writable. No workspace region is executable. The largest case enables
448 KiB. The observer checks initial zeroes, calls the program, sends
the action value, output prefix and complete enabled regions, then unmaps
the reservation. Regions are selected independently by the
[verified-Core evaluator](sparse.py), which tracks touches in 64-byte
units. Its predicted access region list is part of the request to the
observer, outside the HIA program input.

The retained `area` value in the records is the outer protocol field,
which remains 1 MiB. In the extended observer `room` is the actual
workspace length passed to HIA. The ordinary observer still uses `area`.
In extended returns the stream length field `rc` includes the eight-byte
action value, output prefix and enabled workspace bytes. The actual
action value is stored as `records[program][index].value`. The ordinary
negative controls exit with status 86 before a return row can be produced.

## Scope and tooling

Per trial there were 39 Android processes, 56 compiler-mode calls, 28
ordinary guard cases and 28 sparse returns. Every process checked the
loaded HIA text before calls. All returning processes also checked it
afterward. The original integer ABI, read-only input, canary and private
RX checks are retained. Both sessions confirmed removal of their private
files and rechecked the bound hardware transport.

Preparing the additional support object uses a pinned Clang invocation.
Two independent preparations produced identical 7,392-byte objects. Both
device runs used the HIA compiler and static linker previously built on
the phone. The [external process trace](trace.json) for trial 2 observed
one Python, 60 read-only Git and 442 adb executions. The trace excludes
the separate preparation. There is no application installation, service
connection, public backend change or modification of existing device data.

## Reproduction

Offline checks use the predecessor receipts, the [original trial](results.json)
and the [second timing delta](second.json). They verify that each original
trap stream matches its earlier evidence byte for byte.

```sh
dir=experiments/hia_a64_arena
python3 -IB "$dir/audit.py"
python3 -IB "$dir/test_evidence.py"
```

For physical verification use the pinned checkout, private manifest,
restart kits and separate working export from the
[native experiment](../hia_a64_native/README.md). Include this directory
in the export. The example uses the two independently built kit directories
under `$work`.

```sh
umask 077
dir=experiments/hia_a64_arena
for i in 1 2
do
    python3 -IB "$dir/prepare_arena.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/support$i"
done
cmp "$work/support1/arena.o" "$work/support2/arena.o"
python3 -IB "$dir/arena.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --kit "$work/build1/kit" --support "$work/support1" --output "$work/arena1"
python3 -IB "$dir/trace_arena.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --kit "$work/build2/kit" --support "$work/support2" --output "$work/arena2"
python3 -IB "$dir/audit.py" --compare "$work/arena1/results.json"
python3 -IB "$dir/audit.py" --compare "$work/arena2/results.json"
```

With the kit and observer available, this command runs without the phone.
It reconstructs all 14 executables and all compiler and probe request
and response streams for both trials. The recovered second receipt is
written to a fresh file.

```sh
python3 -IB "$dir/audit.py" --root "$ROOT" --kit "$work/build1/kit" --support "$work/support1" --recover "$work/arena-second.json"
```
