# Queue delivery of four ARM64 encoder programs

The phone booted an ARM64 compiler from four texts. It then accepted
independent jobs for **four original HIA programs**, built each on the
device and published the four resulting executables. New processes
verified the delivery after the staging outputs had been removed. The
published files ran all 72 earlier encoder cases on the phone. A separate
x86-64 replay reproduced all four executable images and all 11 relocatable
ARM64 objects byte for byte.

| Program | Existing result convention | Successes | Refusals |
| --- | --- | ---: | ---: |
| `arm64_scalar_packet` | Return the byte count | 11 | 2 |
| `arm64_scalar_lowering` | Cursor with 2,480-byte capacity | 11 | 1 |
| `arm64_encoding` | Cursor with 40-byte capacity | 31 | 4 |
| `arm64_object_container` | Cursor with 4,104-byte capacity | 11 | 1 |

Each case ran both with resident-code observation and as a plain
command. Both runs returned the same stdout and exit status, including
exit 75 and empty stdout for all eight invalid cases. The cursor
programs receive exactly eight workspace bytes and the stated output
capacity. None uses a scalar result wrapper.

## Delivery and restart

The [controller](author_tools.py) uses the checked admission,
configuration and terminal receipt programs from the
[previous queue](../hia_a64_scalar_delivery/README.md). Each catalog
row binds a request key, tool name, capacity, source and output identity.
The controller accepts a source of up to 250,000 bytes and a product
of up to 261,000 bytes within bounded frames. Its table can describe
up to twelve approved rows. This run and its file adapter authorize the
four programs above.

After the HIA controller approves the request and rechecks the input
against the exclusive claim, it emits the complete original HIA source
for compilation. It checks the output, writes a receipt and instructs a
separate process to publish after readback. The [driver](tool_plan.py)
deletes the four staging copies. On each restart it presents the actual
published file and receipt to HIA. Each attempt to substitute another
program together with a consistent replacement receipt was refused.
Restoring the original bytes and receipt allowed the job to reopen.

Of 25 operations, four compiled, four published, four reopened and
13 were refused. The refusals cover four incorrect capacities, a
different source, four duplicate claims and four mismatched product
and receipt pairs. All 140 queue inputs and responses matched across
both targets.

## End-to-end checks

The [pipeline](tool_flow.py) used 52 ranges of actual preceding
output. All 11 packets reached lowering. Ten object inputs used the
corresponding lowering bodies. The remaining object used 31 fragments
from the instruction encoder. Each output matched the original
[reviewed Android run](../hia_a64_worker_job/result/seed/results.json).

The [Linux comparison](tool_linux.py) ran the same file adapter and
queue. It used the independently reproduced compiler from the earlier
phone boot. A guarded [x86-64 caller](cursor.c) linked each native HIA
object and supplied the same read, output and workspace buffers. It
also verified the full loaded HIA text against the flat compiler
output before and after execution. GCC supplied only the Linux caller
and link step. All 15 artifacts retained from the phone were compared
as inert data.

The [phone trace](result/phone/trace.json) counted one Python entry,
60 Git reads and 69 ADB calls. The suite transferred 81 files totaling
1,035,451 bytes, with no executable or object uploads. The session
rechecked the phone binding and removed its private working tree.
The reconstructed [physical streams](result/phone/results.json)
covered 2,948,143 boot bytes and 65,624,849 workload bytes. The
[Linux record](result/linux/linux.json) includes 34 compiler calls,
four separate native links and both complete output comparisons.

The trial covers a finite private catalog under the authorized Android
shell. It verifies process restart, leaves the installed services
unchanged and makes no claim about OS reboot, concurrent writers or
power loss. The eleven generated ELF objects are data outputs in this
trial. Execution here covers the four producing programs.

## Replay

The offline checks include the earlier queue evidence and reject
584 changes to recorded inputs, outcomes and timing.

```sh
python3 -ISB check_tools.py
python3 -ISB test_tools.py
```

Use the [prior isolated export](../hia_a64_scalar_delivery/README.md#evidence-and-replay)
and its variables on x86-64 Linux. Reconstruct the physical streams and
rerun both native stages without an attached phone.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_tool_delivery" "$S/experiments/"
cd "$S/experiments/hia_a64_tool_delivery"
python3 -IB replay_tools.py "$ROOT" "$M3"
```

For a fresh physical session use the reviewed private seed, a manifest
bound to an authorized phone's current boot and new output paths.

```bash
python3 -IB trace_tools.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/tools-phone"
python3 -IB tool_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/tools-phone" --out "$OUT/tools-linux"
```
