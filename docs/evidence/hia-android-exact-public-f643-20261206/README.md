# Exact public f643 Android native workspace observation

The tested source is the actual public Git commit `f643bd588ef7bb3ef1b1385f4b4cc9bc59df9c1c`, tree `81c14eac81bedb81d98f093e6f6f2d0897a54e38`, sole parent `8b6040e9fa79b86f1ce99db7cb795ec82596bf2c`. The commit object was fetched from the public Git repository, not recreated by changing a label on private execution. An evidence-only successor does not change the source qualified here.

The frozen 58-file source manifest is `SOURCE.json`: 11,517 bytes, SHA256 `f35a37e8459dafd2894a242a669490678b0e5e1b3f6fbf41045092ed473ae479`. Source files total 935,552 bytes; every SHA256, Git blob and mode was compared to that commit before both remote source copies were admitted. The independently absent package was `org.hepta.directarm64.nativeworkspace.public20261206a`; installation used plain `adb install`. Previous packages and their data were retained.

## Actual chain and limits

The same authored workspace contains `app`, `sha_core`, and `sha_helpers`, with 1, 1, and 4 functions. Its complete source SHA256 is `ae406303d60aafe7c559952f6707f878c656d9aa56eda53f66ee754c638d21bf`. The actual Linux native workspace executable was rerun through a held descriptor with `--core-json` and empty PATH. It completed in 0.454005177 seconds inside the original 10+3 second ownership interval, CPU 10 seconds and address space 268,435,456 bytes, with an empty process group and ECHILD.

That native compiler remains the explicitly named development component `819ade7b868c7d1053d0ce6facb96d275ef4273e`, tree `3ef2adaf05a040118ddaeee8982ee0299a8549f4`, executable SHA256 `7007c0deb74eb05f609059dc4df4bf4e81d19c5e1c7f46bc38f3861e20c5d40b`. It is **DEVELOPMENT_NOT_COLD_QUALIFICATION**. This evidence does not qualify it as the common installed compiler.

The exact native stdout Core (62,386 bytes, SHA256 `ec0355e66929dda6da31f574423fa444866e324dd906369fd3873aba1e60ddd9`) was consumed by the fresh hosted direct AArch64 emitter on the Mac. Its newly emitted object was linked into this newly signed APK by the existing NDK/JNI path. The object is byte-identical to the retained strict finite business object, but the producer invocation and new installation were actually performed. No old installation receipt was transferred to this commit.

## Named physical observation

The actual device is **XT2551-3 / leap / arm64-v8a / Android SDK 36**, with SELinux Enforcing. The original device serial, LAN endpoints, HMAC key, raw private request frames and debug signing key remain outside this public projection.

| Check | Actual result |
| --- | --- |
| Mac build owner | `1a24c91c1c2-e37d-149f8`, exit 0, complete and durable |
| Build commands | 14; original 30-second emitter and 120-second tool command limits, each with 3-second cleanup |
| Sum of build command elapsed times | 6.755060084 seconds |
| First-command to final-command span | 7.018162792 seconds |
| Device owner | `1a24c95695d-e37d-14a18`, exit 0, complete and durable |
| Whole device budget | Original 600 seconds work + 3 seconds cleanup |
| Actual device elapsed | 12.910788357 seconds |
| ADB commands / LAN connections | 69 / 41 |
| Native word calls / native children | 72 / 10 |
| Native calls during receipt replay | 0 |
| Forced cleanup intervals | 0 |
| Command ownership | All terminal ECHILD, process groups empty, no timeout |

The 36 original finite observations and nine four-word SHA-256 outputs passed. Sequence 17 closed the TCP connection after authenticated acceptance. The retained original receipt was subsequently recovered. After an actual stop of this package and a new application PID, all nine same-ID receipts matched the original full bytes; each replay records `native_reexecuted=false`. The original session deadline was retained. Both active phases independently observed the same package UID in TOP state, and stop cleared the finite visibility flags without dismissing keyguard.

Before and after native entry, the full 40,472-byte business payload was read and compared; installed APK and ELF complete readback also matched. The original runtime ownership, CPU and address-space limits, allocation/release records, and 16 KiB device page checks remain in the private originals and projected native records.

## Complete artifacts

- Build archive: 834819 bytes; SHA256 `e7d05467508e5fba2118436cd871f708d1181104795cbf94d6184fe0d4d082b2`.
- APK: 57897 bytes; SHA256 `1607581ee79d08e6357689e45861376e5c2c1694a8492d000ebb2392c2da90ea`.
- Final ELF: 67992 bytes; SHA256 `275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0`.
- Fresh AArch64 object: 44680 bytes; SHA256 `b3e80b5133a3d98e199a89506581d0fc97035e02945a447ddd8d946993824fb3`.
- Loaded business payload: 40472 bytes; SHA256 `697a9eb3e8d951e817b2bdb44bb4e8e2676fdf2df2da70c573ca7286928f8fe2`.
- Fresh emission receipt: 10851 bytes; SHA256 `44ddd8517333cb2c44b7fd88234697ea039215a154c52251e594f97c19371a83`.
- Device RESULT.json: 1771862 bytes; SHA256 `162ad5fcaf6a60a8f482d18c6bab09d62894c5dd15da0bfb49ce00b3b5cc2455`.

The complete private device report is `/home/qq/hia-android-direct-3b9a3c44/qualification-public-f643/RESULT.json`. The public projection `PUBLIC_EVIDENCE.json` is 94,221 bytes, SHA256 `06c25f947d18a5d06a64da5494c73c88f66e1673b9fb7e24f58bcbe93c04483b`. Its nine full digest and same-ID receipt pins, original build command streams, terminal command records and original loaded-payload hashes are individually retained. `OWNER_TERMINALS.json` preserves authoritative owner states without launch nonces. `project-public-evidence.py` is the actual projection source.

An auxiliary collection script initially selected the file-observation module instead of the device-receipt JSON reader and exited 1 (`1a24c924d96-e37d-149fe`). That failed owner and complete stderr are retained. A new read-only admission (`1a24c9302e1-e37d-14a01`) used the product's correct reader to verify the same already created archive. The 14-command build was not rerun; no business request or failed installation was retried.

## Preserved earlier evidence and open scope

The previous private-source passes at `0aa5af6aaf98243efed4878e670402d3b8d89354` and `1e5a879e24017c3313624799819640a0db1ea8b5` remain separate. The earlier current-package report remains **UNKNOWN**, SHA256 `7ab4e085f375d83fbdb4f6e06d5ba819c163b192f9de30a6ca459fec8cc9a001`; its request was not resent after its deadline. Historical v9 UNKNOWN evidence is untouched.

This pass establishes finite direct AArch64 business execution, actual native three-module input, bounded foreground Activity behavior, physical LAN disconnect recovery and application-process restart for the new APK. It does not establish Android self-hosting, a common F/D installation, alternative machine-image adoption and rollback, OS reboot recovery, a background-service platform, or iOS physical installation and LAN recovery. The earlier separate zero-business 600-second natural-expiry observation belongs to the private `.currentvisible` source; this public observation did not repeat that additional expiry gate.
