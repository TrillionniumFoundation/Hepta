# HIA control of the private partition queue

The [previous queue](../hia_a64_worker_job/README.md) ran admission,
partition and terminal classification in HIA. Its shell still decided
whether to dispatch, refused duplicates and formatted the receipt. This
trial gives those decisions to a fifth executable. The [HIA controller](author_control.py)
ran **68 times on physical Android ARM64 and 68 times on Linux x86-64**.
Both targets produced the same ordered commands, including four dispatches
and nine terminal observations.

## Boundaries and command flow

The [adapter](effects.sh) invokes verified executables, observes configuration
and catalog file digests, opens the claim exclusively, publishes files by
rename and returns observed bytes. HIA selects the next operation. It reads
the complete partition input, computes its own SHA-256, derives the exact
allowed canonical request and checks the admitted bytes. It derives the
claim identity from those bytes. HIA computes output size and digest, writes
the JSON receipt, reconstructs it for later reads and makes the decision on
persistent evidence. New shells and HIA processes reopen the private job
directory. No background service or machine configuration changes are needed.

| Observation passed to HIA | Count | HIA decision |
| --- | ---: | --- |
| A, configuration result and file identities | 24 | 23 continue, 1 refusal |
| Q, admitted request and actual partition input | 23 | 8 claim attempts, 9 reads, 6 refusals |
| C, exclusive creation and claim readback | 8 | 4 dispatches, 4 duplicate refusals |
| D, child exit and output | 4 | 3 receipts, 1 stop before publication |
| R, persisted claim, receipt and output | 9 | 4 confirmed receipts, 2 unknown outcomes, 3 refusals |

The source-booted phone compiled five HIA programs. The other four
executables processed the same 60 calls as the previous queue. The original
24-process schedule includes malformed settings, stale identities, mismatched
input, an unsupported tool, interrupted publication and corrupted claim,
output and receipt files. A supervised stop leaves an outstanding claim.
Reading it twice yields an unknown outcome both times. The supervisor
never reissues that dispatch in the observed schedule.

The command stream is bounded to 262,144 bytes per input. Partition data is
limited to 250,000 bytes. The shell maps only the four fixed job labels to
files and executes one predetermined partition tool. It remains responsible
for actual operating system effects, file existence observations, executable
pins and the transport of each frame. The loop permits at most five command
steps per operation. The test covers one private serial queue. Production
authorization, concurrent submissions, power-loss recovery, authenticated
storage, general Worker dispatch and a native OS adapter remain outside its
scope.

## Evidence and reproduction

The [schedule](result/phone/schedule.json) binds the same
[prior workload](../hia_a64_worker_job/result/phone/schedule.json) and the
new controller. The 80,429-byte generated HIA source compiled to a
131,072-byte ARM64 executable with an 84,756-byte resident function body.
The author checks the three reused generators against the versions shared
by the frozen checkout and `9c71ac0fb65b2c4dc3c2965a9e5e7d5714f9f8a8`.

The [physical trace](result/phone/trace.json) recorded one Python entry,
60 Git reads and 57 ADB commands. The phone consumed four bootstrap texts
and a 24-file suite of 1,067,382 bytes. Its source boot took 19.743 s and
the suite took 22.825 s including transfers and controls. The [Android
record](result/phone/results.json) contains all 133 audited timings. The
68 controller calls consumed 2,614,835 input bytes and 5.746 s of measured
native time. These are single-run measurements.

The [Linux comparison](result/linux/linux.json) rebuilt the earlier phone
compilers and verified all five ARM64 images and five pairs of Linux
images across 17 builds. Six control frames differed because the CLI exit
conventions differ. The commands and terminal meanings agreed in every
case. The complete 2,948,143-byte boot and 49,077,582-byte workload
streams were reconstructed from original sources, the independently
regenerated partition results and the recorded intervals. The latter
stream contains 14,824,064 bytes of controller audits and observations.

The offline check reads the four observations here and the earlier
queue records. The tests reject 852 changes to observed commands, cross-builds
and timing data.

```sh
python3 -ISB check_control.py
python3 -ISB test_control.py
```

Prepare the [previous queue's isolated source export](../hia_a64_worker_job/README.md#reproduction).
With its variables set, copy this directory alongside the queue and run
the following Linux checks without a connected device. The challenge issues
new native requests and receipt checks around size and format boundaries.
The Linux run accepted the exact 250,000-byte limit and refused the next
byte. It covered 99 commands with 1,654,170 input bytes. The ordered
record digest was
`e711d21ece62ff158933b38484bfe96c9d945079653e8596989d1deec4cbf747`.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_worker_control" "$S/experiments/"
cd "$S/experiments/hia_a64_worker_control"
python3 -IB replay_control.py "$ROOT" "$M3"
python3 -IB challenge_control.py "$ROOT" "$M3"
```

To collect a new physical trial, use the reviewed seed from the previous
queue's fresh comparison, a bound authorized `MANIFEST` and new private
output paths. Retained file pins apply only to the recorded run.

```bash
python3 -IB trace_control.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/control-phone"
python3 -IB control_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/control-phone" --out "$OUT/control-linux"
```
