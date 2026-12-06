# Current direct Android and actual native three-module input

This evidence records **private/local source execution**, not an exact public-commit or common-installation qualification. The observed source commit is `1e5a879e24017c3313624799819640a0db1ea8b5`, tree `75366083e85dcd91a304dfa36e19db0dc1f53129`. A later public commit with the same tree still needs a new source-bound build and device observation.

The named device is **XT2551-3 / leap, arm64-v8a, Android SDK 36**. Its serial, LAN addresses, keys, frames and private application configuration remain in the original restricted host records. `PUBLIC_EVIDENCE.json` is a checked projection: it re-reads complete original command streams and result files, verifies their saved hashes, and omits that private material. It is not a replacement for the original owner result.

## Actual source chain

The source workspace contains `app`, `sha_core` and `sha_helpers`, with 1, 1 and 4 functions. The producer executes the actual native `hia-workspace-compile --core-json` through a held file descriptor, using an empty PATH, 10 seconds of work, 3 seconds of cleanup, CPU 10 seconds and a 256 MiB address-space limit. The original 0.518492668-second call exited 0, reached ECHILD and left an empty process group. Its complete executable, input, stdout, stderr, metadata and original owner result are in the 413,855-byte input archive.

This native compiler is development component `819ade7b868c7d1053d0ce6facb96d275ef4273e`, tree `3ef2adaf05a040118ddaeee8982ee0299a8549f4`. Its retained metadata says `DEVELOPMENT_NOT_COLD_QUALIFICATION`; it is not the completed common F/D installation. The adapter keeps that limitation in the archive and in the installed application manifest.

The Mac build consumes the actual native stdout, then uses a fresh isolated current direct AArch64 emitter. LLVM imports and child processes are denied during that emission. The NDK compiles only the unchanged allocator/observer and links the newly emitted object. The build runs the original 13 commands plus one bounded fresh-emission command; no old APK or copied object is substituted. The APK embeds the native workspace producer binding, current source manifest, Core, object and final ELF bindings.

| Stage | Bytes | SHA-256 |
| --- | ---: | --- |
| Three-module workspace | 62960 | `ae406303d60aafe7c559952f6707f878c656d9aa56eda53f66ee754c638d21bf` |
| Native workspace CLI | 1840068 | `7007c0deb74eb05f609059dc4df4bf4e81d19c5e1c7f46bc38f3861e20c5d40b` |
| Actual native Core stdout | 62386 | `ec0355e66929dda6da31f574423fa444866e324dd906369fd3873aba1e60ddd9` |
| Native workspace input archive | 413855 | `fae6da55b5614c469669193128d2971712d48d532bda857ddea2d066772391e8` |
| Fresh direct AArch64 object | 44680 | `b3e80b5133a3d98e199a89506581d0fc97035e02945a447ddd8d946993824fb3` |
| Final Android ELF | 67992 | `275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0` |
| Complete loaded business payload | 40472 | `697a9eb3e8d951e817b2bdb44bb4e8e2676fdf2df2da70c573ca7286928f8fe2` |
| Installed APK | 57897 | `182f4d03f5a10faae16b01378420314c101bd83edd35a12bd403185482fc4d81` |
| Complete public build archive | 834460 | `2b2dbb784b9f834a03b70d34a5be248d7e86535c410fd4bd182fa1c24711391e` |
| Private device owner result | 1770161 | `52fd8b8bb5c92635c321627f80d84f4c75fb503598523abdce4320c4653c46b7` |

The actual linked Core has capture-avoiding private function names and module name `core_workspace`. It is not byte-identical to the earlier monolithic Core. Its direct AArch64 object is nevertheless exactly byte-identical to the strict original finite bridge object. The current APK actually re-emits from that native output; the matching object was not used to retroactively claim that the earlier APK had a native workspace producer.

## New installation and complete original observation

The new independent package is `org.hepta.directarm64.nativeworkspace`. The observer requires the package to be absent, performs a fresh install, and reads back the complete APK and ELF before execution and again at the end. It does not replace either older current package or the historical v9 package.

The actual device owner is `1a24c7debfd-e37d-14928`. It completed in **13.457004725 seconds**, within the original **600 + 3-second** budget. All **68 ADB commands** have ECHILD and empty process-group records. There were no timed-out commands, automatic owner retries or forced cleanup intervals. The **41 LAN connections**, **72 native digest-word calls** and **10 native children** retain the original denominators.

Each native child verifies the entire 40,472-byte loaded business region before and after entry against the final ELF payload. The checker retains the actual mapping bounds/protection, complete child/owner output, allocations/releases, CPU/address-space limits and terminal cleanup. The public projection contains each full loaded-payload hash and the complete owner record; the original private result retains every loaded byte.

The request at sequence 17 actually discards the result after authenticated acceptance. That connection keeps its `UNKNOWN` outcome; a separate read of the original persisted receipt resolves the business result. Sequence 20 confirms the original-ID/body conflict is a real refusal. The app process is then force-stopped, its disappearance is observed, and a new process resumes the same original session deadline. All nine original requests replay without native re-execution and return byte-identical persisted receipts. A final status accounts for all nine requests, and explicit session stop clears the app's own visibility flags.

