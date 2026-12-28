# Executing the Android CLI service images and scalar objects

The Android 36 arm64-v8a phone executed all **62 service images**
and linked and executed all **11 scalar objects** from its own
[standalone compiler](../hia_a64_cli/README.md). The scalar runs
returned the expected values for 868 cases. Linux x86-64 ran all
496 service probes with the same buffer initialization. Each return
value, response length, response digest and flag for unchanged output
matched Android. The two targets also agreed on which inputs hit
bounds guards.

These calls exercise the private three-buffer entry of each individual
program. The eight inputs are empty bytes, an empty object, a tool
listing, 32 binary bytes, initialization, a host-list request, ping
and an initialization notification. The roles have different private
input conventions. A zero process status can include an unchanged
output buffer, so these counts cannot be interpreted as successful
service requests. There is no continuation loop, network session,
Worker operation or installed application in this experiment.

## The two physical trials

Both trials used the four text files and three native self-compiles
from `281b2e792282a83220db2e36ccfe481b86a01c44`. The HIA inputs come
from the historical checkout `c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`.
The original authorization still matched the single attached device,
boot, build fingerprint and ADB binary. Its USB transport number had
changed. Only that field changed in a temporary private copy after
the identity checks. The original stayed unchanged. The public
[binding summary](result/binding.json) omits private identifiers.
Both runs checked the binding again and removed their own device files.

| Observation | [Original CLI](result/phone/results.json) | [Expanded CLI](result/full/results.json) |
| --- | ---: | ---: |
| Source boot wall time | 22.540 s | 22.592 s |
| Workload wall time | 43.386 s | 71.023 s |
| Complete workload stream | 83,105,185 bytes | 217,647,928 bytes |
| ADB launches | 77 | 84 |
| Git input reads | 60 | 60 |

The original [host trace](result/phone/trace.json) independently
observed the original trial. The expanded trial used a Python process
audit hook. Its 84 spawn observations cover the same 84 ADB launches.
Both runs rejected a seed checksum mismatch with status 91 and a child
mismatch with 92 before exposing any refused product. The original
phone-produced Linux M3 is 628,650 bytes with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
An independently bootstrapped M3 matched before Linux execution.
The [cross replay](result/linux/cross.json) exercised 153 processes
and reconstructed all 74 ARM64 builds from that first trial.

In the [second trial](device_trial.py), the phone regenerated the same
234 scheduled requests and compiled the [HIA static linker](../hia_a64_static/linker.hepta).
The host supplied exactly two additional binary inputs after source
boot. They are the pinned 1,416-byte startup object and 4,312-byte
scalar observer object rebuilt with [Clang](support.py).
The [driver](workload_cli.py) took each scalar object directly out of
the preceding device response and supplied it to the phone-built linker.
An independent section and relocation check supplied expected linked
bytes. Each complete 65,536-byte executable passed a digest check before
execution. The 14 batches included complete text readbacks before and
after the scalar calls. All 868 values matched the Core reference.

The [inventory](result/full/inventory.json) records the eight probes
on each original service image, the scalar vectors and link products.
The host checked the loaded text before every role and after each
return. A trap leaves only the initial text. The sums of reported
native intervals were 6.702 ms across 440 returning role calls,
2.155 ms across 11 links and 0.218 ms across 868 scalar calls.
These exclude launch and transfers. They do not rank processors.

## Preserved failures and the matched comparison

The [stock Linux command](linux_roles.py) failed on four sources with
status 2. The [receipt](result/roles/roles.json) keeps both that
limitation and all 464 calls that could run. Of those, 136 returned
different bytes. Every such Android output contained only its initial
`0xa5` bytes, and the native observer reported no writes visible at
return. Every corresponding Linux response contained only its original
zero bytes. The independent interpreter reproduced both initializations.

For the [matched run](aligned.py), phone M3 drove the existing
[wide and budgeted HIA chain](../hia_wide_direct/README.md). The
larger ordinary profile admitted `agent_response_schema`. The explicit
HBR1 profile admitted `mcp_input_diagnostic`, `mcp_sdk_request` and
`mcp_service_setup`. The original untagged compiler still refuses
these builds. All 62 flat images and 62 emitted objects matched the
earlier independent inventory. GCC linked each object separately to
a [guarded caller](observe.c) with read-only input, 1 MiB of output
prefilled with `0xa5` and 1 MiB of zeroed scratch. The observer
returned the resident text before and after each normal call.

