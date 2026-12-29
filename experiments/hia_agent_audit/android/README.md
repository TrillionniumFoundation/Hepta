# Android can host the bounded HIA compiler

[First run](observed.json) and [cross-target run](cross.json) use the same
clean Hepta revision `c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`.
Run the scripts in this directory with SOURCE set to that checkout.
CHAIN is a matching completed qualification directory with cold.json
and the retained cold.cold/qualification.evidence directory. All output
paths must be new and outside SOURCE.

## Offline reference checks

```sh
python3 -IB smoke.py "$SOURCE" "$FRESH_REFERENCE"
python3 -IB cross.py "$SOURCE" "$CHAIN"
```

These calls regenerate and compare the CPU reference, the original HIA
workloads and original compiler identity. They do not use a device.

## Repeating the hardware measurement

The hardware path uses a private tool manifest with pinned tools and
one already authorized USB transport. The device must match the pinned
boot, build and transport. Keep the existing ADB server and the original
measurement directory, including its app-compiler executable, between calls.

```sh
python3 -IB smoke.py "$SOURCE" "$MEASUREMENT" "$TOOLS"
python3 -IB cross.py "$SOURCE" "$CHAIN" "$MEASUREMENT" "$TOOLS" "$CROSS_OUTPUT"
```

The first measurement executes the ARM64 bootstrap and its successors.
The second executes their compiled ARM64 build of the x86-64 emitter.
The x86-64 results are compared as data. The two runs check and clean
their private device files. These are development shell invocations.
No APK delivery or application lifecycle is measured.
