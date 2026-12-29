# Android arm64 scalar calls through Bionic and JNI

One physical arm64-v8a USB development device running API 36 executed the
same 11 scalar objects in four phases. The producer was a clean checkout of
[c075072](https://github.com/TrillionniumFoundation/Hepta/commit/c075072bad3ac3f5d8034fe82f4987a2dbe0c660).
The experiment harness is separate from that producer.

| Launcher | Phases | Calls | What was observed |
| --- | ---: | ---: | --- |
| `dalvikvm64 -Xcheck:jni` | 1 | 868 | Java called the shared library through JNI |
| Native PIE linked for `/system/bin/linker64` | 2 | 1,736 | Bionic loaded, closed, reopened and closed the library |
| `app_process64` | 1 | 868 | A separate shell ART process called the same JNI methods |

All 3,472 calls matched the reference values. There were 868 distinct
cases, including unsigned width normalization and modular arithmetic.
Each phase read back the 11 function bodies before and after calls and
checked private readable, executable, nonwritable mappings. The shared
library rejected out-of-range text and case indices. The Bionic caller
checked loaded and unloaded state with `RTLD_NOLOAD`. All three processes
returned zero with empty stderr. The operator compared local and device
file hashes, rechecked the original USB transport, boot and build, removed
the test files and confirmed that their private directory no longer existed.

This establishes a finite integer workload under the Android shell user.
It gives no evidence of an APK install, app sandbox or Activity lifecycle,
iOS execution, whole-platform compatibility, a proof of all ABI rules,
or a speed advantage. The host generated HIA objects. Clang, Java and D8
provided the consumer and loader, with no HIA optimizer involved.

## Evidence and offline replay

[inputs.json](inputs.json) records the eleven CLI objects and consumer
inputs. [binaries.json](binaries.json) records the NDK and D8 output
hashes. [result.json](result.json) includes hashes of the original three
output streams. The four complete result bodies were identical.
[observed.stdout](observed.stdout) retains one copy of the measured 890
lines, excluding the final process record. Raw logs, the device binding
and binaries remain private. Offline replay verifies the retained body,
object bytes, inputs, current experiment sources and parser controls.
It cannot establish a new device observation.

Use Python 3.11 or newer. Set `PRODUCER` to the absolute path of a
separate clean checkout of c075072. Run from this experiment directory.

```sh
python3 -IB tests/audit.py "$PRODUCER"
```

## Reproduce on an authorized development target

Use a new private work directory outside the producer checkout. The first
command rebuilds each portable HIA assembly input through the public CLI
and compares the result with emission from verified Core. Transfer the
resulting `inputs` directory unchanged to the Mac build host.

```sh
python3 -IB prepare.py "$PRODUCER" "$WORK"
cmp inputs.json "$WORK/inputs.json"
```

The recorded Mac build used Android NDK 28.2.13676358 targeting API 26,
SDK platform 34, build-tools 34.0.0, D8 8.2.2-dev and javac 17.0.7.

```sh
cd "$WORK/inputs"
bash build.sh "$ANDROID_SDK_ROOT"
```

Transfer only `classes.dex`, `libhiascalar.so` and `reopen` to an
ordinary private binary directory on the Linux operator. Compare all
three SHA-256 values to the independently reviewed manifest before
running. Other tool versions may change the binary identities and
require a new reviewed manifest and digest.

Use the same pre-observed private tool and device manifest as the
[Android scalar qualification](../../tools/qualify_hia_android_arm64_scalar.py).
One previously authorized USB device and a running ADB server are
required. The test creates one random private directory under the
Android shell temporary directory. It does not install an application
or pair devices. From the experiment directory on the operator run

```sh
python3 -IB qualify.py "$PRODUCER" "$BINARY_DIR" binaries.json \
  6e620f7c7e308d482005ef4b467725600d3c88966b9beab93b32dd8988ab995d \
  "$TOOL_DEVICE_MANIFEST" "$FRESH_OUTPUT"
```

If the transport or boot changes, the observer stops before issuing
cleanup operations against an unrecognized device. In that case the
operator must confirm ownership and review the recorded private path.
