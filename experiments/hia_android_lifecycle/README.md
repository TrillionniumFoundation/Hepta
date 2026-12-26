# Finite HIA JNI lifecycle observer

This isolated experiment packages the already reviewed lifecycle observer as source. It does not change the compiler, Worker, producer identities, installation profile, CI workflow, or native118 qualification. The proposed branch starts at Core `2f8e55e77fb12ba8011dd49affb3422886b31520`; the existing branch and its qualification remain separate.

The native inputs are two retained 49,152-byte `direct` libraries from the Android JNI experiment, not new outputs of this Core checkout. `NATIVE_PROVENANCE.json` records their exact source archive, generator/compiler identities and source-plan members. The two `native/exports.*.json` files preserve the original twelve source functions and the explicit plans for each architecture. They do not add a general Android backend to this repository.

The native libraries came from the retained `e8e4620c38ddad64a57a8fc54aed027fb85b82b7` base plus the portable, register-verification and JNI experimental patches. This candidate provides the Java/APK packaging procedure with those exact native inputs. It does not provide a separately provisioned native regeneration toolchain and does not claim a complete build from 2f8 source. The original archive documents the historical native generation chain; that documentation is provenance, not a new reproduction result.

## Observed capability

The Java shell uses Android Instrumentation to observe a private, application-owned virtual display and two non-exported `allowEmbedded` activities. Each positive run checks initial RESUME, STOP under the application's own cover activity, resumed execution, and recreation with saved state. A private JSON record and preferences are compared with the instrumentation result. Relaunch and APK upgrade advance persistent generations 1, 2 and 3.

Each native suite covers the same twelve four-argument integer functions at widths u8/u32/u64, 65,536 test cases per function. A positive application run executes four suites, or 3,145,728 calls. Three positive scenarios total 9,437,184 calls. The negative scenario rejects a mismatched artifact identity before invoking JNI or changing persisted state. The generated leaves do not cover branches, calls, memory operations, allocation, exceptions, floating point, the entire ISA, or the whole HIA language.

Activity launch temporarily adopts only `ACTIVITY_EMBEDDING` through the public test API and drops it before JNI. The display admission check, same-application identities, private display checks and lifecycle waits remain intact. This is an instrumentation experiment, not an ordinary application running without test privileges.

## Retained source and entry points

- `app-source-v3/` contains one copy of the six Java sources, two manifest versions, and original native pins. The two manifests differ only in versionCode.
- `SOURCE_FREEZE.json` is the exact historical v3 source freeze. Its `FROZEN_UNBUILT_DIAGNOSTIC_CANDIDATE` state records when it was frozen; the later build and device records are separate evidence. The nine tracked source files plus the two externally retained libraries form the eleven-member staged source closure.
- `build_apks.py` is the exact 55,396-byte successful SDK driver, SHA256 `031a082513d3327bc652e4b55f472c0f3bbcaecace2ecfa7b4ee55302c443f5d`. It performs no device operation. It retains 27 original SDK commands, a 300-second inner window, complete streams, and exact private test-key cleanup.
- `device_lifecycle.py` is the exact 32,228-byte reviewed v3 host driver, SHA256 `6b9dff2a9cf51598082e35f861f25ec94d345e2dbd231f4d16eb648a3a5a0a20`. It retains 900 seconds execution, 60 cleanup, 30 custody, and the requirement for a 1020-second outer owner. It refuses an initially installed test package and refuses cleanup of a different APK.
- `prepare.py` is a new, standard-library-only input preparer. It hashes fixed public inputs and writes fresh private files or requests. It does not import the build/device drivers, execute SDK/ADB/native code, connect to a host, download files or dispatch a request. This new preparer has data/static validation only; the historical successful runs used the original audit staging and requests.

## Environment boundary

The frozen build driver is intentionally tied to the observed Linux `desktop` environment: `/home/qian-qi`, SDK `/opt/android-sdk`, build-tools 36.1.0, platform 36, and the exact ten tool files and thirteen ancestor identities recorded in the driver. Some original SDK entries are group-writable; the driver observes and pins that fact rather than chmodding the SDK or calling it immutable. A different SDK installation or inode inventory requires a new explicit tool-binding review; merely installing the same advertised version does not satisfy this frozen driver.

