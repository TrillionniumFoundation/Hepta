# One HIA Worker operation across ARM64 Android and x86-64 Linux

A physical Android 36 ARM64 device accepted four private partition requests.
Each launched exactly once during the 24-process schedule. Two completed,
one child returned a refused source, and one supervisor stopped after the
child returned. A new process saw the outstanding claim and reported an
unknown outcome twice without rerunning that child. Linux reproduced all
four dispatches and all nine terminal classifications.

## What ran

The [source selection](../hia_a64_payloads/README.md#recorded-source-selection)
uses a clean checkout of `c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`
and the prior isolated experiment export. The trial uses synthetic host
settings, a private four-way partition catalog and public HIA source inputs.
No production configuration, credentials, SSH service or installation enters
this experiment.

A new [seed trial](result/seed/results.json) booted from the four text inputs,
ran 234 CLI observations and exported Linux M3 and the Linux compiler targeting
ARM64. The independent [Linux check](result/seed/cross.json) reproduced those
bytes first, then completed 153 calls. The [queue trial](result/phone/results.json)
started a separate source boot. It compiled four executables on the phone.
Every audited command includes the complete resident code before and after,
HIA return value, clock, output flag and exact response. Neither phone session
received native executables from the host.

| HIA operation | Invocations per target | Result checked |
| --- | ---: | --- |
| Worker configuration | 24 | A 536-byte record from the 458-byte profile, plus one malformed profile |
| Worker request | 23 | Canonical byte sequence, schema, request SHA-256 and catalog SHA-256 |
| Four-way source partition | 4 | Three exact planner results and one refusal with empty output |
| Terminal receipt | 9 | Five successful, two failed and two unknown readings |

The [author](job_plan.py) compares the original request program with the
regenerated assembly, adds an entry selecting admission mode and the private
catalog, then verifies every original numbered function after undoing the
index shift. Configuration uses the earlier [native entry](../hia_a64_worker_json/author_worker.py).
The partition and receipt programs are unchanged. The profile binds the ARM64
program identities. Linux checks that same target profile, independently
regenerates all ARM64 images and executes the corresponding pinned x86-64
programs. Only the module label changes where the Linux CLI profile requires it.

## Restart checks

The [supervisor](job_runner.sh) runs in a new shell for each operation.
It checks the loaded configuration, then compares HIA's admitted body with
the exact allowed tool, count, key, profile, catalog and actual payload hash.
A claim is created exclusively before dispatch. Four repeat submissions
failed without a second dispatch. Seven malformed or mismatched inputs failed
before any claim. Additional read tests modified the stored claim, output
and receipt individually. Each failed closed. A final read of the restored
files succeeded.

| Key | Input | Child output bytes | New-process result |
| --- | --- | ---: | --- |
| alpha | Worker configuration parser | 3,224 | Success |
| beta | Job terminal classifier | 1,649 | Success |
| stopped | Request audit leases | 849 | Unknown, no published output |
| invalid | Invalid partition input | 0 | Failed |

The shell journals the observed child exit and file size and digest. A later
shell reopens the claim and output, recomputes the receipt and compares it
before invoking the HIA classifier on the retained record. For the interrupted
case the supervisor exits with status 49 before publishing the result.
The observer sees the child's bytes but the restarted supervisor sees only
the claim. The terminal owner receives an explicit unknown result.
The signed-off scope here is process restart in one private, serial queue.
This test does not establish crash durability, resistance to coordinated
file edits, concurrent writers, OS reboot recovery, arbitrary dispatch or
a complete native Worker daemon. Successful receipts leave the optional
durability field absent. The shell owns filesystem effects and dispatch.

## Evidence

The [phone schedule](result/phone/schedule.json) has four builds and 60
calls. The [trace](result/phone/trace.json) records one Python entry, 60
Git reads and 56 ADB commands. Seed and child checksum controls exited 91
and 92. Source boot took 22.858 s. The 23-file, 986,609-byte suite took
7.551 s including transfers, controls and execution. The four measured
native builds used 176.192 ms and the 60 calls used 94.586 ms. These are
one-trial observations with different timing boundaries.

The [Linux observation](result/linux/linux.json) records 14 builds and 60
calls. Malformed configuration and invalid source returned Linux exit 2.
Request refusals returned exit 3. Android returned exit 75 for all five
refusals. The receipt for the invalid source includes the platform's own
exit. Both terminal records returned state 4. Linux reconstructed the
2,948,143-byte cold stream and the full 34,253,518-byte workload stream.
The two device sessions rechecked the original physical boot and confirmed
private directory cleanup.

An initial Linux test expected exit 2 for all refusals. The observed request
errors were 3, which the final comparison checks separately. An initial phone
run stopped at the first successful submission before partition dispatch,
with exit 107 and confirmed cleanup. The final supervisor uses exclusive
file creation, portable comparisons and explicit failure statuses. The first
record does not distinguish which shell operation failed.

The [read-only Apple check](result/apple.json) found two paired records,
zero connected records, zero available developer disk image services,
and first-launch status 69. No physical iOS execution is claimed.

## Reproduction

From this directory run the eight-file verification and 432 rejected mutations.

```sh
python3 -ISB check_job.py
python3 -ISB test_job.py
```

Prepare the [recorded source export](../hia_a64_payloads/README.md#recorded-source-selection).
Use its variables `ROOT`, `PROJECT` and `S` with this directory and
`hia_a64_worker_json` from the same project. Use Linux x86-64, the reviewed
compiler `M3`, a private executable temporary directory and Python 3.14.
The retained stream replay needs no attached device.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_worker_json" "$PROJECT/experiments/hia_a64_worker_job" "$S/experiments/"
cd "$S/experiments/hia_a64_worker_job"
python3 -IB replay_job.py "$ROOT" "$M3"
```

For a fresh comparison, use the original private `MANIFEST` bound to an
authorized device and its current boot, strace and the same environment.
Keep device bindings and generated executables outside the project.
The retained file pins apply only to the original observations.

```bash
OUT=$(mktemp -d)
D=../hia_a64_cli
python3 -IB "$D/trace_cli.py" --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/seed"
python3 -IB "$D/cross_cli.py" --root "$ROOT" --compiler "$M3" --trial "$OUT/seed" --output "$OUT/cross"
python3 -IB "$D/verify_cli.py" --root "$ROOT" --compiler "$M3" --compare "$OUT/seed/results.json" --compare-cross "$OUT/cross/cross.json"
python3 -IB trace_job.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/phone"
python3 -IB job_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/phone" --out "$OUT/linux"
```
