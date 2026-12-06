# Current direct AArch64 object in an independent Android application

This route connects the current direct AArch64 reference emitter to the existing
strict Android container for the shipping SHA business Core. It is a finite
Android reference, not a claim that the complete Android backend, self-hosted
compiler, installed MCP runtime pair, arbitrary programs, or iOS are qualified.

`tools/emit_hia_android_aarch64_current.py` accepts the same complete Core input
that the Linux reference used and actually invokes the current
`emit_program_aarch64_direct` in a fresh isolated interpreter. Captured source
bytes include the semantic checker, A64 lowering, instruction encoder and ELF
writer. LLVM, the alternative business backends and external processes are
refused. Both the current emission receipt and the exact input-execution record
are retained. The old object is only a strict comparison reference. The builder
links the newly emitted object, not the object copied from that archive.

The reference input is the three-module SHA workload's selected `digest` export,
with v9 checked word-memory helpers. Its complete Core SHA256 is
`628e1e4f9f6e5637ffd7e11b3230cb8462372a3def1969c48af77dac547a8454`.
The accepted emitted object SHA256 is
`b3e80b5133a3d98e199a89506581d0fc97035e02945a447ddd8d946993824fb3`.
The current A64 producer files are shared with direct Linux reference commit
`aa50d1a6509e8ae0169b93913b84c7bd0818dd60`. The full source manifest identifies the
actual new source commit/tree and every file by complete bytes, SHA256, Git blob
and mode. Source files and physical identities are checked again at termination.

## Container and build

The original Android NDK compiles the allocator and observation code, and links
the ELF container. The business functions are direct HIA machine code. This is
the existing Java `ProcessBuilder` route: the packaged ELF runs as an owned
native child. It is not JNI. The generic object target remains
`aarch64-unknown-linux-gnu`; the explicit Android container supplies the syscall
and application boundaries. The gate refuses an interpreter, dynamic library
dependencies, unresolved symbols, runtime relocations or writable executable
segments. The original full business payload and all 131 `CALL26` relocations
remain checked after linking.

The current candidate uses `org.hepta.directarm64.currentvisible`. The previous
`org.hepta.directarm64.current` installation and its failed owner are retained.
The new Java adaptation has an exact inverse and keeps all native owner,
allocator, receipt and session deadline checks. A separate UI-thread-owned
visibility lease uses only this Activity's keep-screen-on, show-when-locked and
turn-screen-on attributes while its already persisted LAN interval is live. It
never dismisses keyguard, adds a global network exception or requests a wake
lock. Repeated acquisition and app restart use the exact original start/deadline;
stop, Activity destruction and expiry remove the flags. This is explicitly a
finite foreground reference, not a background-service qualification. The builder creates a fresh
debug signing key inside its separate private output directory. No existing key
or application is replaced. The build entry does not access a device or network.

After producing a closed source manifest from this exact checkout, run:

```sh
python3 -I -B tools/build_hia_android_aarch64_current.py \
  --source-manifest /absolute/SOURCE.json \
  --source-manifest-sha256 FULL_MANIFEST_SHA256 \
  --linux-artifact tests/fixtures/hia_android_aarch64/original-linux-7c8.zip \
  --sdk /absolute/Android/sdk \
  --java-home /absolute/temurin-17.jdk/Contents/Home \
  --output /absolute/new-build-directory --debug-sign
```

The source inventory is `hia_android_aarch64_current.SOURCE_PATHS`. The manifest
has schema `hepta.hia.android-current-direct-aarch64.v1.source`, source commit,
source tree, direct backend reference, and a complete `files` mapping of
`bytes`, `sha256`, `git_blob` and `mode`. Source-only unit tests use explicit zero
Git IDs; device/build qualification must use the actual committed source IDs.
Only the actual builder can provide `PASS_BUILD`. It retains the fresh producer,
all 14 commands, exact original streams, complete APK members and tool identities.

## Physical device and LAN observation

`tools/qualify_hia_android_aarch64_current.py` admits a complete newly built archive
with a separately pinned full SHA256 and a `COLLECTION.json` listing every member
by bytes and hash. The archive excludes the private signing key. Every original
build command, emission receipt, linked object, APK member and final ELF must
match the current source manifest. A historical Android APK receipt cannot satisfy
this admission.

