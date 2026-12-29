# Private installation and recovery of two Android ARM64 releases

One physical API 36 session installed two complete versions into a
private test directory. Each version consists of **18 executable files**
totaling 1,703,936 bytes. The cohort includes the self-hosted compiler,
four queued encoders, the caller object writer, one linker and eleven
scalar executables. A uses the [original scalar linker](../hia_a64_link_delivery/README.md).
B uses the [relocation-aware linker](../hia_a64_relocation_delivery/README.md).
All files came from the phone's fresh source boot and build queue.

The [HIA policy](install_author.py) decides which version an invocation
can activate, run, restore or remove. The [shell adapter](activate.sh)
reads the markers, inspects files in a fixed order and reports SHA-256
digests. Missing, non-regular, symbolic or incorrectly permissioned
executables are represented by the missing field. HIA hashes the ordered
fields, checks its two known release identities and returns a bounded
command. Each request starts a fresh adapter and HIA process. A pending
update blocks launches. A single rename selects the next version.

## Physical results

The [schedule](result/phone/schedule.json) contains 45 transitions,
including 18 refusals. The [record](result/phone/results.json) covers
166 audited invocations in addition to the preceding production chain.

| Scenario | Observed outcome |
| --- | --- |
| Missing compiler or helper, invalid permission, mixed scalar versions | Incomplete set refused |
| Stop before or after the active marker rename | Pending set refused, fresh recovery restored A at both points |
| Linker changed between prepare and commit | Commit refused, A recovered |
| Missing helper in active B and damaged fallback A | Launch, recovery and rollback refused until A repaired |
| Repaired B, explicit rollback and malformed marker | B launched, A restored and run, malformed marker refused then repaired |
| Private uninstall | Both sets and markers removed, restart and launch refused |

The three full installed runs were initial A, upgraded B and restored A.
Each run recompiled the compiler from source, relinked one scalar target
and ran 868 integer cases under the ordinary and audited CLI. All 2,604
case rows agreed in both modes, for 5,208 checked scalar results. Four
additional one-row probes checked recovery. B also recompiled all four
encoders, used the installed versions for the original 72 cases and
52 data transfers, rewrote the caller object and used a freshly emitted
scalar object for the link. Every tested output matched the earlier
in-session products.

The [Linux comparison](result/linux/linux.json) verified 96 retained
read-only products and reconstructed the full 2,948,143-byte boot and
100,912,117-byte workload streams. It ran the same transition scenario
with a native x86-64 HIA policy against independently regenerated files.
The test hook there records the selected version. Linux independently
reproduced the installed compiler and the three full scalar result sets.
[Additional native challenges](challenge.py) covered 512 operation and
marker combinations, 216 damaged inventory cases and seven frame length
errors. The [trace](result/phone/trace.json) counted one Python process,
60 Git reads and 80 ADB calls. Binding recheck and private cleanup passed.

The deterministic stops are supervisor exits at tested points. They
do not establish crash durability under power loss or concurrency
safety against untrusted writers. This run covered a private install
within one boot. It changed no system installation, application,
service or device settings. No iOS conclusion follows from this run.

## Reproduction

The offline verifier checks the earlier chain and the new observations.
The tests reject 675 changes to the retained evidence.

```sh
python3 -ISB check_install.py
python3 -ISB test_install.py
```

Prepare the [preceding isolated export](../hia_a64_relocation_delivery/README.md#reproduction)
including the same compiler and linker. The Linux x86-64 replay needs
no live device.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_private_install" "$S/experiments/"
cd "$S/experiments/hia_a64_private_install"
python3 -IB replay_install.py "$ROOT" "$M3"
```

For a fresh physical trial use the reviewed seed and current manifest
of the authorized device, with new output paths.

```bash
python3 -IB trace_install.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/install-phone"
python3 -IB install_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/install-phone" --out "$OUT/install-linux"
```