| Android CLI observation | Count | [Linux caller](result/aligned/aligned.json) |
| --- | ---: | --- |
| In-capacity return | 304 | Same HIA value, payload and output flag |
| HIA refusal above capacity, exit 75 | 136 | Same HIA value, empty payload and same output flag |
| Guard, exit 86 | 56 | SIGILL and no payload |
| Total | 496 | All matched under these rules |

Of the 304 in-capacity calls, 72 returned zero bytes, 136 returned
unchanged fill and 96 returned nonempty output with visible changes.
All comparisons preserve the returned bytes. No service semantics
are inferred from a successful transport. The first reconstruction
attempt compared 234 and 235 launch clocks as equal-length lists and
stopped. The [corrected replay](replay.py) checks the extra linker
call separately and compares all 234 common clocks. Both original
streams were reconstructed without rerunning or editing either trial.

## Reproduction

These [offline checks](verify_payloads.py) pin all eight retained
observations. The [tests](test_payloads.py) reject 527 substitutions
including a corrupted response digest at every aligned call.

```sh
python3 -ISB verify_payloads.py
python3 -ISB test_payloads.py
```

Use Linux x86-64, an executable private temporary directory and an
8 MiB or larger stack. Set `ROOT` to the historical checkout above,
`M3` to the independent reviewed compiler, and `CLANG` to the pinned
Clang 20 executable. The original CLI and direct compiler sources
must be alongside this directory. Run from this directory. Replaying
both recorded streams needs no phone.

```bash
set -euo pipefail
umask 077
OUT=$(mktemp -d)
D=../hia_a64_cli
python3 -IB support.py "$ROOT" "$CLANG" "$OUT/support"
python3 -IB replay.py --root "$ROOT" --compiler "$M3" --objects "$OUT/support" --source result
```

For a new run keep `MANIFEST` on the Linux host, bound to the authorized
phone and current transport. Use the same shell and fresh paths.
The original [trial](../hia_a64_cli/trace_cli.py) requires Linux strace.
The second trial needs only the two support objects described above.
Generated executable files remain in the private output. The offline
receipt pins apply to the recorded runs. Fresh measurements have
different clocks and stream digests.

```bash
python3 -IB "$D/trace_cli.py" --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/phone"
python3 -IB "$D/cross_cli.py" --root "$ROOT" --compiler "$M3" --trial "$OUT/phone" --output "$OUT/linux"
python3 -IB "$D/verify_cli.py" --root "$ROOT" --compiler "$M3" --compare "$OUT/phone/results.json" --compare-cross "$OUT/linux/cross.json"
python3 -IB device_trial.py --root "$ROOT" --manifest "$MANIFEST" --objects "$OUT/support" --out "$OUT/full"
python3 -IB replay.py --root "$ROOT" --compiler "$M3" --objects "$OUT/support" --source "$OUT"
python3 -IB linux_roles.py --root "$ROOT" --compiler "$M3" --phone "$OUT/phone" --inventory "$OUT/full/inventory.json" --out "$OUT/roles"
python3 -IB aligned.py --root "$ROOT" --compiler "$M3" --phone "$OUT/phone" --full "$OUT/full" --out "$OUT/aligned"
```

## Recorded source selection

The live run used a private source export. This keeps the historical
support contract and excludes an unrelated partition qualifier with
the same module name as the ARM64 qualifier. To repeat that selection
set `PROJECT` to the repository containing this directory and run the
following block before the commands above.

```bash
set -euo pipefail
umask 077
S=$(mktemp -d)
REF=281b2e792282a83220db2e36ccfe481b86a01c44
test "$(git -C "$ROOT" rev-parse HEAD)" = c462f377d6c8da77b61e2f1ede73a70ddd1b59a4
git -C "$ROOT" archive HEAD hepta tools examples/hia_bootstrap docs/HIA_SELFHOST_CORE_SUPPORT.json |
    tar xf - -C "$S"
git -C "$PROJECT" archive "$REF" hepta/hia_v9_aarch64.py \
    experiments/hia_native_partition/{partition.hepta,native_partition.py,controls.py,records.json} \
    experiments/{hia_v9_arm64,hia_compiler_android,hia_a64_self,hia_a64_static,hia_a64_native} \
    experiments/{hia_a64_arena,hia_a64_cold,hia_a64_awk,hia_a64_resident,hia_a64_service,hia_a64_cli,hia_wide_direct} |
    tar xf - -C "$S"
cp -R "$PROJECT/experiments/hia_a64_payloads" "$S/experiments/"
cd "$S/experiments/hia_a64_payloads"
```
