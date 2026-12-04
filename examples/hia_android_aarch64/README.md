# Android AArch64 v9 reference bridge

This independent candidate packages the exact `shipping-sha256-word` Core and
ELF object from Linux source `7c8ab109a90ef91361fef325013355bfa8e96462`.
The new Android package is `org.hepta.directarm64.v9`. It does not replace the
earlier `org.hepta.directarm64.lan` application, its keys or its retained jobs.

## Exact business and ABI boundary

The original Actions artifact 15841470474 is 1,230,990 bytes with SHA-256
`cc1eaaa34242fa73926918cbd4ee94473535e7870e43e1e34bb8618c2fa73901`.
Its complete inner archive contains 904 files and 14,222,061 bytes. The builder
reads every original member before selecting this semantic case by name.

The Core is 62,384 bytes (`628e1e4f9f6e5637ffd7e11b3230cb8462372a3def1969c48af77dac547a8454`).
The original object is 44,680 bytes (`b3e80b5133a3d98e199a89506581d0fc97035e02945a447ddd8d946993824fb3`).
Its 40,472-byte text has 131 CALL26 relocations: 118 internal and 13 external
(six abort, three calloc, three free and one memset). The reader independently
resolves every word against the final symbol addresses, checks all seven
function extents and compares every remaining byte. It requires one explicit
`.hia_payload` section with exact begin/end anchors, a freestanding ELF64 PIE,
ordinary file-backed RX, 16-KiB compatible load alignment, no WX or executable
stack, and no interpreter, dependencies, callbacks or runtime relocations.

This uses the ordinary Linux/Android AAPCS64 interface. Apple Mach-O objects and
the Apple packed-stack caller are not inputs. It also does not relabel the
earlier relocation-free Android profile as this v1–v9 reference backend.

The NDK only compiles the fixed original finite allocator, its read-only
counter wrapper and the OS observer. It receives no Core or generated SHA C.
The original 36-call `smoke` body, expected digest words and final
104-allocation/104-release/zero-outstanding/zero-denied checks remain unchanged.
`--finite` invokes that original body inside the Android-owned child. Normal
requests invoke the same HIA digest four times and independently check all
32 output bytes and complete counter conservation. Counters are never reset.

## Retained process and request boundary

The retained C/Java/XML files are complete exact source from
`0c58990a73875458c913a6639da910e5dac33af9`. The recipe checks their full hashes
and the complete forward/inverse text relation. The original owner has a
2-second CPU limit, 256-MiB address-space limit and a 3-second total wall limit,
including the original 250-ms cleanup reserve. Parent death, exact child
wait/reap, ECHILD and process-group cleanup remain required.

The Java application keeps the original serialized request protocol,
pending-before-execution journal, durable committed receipt recovery,
same-id/same-body replay and unknown-outcome refusal. It admits only the
packaged version 9. The original HMAC LAN framing, 8-second connection limit,
600-second session and 96-connection bound remain unchanged. All live peer
addresses, session keys, device identifiers and raw controller results belong
in private evidence, not this repository.

## Source-only controls and build

The focused test uses the bundled immutable original ZIP (or an explicit
`HIA_ANDROID_ORIGINAL_LINUX_ARTIFACT` path). It performs no compiler, target, device or
socket calls. The initial actual run passed 26/26 controls, including all 131
individual CALL26 mutations, nonrelocated-byte changes, function-target
substitution, full-source custody and preservation of the original 36 cases.
The repository-default fixture run also passed 26/26 with no skips, 0.408 s
inside the test runner and 0.541 s externally. These are component/source
controls, not Android execution evidence.

The six build inputs are enumerated in `APP_SOURCE_PINS.json`. Invoke the
builder with isolated Python `-I -B`, the exact full hash of that manifest,
the original ZIP, an existing Android SDK and JDK, and a new output directory:

```text
python3 -I -B tools/build_hia_android_aarch64_app.py
  --source-manifest examples/hia_android_aarch64/APP_SOURCE_PINS.json
  --source-manifest-sha256 <complete manifest SHA-256>
  --linux-artifact <original 15841470474 ZIP>
  --sdk <existing Android SDK> --java-home <existing JDK17>
  --output <new private output> [--debug-sign]
```

NDK 28.2.13676358, build-tools 34.0.0 and the Android 34 API JAR are explicit
inputs. The builder captures and re-reads the actual tool bytes and complete
preprocessed C, closes each command, reads every APK member and binds the
packaged ELF and application manifest byte for byte. Optional debug signing
creates a new private disposable key for this separate app. The key is not a
publishable artifact.

At this source checkpoint no new Android target has run. APK build, physical
device installation, the full original finite gate, actual LAN reconnect and
cold-app same-request recovery require their own new complete observations.
Old Motorola execution evidence establishes an earlier component only. It
does not grant qualification to this bridge or to the current x86 common pair.
