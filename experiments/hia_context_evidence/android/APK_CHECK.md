# Final APK layout check for the arm64 HIA affine demo

Use Python 3.11 or later. The checker uses only the standard library. From
this directory, run it on the final standalone APK produced by your Android
build, after all packaging steps.

```sh
python -I -B check_affine_apk.py /path/to/final.apk
```

Exit status 0 prints a JSON report with the digest of the exact APK bytes,
the native library digest and the actual ZIP payload offset. A rejected input
exits nonzero. The script never extracts, loads or installs an APK.

## Accepted layout

- One ordinary ZIP directory on one disk. The demo limits are 128 MiB on disk,
  8 MiB for the directory, 16,384 entries, 32 MiB per expanded file, and
  256 MiB expanded in total.
- Unique canonical entry names, matching local and central names, flags,
  compression methods, sizes and CRCs. Stored and DEFLATE entries may have
  data descriptors. Declared entries must fit before the next local header
  or the directory. Stored file payloads have at least 4-byte alignment.
- Binary XML and DEX header markers in `AndroidManifest.xml` and
  `classes.dex`. The checker does not parse the manifest tree or bytecode.
- One native payload at `lib/arm64-v8a/libhia_affine.so`, stored without
  compression, with the first ELF byte on a 16,384-byte boundary. The digest
  must match the reviewed Android ELF from Hepta commit
  `3f622aba742181d329ff87e59e1868bad097c658`, recorded in
  `experiments/hia_android_affine/observation.json`. This binds the APK to
  the exact JNI entry, HIA instructions and ELF load segments already checked
  by that experiment. The APK path starts with `lib/` while the intermediate
  AAR uses `jni/`.

The scope is the single-library demo. Split APKs, bundles, other ABIs, extra
native libraries, compressed native packaging and stripped or relinked
variants fall outside it. Android Gradle Plugin can strip symbols during
packaging. To preserve the reviewed bytes and request direct mapping in the
demo app module, use a 16 KiB capable toolchain such as AGP 8.5.1 or later
and configure the app's Kotlin DSL as follows.

```kotlin
android {
    packaging {
        jniLibs {
            useLegacyPackaging = false
            keepDebugSymbols += "**/libhia_affine.so"
        }
    }
}
```

Where installed, also run `zipalign -c -P 16 -v 4 /path/to/final.apk`.
Use a separate authorized process for signature checks and installation.
The checker ignores gaps outside indexed entries, including any APK signing
block. A successful layout result alone cannot establish Android package
validity, application identity, linkage from DEX, ART or Bionic behavior,
device execution or LAN support.

## Reproduce the controls

Keep the experiment's `hia-affine.aar` in this directory or set
`HIA_AFFINE_AAR` to its path. The controls use the real native payload
from that archive. The ZIP structures around it contain synthetic header
markers only and are removed after the tests. They cannot run as Android apps.

```sh
python -I -B -m unittest discover -s . -p 'test_affine_apk.py' -v
```
