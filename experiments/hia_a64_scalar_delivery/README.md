# Explicit scalar results through the ARM64 delivery queue

A physical Android ARM64 device delivered four images from the same
two byte-sum sources. With no result option, each image matched its
original product byte for byte. With `result="u32le"`, each image
matched the independent [scalar adapter](../hia_a64_scalar_cli/README.md).
All **22 selected calls** across the two versions and the return to
A produced four bytes on stdout with exit 0. The outputs matched both
the original scalar register and the Linux x86-64 commands.

## Request, publication and use

| Request key | Slot | Result argument | Source seen by the compiler | Delivered file |
| --- | --- | --- | --- | --- |
| a | A | absent | Original A | `a.artifact` |
| b | A | `u32le` | HIA entry calling A | `b.artifact` |
| c | B | absent | Original B | `c.artifact` |
| d | B | `u32le` | HIA entry calling B | `d.artifact` |

The [author](author_profile.py) binds each admitted request digest,
original source digest and final ARM64 image digest in a private catalog
and controller. The request digest covers the result argument. A separate
Worker invocation reopens the saved claim, receipt and output before
publication. The controller compares the product against the original
request even when a replacement output and its receipt agree with each
other. The original terminal receipt program classifies each success.

The controller emits the compiler input on the phone after a successful
exclusive claim and a second source check. The default path copies the
original program exactly. The opt-in path inserts the four-byte entry
and adjusts three references to the two original functions. This
transformation is specific to the two admitted source hashes. Neither
adapted A/B source file nor any ELF file enters the phone. The
[OS adapter](queue.sh) performs process launch, file operations and
hash collection. HIA determines the request, the compiler input,
whether to publish and which versions remain usable.

Before each of the 46 existing selection and recovery operations, HIA
checks both members of each slot. During the damage test the **typed B**
image is replaced by one byte. HIA refuses the active pair, falls back
to A and refuses to prepare B until the original image is restored.
The calls run the published files themselves, including after simulated
interruption between prepare and commit, interruption after rename,
rollback and repair of a damaged active pointer. Each paired call reads
the same request into the default and opt-in images. The existing
byte-count and cursor tests also run unchanged.

| [Physical schedule](result/phone/schedule.json) | Count |
| --- | ---: |
| Successful submissions and subsequent readbacks | 8 |
| Invalid option, omission, addition, wrong target, input or identity | 6 |
| Duplicate claims and a changed source after admission | 5 |
| Mismatched convention or version at publication and readback | 6 |
| Stale claim or receipt | 2 |

All 19 negative cases produced the expected refusal. Compiling an
unselected source still produces the original byte-count behavior,
including the launcher's over-capacity status for large raw scalar
returns. Selecting `u32le` makes all unsigned values data. That
choice is inappropriate for programs that use part of the range for
error codes.

## Evidence and replay

The [phone record](result/phone/results.json) covers 178 additional
observations, including two controller builds. The [Linux comparison](result/linux/linux.json)
ran all 176 subsequent events and reproduced every input, decision,
receipt and output. It compared all four actual inert phone files with
fresh cross-compiled ARM64 products. The Linux scalar check also reran
22 direct-register and 31 standard stdout comparisons. Reconstruction
covers the full 2,948,143-byte boot and 149,294,526-byte workload stream,
including 66,872,070 bytes for this extension.

The [trace](result/phone/trace.json) counted one Python entry, 60 Git
reads and 69 ADB calls. After the four boot texts, the 73-file suite
transferred 2,847,959 bytes. The device binding was rechecked and its
private working tree removed. The finite test uses fresh processes
under the authorized Android shell. It leaves installed services
unchanged. Power loss, concurrent writers, OS reboot, iOS execution
and arbitrary user programs are outside this result.

The offline checks include the earlier evidence. The tests reject 330
mutations to conventions, product identities, decisions and clocks.

```sh
python3 -ISB check_profile.py
python3 -ISB test_profile.py
```

Use the [scalar experiment's isolated export](../hia_a64_scalar_cli/README.md#evidence-and-replay)
and its variables on Linux x86-64. The following replay needs no ADB.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_scalar_delivery" "$S/experiments/"
cd "$S/experiments/hia_a64_scalar_delivery"
python3 -IB replay_profile.py "$ROOT" "$M3"
```

For a fresh physical run use a reviewed private seed, the authorized
phone manifest bound to its current boot and new output directories.

```bash
python3 -IB trace_profile.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/profile-phone"
python3 -IB profile_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/profile-phone" --out "$OUT/profile-linux"
```
