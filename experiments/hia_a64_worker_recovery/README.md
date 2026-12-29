# Run the delivered byte-sum artifact and recover the original version

A physical Android 36 ARM64 phone executed the byte-sum artifact just
delivered by the [two-tool queue](../hia_a64_worker_delivery/README.md).
The phone also compiled a candidate with a one-byte source edit. The HIA
selector promoted the candidate, rolled back to the original and recovered
after deliberately interrupted or damaged state. The final active image
was the original delivery, with no pending update. All **22 scalar returns**
agreed with independently linked x86-64 objects on Linux.

## Reading the results

The existing byte-sum function starts at 5,381, then multiplies its
32-bit accumulator by 33 and applies XOR to each byte. It returns the
accumulator and writes its low byte into output and scratch. The candidate
starts at 5,382. Each image is 65,536 bytes with 1,240 bytes of resident
ARM64 function code. Every input distinguished the two versions.

| Input | Original A | Candidate B | Restored A |
| --- | ---: | ---: | ---: |
| Empty | 5,381 | 5,382 | 5,381 |
| One zero byte | 177,573 | 177,606 | 177,573 |
| Three ASCII bytes | 193,417,189 | 193,383,302 | 193,417,189 |
| Bytes 0 through 255 | 3,862,580,485 | 4,231,810,310 | 3,862,580,485 |
| Worker configuration parser source | 4,031,933,713 | 3,847,110,578 | 4,031,933,713 |
| 1,048,576 bytes | 2,743,080,197 | 3,279,951,110 | 2,743,080,197 |

The table covers 18 invocations. Four further calls verified A following
interruption or repair. The original Android CLI interprets the returned
integer as an output byte count. Six calls fell within its 1 MiB output
capacity and exited zero. Sixteen exceeded capacity and exited **75**
with empty stdout. In every case the resident-code audit recorded the full
scalar return. The [Linux check](recovery_linux.py) linked the unmodified
[guarded caller](../hia_a64_payloads/observe.c) to the two relocatable
objects emitted by HIA. It verified the resident function bytes, return
register, change flag and all published output bytes against the same
arithmetic model. These measurements establish the scalar ABI behavior.
They leave the byte-count CLI convention unchanged.

## Recovery behavior

The [HIA policy and schedule](recovery_plan.py) take the requested operation,
the stored selector, a pending marker and the digests of both files.
HIA decides whether to prepare, commit, keep, refuse, restore or run a
specific version. Each operation starts a new [file and process adapter](slot.sh).
It verifies the chosen image before and after each launch.

The 46 operations include eight refusals and one deliberate stop after
renaming the selector but before clearing the pending marker. A request
while an update was pending failed closed. Recovery restored the original
both before and after the interrupted rename. An ordinary commit activated B.
An explicit rollback restored A. A later replacement of B with a damaged
test file prevented execution, and HIA restored the intact A. A malformed
selector also caused refusal and repair. The trial restores the candidate
file before finishing, rechecks both images and removes the entire private
test directory. No production versions, system settings or authorization
settings were changed.

This is a serial, process-level test inside a private phone directory.
It does not measure loss of power, an OS reboot, concurrent writers,
or a transactional filesystem. The candidate and selector were additional
source builds after the queue. The original A was the actual artifact
delivered during that same session.

## Evidence and replay

The [physical schedule](result/phone/schedule.json) extends the exact
previous delivery program. The [phone record](result/phone/results.json)
covers 193 queue observations, two extra builds, 46 policy decisions and
22 byte-sum calls. The [trace](result/phone/trace.json) counted one Python
entry, 60 Git reads and 61 ADB commands. Only the four boot texts and
the 40-file, 2,374,498-byte suite entered the phone. Boot took 20.463 s.
The suite took 38.916 s including transfers, controls and execution.
These are single-run observations.

The [Linux record](result/linux/linux.json) covers 18 original builds,
13 additional compiler calls, two native links and 22 direct invocations.
Both versions' flat text and relocatable ELF objects were reproduced
independently before linking. The 2,948,143-byte source boot and
79,811,528-byte workload streams were reconstructed, including all
5,219,675 bytes of the recovery trial.

The offline checks use the four local observations and earlier delivery
records. The tests reject 473 changes.

```sh
python3 -ISB check_recovery.py
python3 -ISB test_recovery.py
```

Use the [delivery experiment's isolated export](../hia_a64_worker_delivery/README.md#reproduction)
and its variables. On Linux x86-64 provide GCC, a private executable
temporary directory, at least 8 MiB stack and the reviewed M3. The replay
reconstructs the complete physical observations and runs both native Linux
versions again without ADB.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_worker_recovery" "$S/experiments/"
cd "$S/experiments/hia_a64_worker_recovery"
python3 -IB replay_recovery.py "$ROOT" "$M3"
```

For a fresh trial use new private paths, the previously reviewed Linux seed,
an authorized phone bound to its current boot and strace.

```bash
python3 -IB trace_recovery.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/recovery-phone"
python3 -IB recovery_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/recovery-phone" --out "$OUT/recovery-linux"
```