| Repeated byte | Length | Actual full SHA-256, independently matched |
| --- | ---: | --- |
| `0x00` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `0x00` | 1 | `6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d` |
| `0xa5` | 55 | `26ee0116778740a66fe2ba10ea063748b27306acc99188ec812746d4e8d70083` |
| `0xa5` | 56 | `4cf71e2b0aa0fcc0c271f68353026a77b8e50153632a8e4a73833cd64080e92e` |
| `0xff` | 63 | `d12449c8124182545ae91924286cc6af13528bcf62a5ddbd5e00b891fffc1b48` |
| `0x61` | 64 | `ffe054fe7ae0cb6dc65c3af9b61d5209f439851db43d0ba5997337df154668eb` |
| `0x61` | 65 | `635361c48bb9eab14198e76ea8ab7f1a41685d6ad62aa9146d301d4f17eb0ae0` |
| `0x7f` | 127 | `8b0213ab6545582a3f64b70d214d3a742c47481c6b9628eede3f7af384970e3a` |
| `0x31` | 128 | `4ff5ac52aa16dbe3db447ea12d090c5bb6f1325aaaca5ee059b248a89f673972` |

`PUBLIC_EVIDENCE.json` binds each row to its original receipt hash, complete native stdout hash, native owner and same-ID replay record. It also retains all 41 original LAN-report hashes and all 68 ADB command-result hashes.

## Foreground lifetime and the preserved earlier UNKNOWN

The earlier `.current` attempt on source `b9226fc6dfecea8633aa22550d8d0f8996ed6b51` remains **UNKNOWN**, with original result SHA `7ab4e085f375d83fbdb4f6e06d5ba819c163b192f9de30a6ca459fec8cc9a001`. Its tenth connection attempt, sequence 9, timed out at TCP connect. No frame was sent on that attempt. Its four completed requests, original installation and original 600-second session history are retained. The prepared same-ID follow-up was never dispatched because the original interval had expired.

Read-only later observations found that package in `12 (TOP_SLEEPING)`. This is a motivating observation, not proof that screen state caused the historical timeout. The independent `.currentvisible` package instead uses only its Activity's finite screen/visibility flags. It does not dismiss keyguard, change global power/network/SELinux settings or create a background foreground-service claim. The real gate independently binds the app's reported PID and UID to `pidof` and `run-as`, then requires actual `2 (TOP)` before initial LAN traffic and after app restart.

Source `0aa5af6aaf98243efed4878e670402d3b8d89354` passed the complete earlier `.currentvisible` 41-connection gate (owner `1a24c6a8a92-e37d-1485f`, 14.284124049 seconds). Its actual Java 17 lease controls passed all 18 cases, including same-session no-extension, stop, expiry and restart with the original deadline.

A distinct zero-business session then expired naturally on the same `.currentvisible` installation. Preparation took 0.806138577 seconds with 13 ADB commands. Watch owner `1a24c6e306b-e37d-14884` ran 590.975374976 seconds after session start, under its own original 600 + 3-second bound. It made 11 read-only ADB commands, no LAN connection and no business request. The same PID/UID published `reason=expiry`, all four visibility flags false, 101.590709 ms after the original application deadline. Business state and the complete session configuration were byte-identical before and after. This is a separately named observation of the `.currentvisible` APK, not an invented extra execution of the `.nativeworkspace` APK.

## Controls, costs and open scope

The native-input reader accepted the real original input and refused eight independent altered archives: boolean success code, missing ECHILD, surviving process group, renewed budget, changed Core, missing compiler bytes, prelinked Core replacing the three modules, and an injected object member. The subsequent small reader tightening also refuses a false elapsed cost and floating budget/CPU-limit fields: 11 negative controls in `INPUT_CONTROLS-strict.json`. That tightening is a later unobserved APK source revision; it does not change the 1e5a receipts. The six current-emitter controls continue to cover actual emission, denied external process/LLVM imports, changed Core refusal, exact Java adaptation inverse and package isolation.

The source-bound build commands, individual durations and budgets are in the public JSON, as are the native producer's exact interval and both device owner durations. These costs cover this execution chain; no claim about model cost or an Agent/NDU comparative experiment is made.

Still open: a source-bound public-commit rerun, integration with the common completed runtime/compiler installation, Android device OS reboot, alternative-image adoption/rollback, background Android service behavior, a self-hosted Android compiler and signed physical iOS installation. App-process restart is the restart actually observed here.

## Retained locations and reproduction

Private host root: `ai395:/home/qq/hia-android-direct-3b9a3c44`. The original directories `qualification-v1`, `qualification-visible-0aa5`, `expiry-prepare-0aa5`, `expiry-watch-0aa5` and `qualification-workspace-1e5a` remain separate. Mac source/build roots are under `/Users/qianqi/HeptaRuntimeTasks/hia-android-current-3b9a3c44-v1`; the signed build archive excludes the private debug keystore.

Use the corresponding frozen source manifest, first run `tools/prepare_hia_android_workspace.py`, pass its whole input archive and SHA to `tools/build_hia_android_aarch64_current.py --workspace-archive ... --workspace-archive-sha256 ...`, then invoke the original device observer with `--native-workspace` and a new output directory/episode. The observer refuses an already installed selected package; this document does not authorize overwriting an old installation. `observe-visible-expiry.py` and `project-public-evidence.py` are the exact separately retained observation/projection scripts.
