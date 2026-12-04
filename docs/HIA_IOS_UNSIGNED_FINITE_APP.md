# Unsigned finite iOS HIA application

## Current boundary

This is an independent source candidate, based on Hepta
`7a6cb89c4693261be7b1583f16c5b370b7bff7f3` (tree
`c11de8b263622bc842b8a327bf3a513432c6c04b`). It does not change the
current Linux MCP candidate, its release, or the Apple direct emitter.

The app links the exact prepared
`cases/33-shipping-sha256-word/ios.o`. Clang compiles only the UIKit
host and the original finite C caller. The original caller's 15,311 bytes are
included unchanged; `-Dmain=hia_apple_finite_cases` renames its one entry.
A separate wrapper reads its four static counters without changing them.
The HIA SHA business implementation is not rewritten in C, Objective-C,
CommonCrypto or Python.

The original preparation bundle has 36 scenarios and 72 target objects.
This app selects one of those scenarios. That scenario contains **36 SHA calls**
(nine fixed byte/length inputs, four digest words each), not all 36 preparation
scenarios. Every app process executes that original caller once before it
enables the local listener. Its cumulative counters must then equal
`104 / 104 / 0 / 0`.

No signed, installed, physical-device, LAN, mapped-memory, whole-backend or
whole-runtime result follows from the source controls or an unsigned build.
A valid Apple development-signing identity and normal provisioning are still
needed for installation. This code does not obtain credentials, log into Apple,
change certificates or bypass signature enforcement.

## Complete source and prepared-input admission

`IOS_PARENT_SOURCE_PINS.json` fixes all 3,926 source files selected by the
original preparation recipe: 53,264,775 bytes, every original Git blob and mode.
Its SHA-256 is
`3393d59d33a0f8b822b4cdabc1abc38eaa0e5f0591f848d3bcf1ca6c9558231b`.
The builder reads every prepared bundle member and the exact inventory before
it imports any archived Hepta Python. It checks the supplied full BUNDLE hash,
all 36 terminal preparation commands, the selected case's complete rows,
the original caller-author relation, the full Core bytes and direct object
identity. A later Apple observer source tree is not silently accepted as this
parent.

`IOS_APP_SOURCE_PINS.json` separately binds this builder, protocol, UIKit source
and parent manifest. Its full hash is an external build input. Full before/after
file and directory identities are retained. The original prepared bundle and
source files are never rewritten.

The final unsigned Mach-O must be arm64/iOS/PIE, have one LC_UUID, no writable
executable segment and no code-signature command. The independent file reader
locates the complete original HIA text atom and compares every byte. Only the
original explicit external BRANCH26 calls may receive their exact final
runtime addresses; internal code, function offsets and the atom's extent
remain fixed. This is a **file-byte link check**. It does not observe actual
process mappings or grant an all-input compiler proof.

## Normal Mac build

Use the complete original **7a6** prepared bundle and its independently read
`BUNDLE.json` hash. Do not substitute a newer source archive merely because
its business object happens to match. Use an isolated source directory
containing these four pinned build sources and the source-pin manifest.

```sh
python3 -I -B tools/build_hia_ios_unsigned_app.py \
  --bundle /absolute/original-7a6-prepared-bundle \
  --bundle-sha256 ORIGINAL_FULL_BUNDLE_JSON_SHA256 \
  --source-pins examples/hia_apple/IOS_APP_SOURCE_PINS.json \
  --source-pins-sha256 PUBLISHED_FULL_APP_SOURCE_PINS_SHA256 \
  --output /absolute/new-unsigned-build
```

The builder selects the actual iPhoneOS SDK through xcrun. It retains the
existing bounded capture recipe: 30 seconds per tool/SDK discovery,
35 seconds per caller/host compilation, 45 seconds for the final link,
with actual command output and terminal-child checks. It requests an unsigned
link explicitly and never invokes codesign, installs the app or starts it.
Host SDK/framework dependencies remain explicit platform dependencies;
the report does not claim a cryptographically closed SDK distribution.

The reviewable output is `HIAFinite.app`, its input resources and
`REPORT.json`. A successful build reports `built: true` and
`status: unsigned-app-built`, while execution/installation qualification stays
false. Signing later changes final executable bytes and must be recorded
separately against the actual signed app and device installation.

## App and request lifecycle

The app uses the UIKit scene lifecycle. The listener starts only when the user
selects **Enable local listener** in the foreground. It uses direct unicast TCP;
there is no Bonjour, multicast discovery or broad transport-security exception.
Its local-network usage description explains the finite checks.

The host owns UIKit, TCP framing, the private persistent request ledger and
observation. HIA owns the statically linked SHA computation. Each new request
calls HIA `digest(byte, length, word)` four times, assembles all 32 bytes and
compares them with an independent CommonCrypto SHA-256 result. It observes
the unchanged caller's cumulative allocation/release delta: 8 for the zero
length, 12 for every other registered input. Outstanding and denied counts
must remain zero. Counters are never reset to conceal earlier effects.

