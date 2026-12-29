# Android produces Mach-O objects for a real Apple Silicon Mac

A physical Android ARM64 phone built eleven Mach-O object files with its
published HIA object-container executable. A Linux x86-64 run reproduced
each file byte for byte. The Mac linked the original files from the phone
with the repository's C and assembly observers, launched the resulting
native arm64 program twice and verified **868 cases per launch**. Both
sets of return vectors matched the two Android runs and the Linux
integer comparison.

| Target | Programs | Integer results checked | Evidence |
| --- | ---: | ---: | --- |
| Android API 36, arm64-v8a | 11 | 1,736 | [Device observations](result/phone/results.json) |
| Linux x86-64 | 11 | 868 | [Native comparison](result/linux/linux.json) |
| Apple Silicon, macOS | 11 | 1,736 | [Two observer runs](result/mac/mac.json) |

## From one instruction sequence to two platforms

The [earlier Android execution](../hia_a64_link_delivery/README.md) runs
in full. The phone then reads each original instruction sequence from
the ELF64 file made by its encoder queue. It invokes the same delivered
`arm64_object_container` again, using command 2 and the existing
4,104-byte cursor convention. The [device plan](result/phone/schedule.json)
binds all eleven input and output identities. Both plain and audited
Mach-O production agree with the public macOS scalar emitter. No
executable, object file or target function text was sent to Android.

After the private phone tree was removed, Linux reconstructed both
device streams and checked all 48 inert phone outputs. It independently
ran the original HIA container as x86-64 code, then packaged **the
actual phone files** along with the exact public observer and validation
sources. The [Mac runner](mac_observe.py) checks the object identities,
their text ranges, the schedule and the original observer sources before
building the observer in a private directory.

The original C and assembly observer objects contained **221 Mach-O
relocations** in this build. Twenty-two external references named the
eleven HIA functions, two references per function. The Apple linker
resolved those references during the native build. The eleven scalar
function objects themselves have zero relocation entries. This run
does not qualify a HIA Mach-O linker.

The repository's original validator checked the linked text, the actual
loaded bytes and the complete read-execute mappings before and after
each run. It checked the full return in x0, preserved x18 and x19 through
x29, and a restored, aligned stack pointer. The retained receipt stores
vector and observer digests and omits raw addresses. The observer
does not check floating-point or SIMD registers.

The [phone trace](result/phone/trace.json) counted one Python entry,
60 Git reads and 74 ADB calls. The 108 input files contained 1,177,454
bytes. Reconstruction verified the full 2,948,143-byte cold stream
and 71,588,189-byte workload stream. Both physical working directories
were removed. The Mac used its existing command-line compiler and SDK.
No service, installation, Xcode preference or device pairing was changed.
This is a macOS result. iOS and application packaging remain unverified.

## Reproduction

The offline checks verify the previous experiment, the Android to Linux
to Mac handoff and the two Mac receipts. The tests reject 159 mutations.

```sh
python3 -ISB check_darwin.py
python3 -ISB test_darwin.py
```

Use the [preceding isolated source export](../hia_a64_link_delivery/README.md#reproduction)
on Linux x86-64. The offline replay reconstructs the physical observations,
reruns the Linux comparators and re-creates the exact Mac input package.
It does not launch Apple code.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_darwin_delivery" "$S/experiments/"
cd "$S/experiments/hia_a64_darwin_delivery"
python3 -IB replay_darwin.py "$ROOT" "$M3"
```

For a new physical session use the reviewed seed, a manifest bound to
the authorized phone's current boot and fresh private output paths.

```bash
python3 -IB trace_darwin.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/darwin-phone"
python3 -IB darwin_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/darwin-phone" --out "$OUT/darwin-linux"
```

On the authorized Apple Silicon Mac, use the checked `mac_observe.py`
and the unmodified `darwin.json.gz` produced by the Linux step. Compare
the returned transfer and Android identities against `linux.json`.

```sh
python3 -IB mac_observe.py darwin.json.gz
```