The entry selects the explicit pre-existing foreground ADB server by PID and
start time, and the private inventory for the physical XT2551-3/leap device. Its
ADB clients retain the original `RLIMIT_NPROC=0`; the gate never launches a new
daemon, pairs a device, changes trust, changes network settings or disables
SELinux. Installation requires that the new package is absent and uses a plain
install without replacement flags.

The complete APK and ELF are read back from the installation. The original 36
finite native word calls then execute, followed by nine SHA requests with four
word calls each. All 10 native children must provide complete loaded payload
bytes before/after execution, exact ELF mappings, C ABI results, balanced
allocator counters and the original 3-second owner/child cleanup boundaries.

Before LAN and again after restart, the gate checks the UID reported by this
very application process and requires the actual Android `2 (TOP)` state. It
also verifies the complete visibility owner record and actual keep-screen-on
flag, and checks that `lan_stop` has released the flags. The pure Java lease
controls exercise expiry, stop, cross-session ownership and attempts to extend
a deadline.

The original fixed 41 authenticated LAN connections include a deliberately
discarded result, reading the retained original receipt, an exact old-ID conflict,
an app process restart, all nine same-ID replays and byte-identical receipt reads.
Replays must execute zero native business calls. The restart must preserve the
same session and original absolute deadline. The final observation closes its
own listener and rereads the whole installed APK/ELF. This is an app restart,
not an OS reboot; selecting generation 1 of the same packaged image is not
alternative-image adoption or rollback.

The original 600-second work budget, 3-second cleanup reserve, 10-second LAN
client budget and 8-second server connection budget remain unchanged. Missing
app files use only the already reviewed exact target-bound absence projection.
An ambiguous, expired or incomplete mutating result remains UNKNOWN and is not
automatically reissued. No claim is made from an unfinished owner.

All device output is private. Publish only a deliberate projection without
serials, IP addresses, LAN authentication keys, private request paths or signing
material. Retained historical owners and their UNKNOWN outcomes remain separate;
this entry does not replay their business requests or modify their reports.

## Activity lifecycle sources

The activity-local behavior follows the official Android references:

- [Keeping an Activity screen on](https://developer.android.com/develop/background-work/background-tasks/awake/screen-on).
- [Activity setShowWhenLocked and setTurnScreenOn](https://developer.android.com/reference/android/app/Activity).
- [AOSP ActivityManager process-state constants](https://android.googlesource.com/platform/frameworks/base/+/2e707603bc6245d6f56edc8baedc3e0e99ea29bd/core/java/android/app/ActivityManager.java).

These window attributes leave the security lock in place. No keyguard-dismissal
API is used. The qualifier records the exact same-UID foreground state instead
of inferring it from the device's global Awake state.
The application-reported UID/PID must also match independent `run-as` and
`pidof` observations for this exact package, including on devices with more
than one Android user profile.


## Actual native three-module input

The separate `org.hepta.directarm64.nativeworkspace` package is selected only by a complete admitted native workspace input archive. `prepare_hia_android_workspace.py` consumes the candidate's three-module `sha256-workspace.json`, executes the named native `hia-workspace-compile --core-json` through a held descriptor, and retains the exact stdout with complete source, executable, input and terminal-owner bindings. The Mac builder passes that stdout to the isolated direct emitter and embeds the full producer binding in the APK asset. Both the emitter and build reader require the original strict business object; the original 36 finite cases, 41 LAN connections, 72 native calls, 10 children and all original budgets remain mandatory.

The observed local-source chain and its exact limits are documented in [the retained evidence](evidence/hia-android-native-workspace-20261206-1e5a/README.md). The workspace compiler is explicitly a `DEVELOPMENT_NOT_COLD_QUALIFICATION` component; this route does not grant common-installation qualification. The source-bound public commit and matching build/device rerun are separate obligations.

A source-bound public rerun can select `--package-suffix public20261206a` on both the builder and observer. The suffix is empty or at most 32 lowercase ASCII letters/digits beginning with a letter. A nonempty suffix extends only the fixed `.currentvisible` or `.nativeworkspace` project prefix. Dots, paths, Unicode, uppercase and alternate existing application prefixes are refused. The complete generated Java/manifest, APK asset, build reader and installed-path reader all bind the exact selected package. The normal absence check and plain fresh install are unchanged; old installations are never overwritten or uninstalled.
