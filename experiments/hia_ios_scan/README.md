# Direct HIA object and linked text checks on the iOS device target

Both test programs use the existing [verified NEON scans](../hia_scan_mobile/README.md).
The explicit device emitter builds Mach-O objects with the iOS 16 minimum
version. It checks that the macOS and device emissions differ only in
the build-version command. Their [18 bodies](objects.json) match the
corresponding Android bodies as well. The path does not accept a
simulator image or grant executable Worker authority.

Apple clang and ld with iPhoneOS SDK 27.3 linked the two objects and
the UIKit test harness into one unsigned 87,680-byte arm64 executable.
An independent [Mach-O reader](inspect_image.py) checked both the target
and the actual symbol addresses in the executable. All 18 instruction
sequences matched their HIA objects. The [linked result](link.json)
covers code generation and linkage. It does not cover signing, installation
or iPhone execution. No device or simulator invocation is counted.

## Reproduction

On the compiler host use the repository root and a fresh absolute
directory. On a Mac with Xcode, transfer the resulting object directory
without modification and run the linker and independent reader.

```sh
python3 -IB experiments/hia_ios_scan/emit.py "$PWD" "$OBJECTS"
bash experiments/hia_ios_scan/build.sh "$OBJECTS" "$FRESH"
python3 -IB experiments/hia_ios_scan/inspect_image.py "$FRESH/Probe"
```

Different linker versions can change layout and archive identity. Compare
the target and each individual function hash. The executable is a test
payload for a provisioned development application. The included UI would
report a successful result only after four full rounds of 234 checks.
