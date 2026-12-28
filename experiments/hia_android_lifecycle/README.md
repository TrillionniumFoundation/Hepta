# Android application process replay

A signed test-only APK loaded the 18 HIA scan functions built at
[c462f37](https://github.com/TrillionniumFoundation/Hepta/commit/c462f377d6c8da77b61e2f1ede73a70ddd1b59a4)
on a physical arm64-v8a Android 16 device. It used the two published
[scan objects](../hia_scan_mobile/README.md). The NDK linked their code
with a JNI harness. Every function in the linked library matched the
published instruction bytes. The test also checked the loaded code.

In each of two fresh processes the harness ran four times, at startup,
in a bound Service, in a no-display Activity and after both components
were destroyed. Each call checked 13 cases for each function. The
[device receipt](receipt.json) covers 1,872 observations in total.
The second process required the first process's committed app-private
state and a different process ID. The package requested no permissions.
Installation rejected replacements. After both runs the operator script
uninstalled the package for the current user, checked its absence and
removed the staged APK and its private staging directory.

## Verification

Run `python3 -IB experiments/hia_android_lifecycle/audit.py` to check the
source pins, receipts, object bindings and both instrumentation results.
With `--apk PATH` the auditor also checks every member of the original
archive and the text of each exported HIA function in its linked ELF.
This second check ran against the original private APK. The test signing
key was removed. Neither the signed archive nor device identifiers are
part of the repository.

## Reproduction on a development device

Use a clean source checkout, an empty external working directory, JDK,
Android SDK 34, build tools 34.0.0 and NDK 28.2.13676358. The build
script uses the macOS SDK layout. The object producer may run separately
if the two objects and header are transferred without modification.

```sh
ROOT=$PWD
DIR=$ROOT/experiments/hia_android_lifecycle
WORK=$(mktemp -d)
cp "$DIR/AndroidManifest.xml" "$DIR/Probe.java" "$DIR/probe.c" "$DIR/build.sh" "$WORK"
python3 -IB "$DIR/emit.py" "$ROOT" "$WORK/objects"
(cd "$WORK" && bash build.sh)
```

Check the printed digest, signature verification and permission report.
Use the SHA-256 of this build as `PIN` and the existing, privately bound
ADB tool and device manifest as `TOOL_DEVICE_MANIFEST`. Rebuilding creates
a different package name and signer. Run the following only on the
intended connected test device.

```sh
python3 -IB "$DIR/device.py" --root "$ROOT" --tools "$TOOL_DEVICE_MANIFEST" \
    --apk "$WORK/trial.apk" --digest "$PIN" --output "$WORK/observation"
```

This covers application startup, shutdown and private state persistence
for these HIA functions. It leaves general ARM64 code generation, a
mobile-hosted Worker and other mobile platforms unqualified.