A request contains a full 64-hex ID, the full app-input identity and one of the
original nine inputs. The changing transport session is outside that request
identity, so a saved body can be replayed after another app process starts.
The wire is canonical ASCII JSON inside one 4-byte big-endian length frame.
Duplicate keys, extra fields, bool-as-int coercion, out-of-domain inputs and
changed request bodies are rejected.

The host admits at most four queued connections and 64 persistent request
identities. A connection's 25-second absolute deadline starts at acceptance
and covers its queue/read/write/native interval; it is not restarted when
HIA begins. A separate foreground-process watchdog exits on unreturned
native work. This watchdog is not a Linux kernel owner and does not claim
ECHILD, suspension-proof timing, or a new device sandbox.

For a new identity, the host creates a private 0700 directory, writes the
complete original request as a 0600 no-replace file, fsyncs it and its
directory, and only then acknowledges acceptance. An ACK or TCP connection
may be lost without changing the accepted identity. After the four actual
calls, it saves the unvalidated observation, checks values and counters, and
publishes the terminal response using atomic no-replace `linkat` followed
by directory fsync and complete readback.

An existing identity with no valid terminal stays **UNKNOWN**. It is never
re-executed, renamed or overwritten. A changed body under the same ID is a
conflict. A valid terminal is returned as its exact saved bytes, without new
business calls. App restart reruns the original startup caller once; it does
not rerun the saved LAN requests.

## Two explicit network-observation phases

`observe_hia_ios_lan.py` accepts only an explicit literal local IPv4 address.
It does not install, launch, terminate, sign or configure the device. It makes
no automatic replacement request after an error.

The first phase registers nine original requests. On the fifth, it receives
the durable accepted ACK and deliberately closes the TCP connection with
RST. It then resends that **same ID and body** once and requires the saved
terminal. It subsequently replays all nine, checking complete response-byte
equality. The denominator is 19 connections and 36 new LAN HIA calls.

```sh
python3 -I -B tools/observe_hia_ios_lan.py \
  --phase disconnect --host LOCAL_DEVICE_IPV4 --port APP_PORT \
  --session APP_SESSION --namespace ONE_FROZEN_32_HEX_NAMESPACE \
  --identity /absolute/build/HIAFinite.app/HIAIdentity.json \
  --identity-sha256 FULL_APP_INPUT_IDENTITY_SHA256 \
  --output /absolute/new-private-disconnect-evidence
```

After an independently recorded normal app termination/relaunch, enable the
listener again and use the new port/session. The second phase fully rereads
the previous phase's 113 original files and reconstructs every one of its
19 intents, sent frames, ACKs, received streams and terminal receipts.
It then sends the same nine request bodies and requires unchanged terminal
bytes and a different app-instance nonce.

```sh
python3 -I -B tools/observe_hia_ios_lan.py \
  --phase after-restart --host LOCAL_DEVICE_IPV4 --port NEW_APP_PORT \
  --session NEW_APP_SESSION --namespace THE_SAME_FROZEN_NAMESPACE \
  --identity /absolute/build/HIAFinite.app/HIAIdentity.json \
  --identity-sha256 THE_SAME_FULL_APP_INPUT_IDENTITY_SHA256 \
  --before-report /absolute/private-disconnect-evidence/REPORT.json \
  --before-report-sha256 FULL_ORIGINAL_REPORT_SHA256 \
  --output /absolute/new-private-restart-evidence
```

The second phase makes nine connections and requests zero new LAN executions.
The new process's 36 startup calls are a separate denominator. The app-instance
nonce proves only an observed instance change. The observer explicitly keeps
`os_restart_independently_verified: false`; actual device/process-controller
receipts must establish termination and relaunch. It also keeps device
installation, mapped-byte and whole-runtime claims false.

Actual peer addresses, session tokens and device identifiers remain in private
original evidence. Public evidence should contain source and sanitized
metadata/hash inventories only. Do not rewrite private originals to sanitize
them.

## Controls and remaining gates

The committed tests exercise closed data contracts, exact full u64 results,
original 36-row retention, negative type/unknown/deadline/resource cases,
ordinary file replacement/symlink/FIFO/inventory cases, synthetic Mach-O
**file data** mutation, and full serialized 19-connection readback. They do not
execute a compiler, target image, phone, TCP server or model. A neutral fixture
is never an installed-parent receipt.

Remaining actual gates are the unsigned Mac build, normal signing/provisioning,
physical installation, original startup observations, explicit local-network
permission, the real disconnect phase and separately witnessed app restart.
No completed test here removes those gates.
