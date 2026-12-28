# Android application replay of the HIA call-graph planner

A signed, test-only Android APK ran the [v9 ARM64 planner](../hia_v9_arm64/README.md)
under a private app UID on a physical arm64-v8a API 36 device. Both
instrumentation processes executed the complete 62-input suite on first use
and again through a bound local service. A no-display activity in each
process also ran the largest input. **All 250 planner results matched the
x86-64 outputs byte for byte.** The package requested no permissions.

| App process | First pass ms | Same-process pass ms | Instrumentation wall ms |
| --- | ---: | ---: | ---: |
| Fresh install | 667.537 | 663.567 | 1,715.584 |
| Cold restart | 656.347 | 657.619 | 1,631.738 |

Each full pass consumed 8,209,909 source bytes and verified 200,888 output
bytes. Each activity call handled the 569,966-byte `agent_response_schema`
source and verified 42,060 bytes. Every JNI request uses the part-count
prefix 4, a separate 80,000-byte output buffer and 131,072 bytes of scratch.
Each invocation varies input or output alignment across the suite, checks
the source and buffer guards, and first exercises five invalid calls covering
nulls, extent, aliasing and both short writable buffers.

The per-pass clock covers streaming compressed assets, JNI buffers, guards,
HIA execution, loaded-text inspection, comparisons and framing. The wall
clock covers the host instrumentation command including startup, both
passes, component lifecycles, app-private storage and reporting. The
numbers characterize these two observations on one device. No independent
app launch latency or cross-language speed comparison was measured.

## Program and result identity

The app used the identical 79,672-byte directly emitted object from
[standalone qualification](../hia_v9_arm64/results.json). The HIA source
defines the graph algorithm. The NDK compiles the JNI caller and links
the existing object. The verifier checks all nine function extents and
independently computes all 18 branch destinations, including the two
Bionic imports through their ELF linkage slots. It compares all 78,156
linked HIA instruction bytes. Java hashes the loaded instructions before
and after each pass and reports their digest.

The Linux preparation step rebuilt the object and regenerated the 62
reference answers using the x86-64 executable. The macOS build host
supplied byte-identical input copies. Every raw input and every x86
output must match the [partition records](../hia_native_partition/records.json).
Each signed asset begins with a big-endian u32 record count followed by
big-endian u32 lengths and unmodified record bytes. Only input records
have a one-byte part-count prefix. The HIA output itself remains
little-endian. Both assets and all other signed members were rechecked
on the ADB host before installation.

The first process synced all 201,140 framed answer bytes to app-private
storage and committed the trial number and process identity. The operator
force-stopped only the new test package before the second invocation.
The second process had to observe a different PID, the previous trial,
and byte-identical private output from the first invocation. The service
used a local Binder. Its method ran on the instrumentation caller thread.
Both the private activity and the service had to complete destruction.

## Installation boundary

The driver requires the pre-observed unique ADB transport, boot and build
binding, and shell-v2. It checks absence, selects the current user and uses
`pm install -R -t` to reject replacements. The installed base APK is hashed
again before each invocation. The driver uninstalls its own temporary
package, verifies absence, and removes its staged file and directory.
The [receipt](receipt.json) records the completed installation and cleanup.
The device needed no permission grants, application changes outside the
test package, or platform configuration changes. The ephemeral signing key
and private APK copies were removed. The retained evidence excludes
device identifiers, executable files and the full corpus.

This qualifies the workload in a signed instrumentation app. It does
not establish Play Store distribution, a persistent mobile Worker or
self-hosted compilation on the phone.

## Verification

Run the offline checks from the repository root.

```sh
python3 -IB experiments/hia_partition_android/audit.py
python3 -IB experiments/hia_partition_android/test_evidence.py
```

The private checks also ran on the original APK before it was removed.
With that exact build and its preparation folder, pass `--apk` and
`--inputs` to both scripts. The controls reject 12 damaged receipts,
manifests and trial results plus 18 modified call sites and a changed
object when binary inputs are available.

## Reproduction

Use the [standalone v9 replay](../hia_v9_arm64/README.md) compiler and
input layout at
[c462f37](https://github.com/TrillionniumFoundation/Hepta/commit/c462f377d6c8da77b61e2f1ede73a70ddd1b59a4)
with the current directory added. Keep the clean historical checkout
separate. Prepare an external input directory on the Linux x86-64 host.

```sh
APP=$PWD/experiments/hia_partition_android
python3 -IB "$APP/prepare.py" --root "$ROOT" --reference "$X86_PLANNER" --out "$INPUTS"
```

Copy the complete preparation directory to a private macOS build folder.
Use JDK 17, Android SDK 34, build tools 34.0.0 and NDK 28.2.13676358.
Set `APP` to the absolute source directory on the build host and
`INPUTS` to the absolute path of the copied preparation directory.

```sh
WORK=$(mktemp -d)
(cd "$WORK" && bash "$APP/build.sh" "$INPUTS" "$ROOT/examples/hia_bootstrap")
```

The script chooses a fresh package and temporary signer. Transfer the
new `trial.apk` and `build.json` to a private folder on the bound Linux
test host. Use the separate SHA-256 printed for that new build report
as `BUILD_PIN`. Use only the intended Android development device with a
current private tool/device manifest. This command installs the generated
test package for the current user and removes it after verification.

```sh
python3 -IB "$APP/device.py" --root "$ROOT" --tools "$TOOL_DEVICE_MANIFEST" \
    --inputs "$INPUTS" --apk "$TRANSFER/trial.apk" --build "$TRANSFER/build.json" \
    --digest "$BUILD_PIN" --output "$FRESH"
```

A new package, certificate, and timings produce new receipt digests.
The offline audit above intentionally identifies the archived trial.
