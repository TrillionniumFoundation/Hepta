# HIA selects compilation and partition on physical Android

A physical ARM64 phone built and delivered **two native executables**.
The queue used the newly delivered partition program on the same phone.
It processed the real Worker configuration parser and the terminal receipt
classifier, returning 3,224 and 1,649 bytes respectively. Linux reproduced
both ARM64 files and both planner responses byte for byte.

## Execution

The phone booted from four text files. The setup built the configuration
reader, Worker request admission, terminal classifier and HIA controller.
It did not build the partition program during setup. The [adapter](delivery.sh)
runs that program only from the published artifact path after rechecking
the complete executable. The device never received an executable from Linux.

The [new controller](author_delivery.py) reuses the earlier
[verified HIA policy](../hia_a64_worker_control/author_control.py) for
profile checks, SHA-256 and receipt generation. It recognizes the exact
canonical argument set for a compilation targeting ARM64 or a four-way
partition. The controller binds the selected operation, admitted request
digest and actual input digest into a 129-byte claim. Exclusive creation
and readback precede HIA's B or D command. B runs the resident compiler.
D runs the delivered planner. The same job labels are available to both
tools. Only a later HIA L command can deliver a completed compilation.

The [recorded schedule](result/phone/schedule.json) starts a fresh shell
for each of 34 operations. The HIA executables performed 101 control
calls and 88 service and tool calls after the four setup builds.

| Job | Selected tool | Observed result |
| --- | --- | --- |
| delta | Compile | Delivered the 65,536-byte byte-sum executable |
| alpha | Compile | Delivered the 131,072-byte partition executable |
| beta | Partition | Worker configuration parser, 3,224 bytes |
| gamma | Partition | Terminal receipt classifier, 1,649 bytes |
| stopped | Compile | Child returned, supervisor stopped before publication, two unknown reads |
| invalid | Compile | Malformed source refused with empty output |
| refused | Partition | Malformed partition input refused with empty output |

A preliminary 33-operation run checked whether a compilation belonged to
the two-image allowlist. The retained run also checks the *pair* of source
and image digests. Before releasing alpha, the negative controls substitute
the already accepted delta image and a receipt consistent with that image.
HIA refused the substitution with status 57 and published no alpha artifact.
An unapproved byte with a matching receipt also returned 57. Separate tests
modified the claim, output and receipt individually. Restoring the original
files permitted delivery. Seven duplicate submissions failed without
rerunning the child. The 14 terminal calls covered eight successful, four
failed and two unknown observations.

## Exact comparisons

The [physical record](result/phone/results.json) contains 193 audited
invocations. Every record includes the return value or a checked response
length, timing and before/after code observations in the reconstructed
stream. The [host trace](result/phone/trace.json) observed one Python
entry, 60 Git reads and 60 ADB commands. The four bootstrap texts and the
31-file suite were the only inputs pushed. Boot took 19.868 s. The suite
took 30.102 s including transfers, controls and execution. The controller
processed 2,462,851 input bytes over 6.048 s of measured native time.
These are single-trial observations.

The private output stores the two returned artifacts as read-only files
with mode 0400 after device binding and cleanup checks succeed. The
[Linux replay](result/linux/linux.json) independently reproduced the
phone's Linux M3 and ARM64 cross-compiler, verified 18 builds, checked the
read-only artifacts before and after the queue and reconstructed both
Android streams. The 2,948,143-byte boot and 74,591,853-byte suite include
the full program bytes. The Linux queue produced the same ARM64 artifacts.
Linux used an independently built x86-64 planner for the native partition
calls. The actual delivered ARM64 planner executed on the phone. Seven
effect frames carry different operating-system exit conventions. All
HIA action codes agreed.

The experiment is limited to two approved source-image pairs, fixed job
names and one serial private queue. It does not establish general package
installation, OS reboot or power-loss recovery, concurrent access or a
complete native service. The shell still performs bounded file operations,
effect transport and process execution. The byte-sum product was compared
as an executable file. Only the partition product was run in this queue.

## Reproduction

From this directory run the four-file verification and 1,117 mutation checks.

```sh
python3 -ISB check_delivery.py
python3 -ISB test_delivery.py
```

Prepare the previous [control experiment's isolated export](../hia_a64_worker_control/README.md#evidence-and-reproduction).
Use its variables and an independent reviewed M3. The following x86-64 Linux
replay reconstructs the two complete Android streams, delivered executables
and both planner responses without a connected phone.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_worker_delivery" "$S/experiments/"
cd "$S/experiments/hia_a64_worker_delivery"
python3 -IB replay_delivery.py "$ROOT" "$M3"
```

For a fresh trial use the previously checked private seed directory from
the earlier [queue comparison](../hia_a64_worker_job/README.md#reproduction),
strace and an authorized manifest bound to the same physical boot.
The paths must be new. Only the offline verifier uses retained file pins.

```bash
python3 -IB trace_delivery.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/delivery-phone"
python3 -IB delivery_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/delivery-phone" --out "$OUT/delivery-linux"
```
