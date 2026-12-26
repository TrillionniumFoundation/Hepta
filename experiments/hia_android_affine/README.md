# Android arm64 JNI experiment

The only admitted input is the checked-in
`examples/hia_program/portable_scalar.hepta` with its pinned digest. The Java API
`org.hepta.scalar.NativeAffine.affine(int, int, int)` uses the same 32 bits as the
three HIA `u32` parameters and result. Its contract is
`(x * gain + bias - 1) mod 2^32`.

## Reproduce offline

Use Linux x86-64, Python 3.11+, the repository's normal Python dependencies,
pyelftools 0.32, Unicorn 2.1.4, a JDK with the compiler module and Java 8
bytecode support, a host `cc` linker driver, and a GNU-flavor LLD that supports
AArch64. Set `PORTABLE_SCALAR_LLD` to an absolute `lld` or `rust-lld` path
when `lld` is absent from PATH. Run from the repository root with a fresh
output path.

```sh
python -m unittest -v experiments.hia_android_affine.test_aar
python experiments/hia_android_affine/aar.py --output hia-affine.aar
```

The optional experiment runs only the example in this trusted checkout. It
invokes installed tools, loads a new Linux library in a local JVM and writes a
new AAR after checks pass. It does not fetch dependencies, sign an APK, call
ADB or change worker configuration. AAR bytes can depend on the JDK and linker.
The checked-in observation used OpenJDK 21.0.13.1, LLD 20.1.8 and GCC 14.2.0.
CPython 3.12 and 3.14 gave byte-identical archives on that toolchain.

## Scope of the evidence

1. The existing portable builder checks one source and Core identity across
   object targets. The Android and Linux x86-64 objects pass unchanged into
   separate link commands. Two fixed JNI adapters shuffle register arguments,
   call the exported HIA function and restore the caller's frame. These
   adapters are handwritten instruction encodings emitted through the existing
   ELF writers. The HIA backend supplies the arithmetic instructions.
2. The AAR contains a Java 8 `classes.jar`, a manifest, a consumer keep rule
   and `jni/arm64-v8a/libhia_affine.so`. The Android shared object exports
   only the JNI symbol. Checks bind its dynamic entry and executable load to
   the exact relocated bridge followed by the original Android HIA body.
   Load segments respect 16 KiB alignment and the stack is non-executable.
3. Unicorn executes the linked arm64 JNI entry with unused register bits
   populated. A real Linux JVM uses the same JAR through `System.loadLibrary`
   and the separate x86-64 library. Both lanes agree with the Core VM and an
   independent modular arithmetic expression on 41 vectors. Both lanes also run
   the four checks used by the example Activity.
4. Negative tests change source identity, adapter instructions, call target,
   HIA body, dynamic symbol, page alignment and JVM output. Publication to an
   existing path is refused.

## Android app follow-up

The sample Activity is source only. In a disposable Android application
project with a locally installed SDK and cached Android Gradle plugin, copy
`hia-affine.aar` to `app/libs/`, `demo/AndroidManifest.xml` to
`app/src/main/AndroidManifest.xml`, and `demo/MainActivity.java` to
`app/src/main/java/org/hepta/affinedemo/MainActivity.java`. Use this module
configuration with the project's existing compile SDK, target SDK and plugins.

```kotlin
android {
    namespace = "org.hepta.affinedemo"
    defaultConfig {
        applicationId = "org.hepta.affinedemo"
        minSdk = 23
        ndk { abiFilters += "arm64-v8a" }
    }
}
dependencies {
    implementation(files("libs/hia-affine.aar"))
}
```

Use the project's offline build and authorized signing process. Check the
final APK ABI and alignment separately. On an authorized arm64 Android device,
launch the Activity and check for `HIA affine = 42` after all four checks
return. Record the source, AAR and APK digests with the device ABI, API level
and observed result. The current receipt leaves Android APK build and execution
false. ART loading, Bionic, APK layout, on-device behavior, LAN transport,
other devices and general backend correctness remain outside this experiment.