The host driver has two explicit profiles: `ai395` uses `/usr/bin/adb`, Razr serial `ZY22LS7WZT`, SDK36 and arm64-v8a; `pocket4` uses the retained private adb path, SDK37 and x86_64. Both observations used 4096-byte device pages. Changing a profile is a separate source change. The preparer does not probe either device. It also does not assume the historical app UID for a new installation.

## Prepare the exact build inputs

Materialize `HIA_Android_JNI_20261226.zip` using the official saved-file mechanism and the Library ID in `NATIVE_PROVENANCE.json`. Do not obtain a substitute binary by filename. Its complete archive SHA256 is fixed, and the preparer reads only the two exact `primary/direct` members after checking the whole archive.

From the repository root, this first command only checks local bytes:

```sh
python3 -I -B experiments/hia_android_lifecycle/prepare.py verify-inputs \
  --jni-archive /absolute/path/HIA_Android_JNI_20261226.zip
```

On the exact recorded build host, choose a new 32-character lowercase hexadecimal nonce and an absent private task directory with that suffix:

```sh
python3 -I -B experiments/hia_android_lifecycle/prepare.py prepare-build \
  --jni-archive /absolute/path/HIA_Android_JNI_20261226.zip \
  --nonce NEW_32_HEX_NONCE \
  --task-root /home/qian-qi/hia-audit-cd368e-android-lifecycle-build-NEW_32_HEX_NONCE
```

The placeholder must be replaced with a new value; historical nonces are explicitly rejected. This writes the exact eleven inputs, frozen builder and plan, plus `BUILD_REQUEST_NOT_DISPATCHED.json`. The request retains the 360-second outer bound, 2 CPU limit, 2 GiB limit and nice 10; it has not been sent. An execution owner must preserve those limits and retain the authoritative terminal and all outputs if the build is actually run.

The build is a replayable procedure, not a promise of identical signed APK bytes. It generates a fresh test signing key and deletes its own exact key/password files after a successful build. Any new APK, certificate and build report have new identities and need their own result review. No private signing key is committed or downloaded with the evidence.

## Prepare a host request from the admitted v3 APKs

The already successful build is available in the complete SDK Library package recorded in `EVIDENCE.json`. Its nested exact public archive is `Android_Lifecycle_Two_APKs_And_Build_Originals.zip`, 223,594 bytes, SHA256 `9add504cea3a7e2863ac0176927af6dc6d671fac8186855697d514b2255f3d82`.

```sh
python3 -I -B experiments/hia_android_lifecycle/prepare.py prepare-device \
  --public-build /absolute/path/Android_Lifecycle_Two_APKs_And_Build_Originals.zip \
  --host ai395 --output /absolute/private/home/new-device-request
```

This writes a full request with a new nonce and the exact reviewed driver and APK bytes. It does not start ADB or install anything. The preparer deliberately accepts only this admitted build and its public certificate; it will reject a newly signed or modified APK until a separate binding is prepared. The frozen driver checks exact APK identity at installation and cleanup. No new device-side certificate verifier is claimed.

Do not treat creation of a request as a successful run. Actual execution belongs to an explicit owner, uses one original request identity, and retains natural failure, full stdout/stderr, authoritative terminal and complete archive. There is no automatic retry or instruction to re-run the already completed observations.

## Results and failures retained

`EVIDENCE.json` links the complete source/build/device archives instead of duplicating APKs or large logs in Git. Pocket4 completed the four scenarios with app v2. Razr app v2 failed, with an own-UID trace showing that `Instrumentation.finish` hit `UiAutomation.disconnect` while a connection was pending. Razr app v3 completed all four scenarios with 54 commands and 9,437,184 native calls, and the exact package was absent after cleanup.

The v3 changes preserve a primary application exception, separately retain a secondary finish exception, and allow a new read-only process to retrieve only the application's fixed private evidence before exact uninstall. The successful Razr v3 run did not reproduce the previous connection failure and did not exercise this added failure-collection path. The original connection cause remains undetermined. Do not describe the diagnostic change as a demonstrated repair of that cause.

The prior build failures and device failures remain separate evidence. None of these Android results is a new Core/Runtime pair qualification, a full language proof, a production release, or a replacement for the repository's source/native gates.
