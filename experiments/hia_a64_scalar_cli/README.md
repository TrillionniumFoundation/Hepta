# Unsigned scalar output through the standard byte-count CLI

All **22 byte-sum inputs** returned a four-byte little-endian value on
standard output with exit **0** on both the physical Android ARM64 phone
and Linux x86-64. The values matched the original scalar ABI during the
full [delivery, promotion and rollback trial](../hia_a64_worker_recovery/README.md).
The source adapter requires an explicit choice. A program that already returns its byte
count keeps its existing behavior.

## Contract

The [source adapter](scalar_adapter.py) accepts a canonical HIA v8
three-buffer program with a u32 result. With the default `result="bytes"`
it returns the input source unchanged. With `result="u32le"` it adds a
small HIA entry and a widening helper. The entry checks for four output
bytes, invokes the original program once, writes all four little-endian
bytes of its return value and returns the byte count 4. The author
checks the original functions byte for byte after undoing their index
shift. It does not change the compiler, the standard executable launcher
or the installed Worker.

Use this explicit result profile only when the application's entire
unsigned return range represents data. It would also encode a numeric
error if applied to a program whose return convention reserves some
integers for errors. The adapter leaves the workspace contract of the
original program intact. There is no new runtime flag.

The [device run](result/phone/results.json) repeated the earlier queue.
In each of its 22 byte-sum calls the same selected version and input
file were used for three native executions. The original image supplied
the raw return register. A separately compiled entry supplied audited
stdout, then plain stdout. Both new invocations exited zero on every
input, including all 16 values above the original CLI's 1 MiB capacity.
The original images still exercise that capacity limit. Their byte-count
behavior is unchanged.

| Physical Android checks | Pairs of audited and plain invocations | Exit | Standard output per invocation |
| --- | ---: | ---: | --- |
| Selected A or B over all original inputs | 22 | 0 | Four bytes matching the original register |
| Unsigned boundaries through 4,294,967,295 | 8 | 0 | Four unchanged bytes |
| Original buffer count and valid cursor | 2 | 0 | Full 67-byte input |
| Insufficient output for echo or scalar | 2 | 75 | Empty |
| Unsupported argument | 1 | 69 | Empty |
| Input one byte above capacity | 1 | 74 | Empty |

The boundary inputs include 1,048,576 and 1,048,577, the high
bit, and the two highest unsigned values. A [Linux comparison](result/linux/linux.json)
rebuilt all four new programs with the phone's M3 and an independent
reviewed compiler. The phone-built x86-64 cross-compiler also reproduced
all four Android images. The x86-64 binaries ran the same 22 byte-sum
requests, eight unsigned word cases and ordinary buffer echo. All 31
plain status and stdout pairs matched. Cursor and option controls exercise
the Android launcher specifically.

## Evidence and replay

The [test plan](result/phone/schedule.json) includes source and executable
identities, per-request input digests, exact stdout and expected statuses.
The [host trace](result/phone/trace.json) counts one Python entry, 60 Git
reads and 64 ADB commands. Only source and test inputs went to the phone.
The full 2,948,143-byte cold stream and 82,422,456-byte workload stream
were reconstructed. The latter contains all original delivery and recovery
observations, four more on-device builds and the paired output controls.
The trial rechecked physical binding and cleaned the private device tree.

Offline validation includes the earlier delivery and recovery evidence. The
tests reject 397 changes to status, output, builds and timing records.

```sh
python3 -ISB check_scalar.py
python3 -ISB test_scalar.py
```

Use the [recovery experiment's isolated export](../hia_a64_worker_recovery/README.md#evidence-and-replay)
and its variables. The following x86-64 Linux replay reconstructs the
physical streams, reruns the 22 guarded direct calls and compares all
31 standard Linux CLI responses. It needs no connected phone.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_scalar_cli" "$S/experiments/"
cd "$S/experiments/hia_a64_scalar_cli"
python3 -IB replay_scalar.py "$ROOT" "$M3"
```

For a new physical trial use the original private reviewed seed directory,
the authorized device manifest for its current boot and new output paths.

```bash
python3 -IB trace_scalar.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/scalar-phone"
python3 -IB scalar_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/scalar-phone" --out "$OUT/scalar-linux"
```
