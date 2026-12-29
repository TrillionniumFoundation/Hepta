# Replaying the native name reader on Android ARM64

The [device receipt](replay-usb.json) records 24 calls under the original
authorized Android API 36 ARM64 USB development shell. The original
8356f88c ARM64 compiler accepts [named.hepta](named.hepta) and emits
the same 458,752-byte executable as the [QEMU control](replay-qemu.json).
Three subsequent self-builds match in full. The new tool also compiles
both older HIA sources back to their original 327,680-byte and 393,216-byte
images.

The physical tool accepts the original [symbolic toggle source](../hia_assembler_android/toggle.hepta)
and the [bulk trial](../hia_a64_bulk_assembler/trial.hepta). Their outputs
match the previously checked code. Ten toggle calls include all byte values
and 1 MiB input. Six bulk calls include both traversal directions, 1 MiB
minus one byte of overlap, a zero-length endpoint and a bounds refusal
with status 86. All 24 input and output digests and exit statuses match
the emulator. Seven private device directories were removed and checked
for absence. The driver checked its tool and request before and after
each invocation.

No app was installed. No key, package signature, system service, network
discovery or production ABI was part of the trial. The development shell
is outside Android application lifecycle qualification. The full Core
validator still runs on the host.

## Verify without hardware

Run from the source checkout. The second command uses the prior
[assembler's](../hia_a64_assembler/README.md) pinned stage3 executable.

```sh
A=experiments/hia_a64_named
python3.12 -IB "$A/check_replay.py"
python3.12 -IB "$A/usb_named.py" --root . --seed "$ORIGINAL_STAGE3" --qemu "$(command -v qemu-aarch64)" --out "$(mktemp -d)/control"
```

## Optional device replay

Only use a previously authorized USB development device. The script checks
the existing server, pinned tools, single original USB transport, original
serial, boot and build binding, shell features and platform. Supply the
original private tool/device manifest and matching earlier qualification
summary. Do not publish those private inputs.

```sh
python3.12 -IB "$A/usb_named.py" --root . --seed "$ORIGINAL_STAGE3" --manifest "$PINNED_MANIFEST" --prior "$PRIOR_SUMMARY" --out "$(mktemp -d)/physical"
```
