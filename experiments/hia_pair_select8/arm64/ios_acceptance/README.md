# Unsigned arm64 iOS acceptance for the twelve HIA selectors

This builds a UIKit caller for the fixed pure u32 selectors from
[the original matrix](../matrix.json) and [the B3 output](../native12.json).
The compiler builds the test caller and UI. The selector bodies come from
the recorded HIA encoder bytes. This experiment does not extend the public
target list, grant execution rights, deploy anything, or test LAN transport.

## Build with Xcode

Use macOS, an existing Xcode installation with the iPhoneOS SDK, and Python
3.9 or later. Run from the Hepta checkout. Choose a new output directory for
each invocation. No project generator, signing identity or developer account
is required for this build step.

```sh
D=experiments/hia_pair_select8/arm64/ios_acceptance
OUT=$(mktemp -d)
python3 -I -B "$D/build.py" --root "$PWD" --sdk iphoneos --output "$OUT/device"
```

For the optional arm64 iOS Simulator SDK use a separate directory.

```sh
python3 -I -B "$D/build.py" --root "$PWD" --sdk iphonesimulator --output "$OUT/sim"
```

Each successful build writes `report.json` and thirteen unsigned bundles.

| Bundle under the chosen output | Static HIA inputs |
| --- | --- |
| `0000/HIA.app` through `0501/HIA.app` | One complete object per app. All define the same C entry point `calculate`. On iPhoneOS every object must match both original SHA-256 records byte for byte. |
| `suite/HIA.app` | One static archive with twelve distinct symbols. Each object changes only the same-length symbol name from `_calculate` to `_pair_XXXX` relative to its single-selector input. |

The two targets share the twelve instruction sequences. The simulator object
changes the device platform field in `LC_BUILD_VERSION` from 2 to 7 and has
its own digest. Both targets require arm64 and iOS 16.0 or later. Standard
Apple frameworks remain dynamic. There is no HIA dynamic loader or JIT.
The project neither signs nor installs nor launches the apps. An unsigned
bundle alone cannot establish that an iPhone ran it.

## What is checked

- Pin the writer, input program and three evidence files. Recover every
  source and canonical Core graph and require both recorded digests.
  Rebuild each original object with the pinned Mach-O writer.
- Check the object and final unsigned arm64 `MH_EXECUTE` independently.
  Recover each symbol in the read-only executable `__TEXT,__text` section
  and verify the exact twelve bytes. Reject a wrong platform and every
  single-bit change to every leaf in memory. Each target has 2,304 object
  mutations and another 2,304 after linking across the two layouts.
  The build also requires an actual opposite-platform link to fail
  with a platform diagnostic in `0000/wrong-platform.log`.
- Exhaust the three possible unsigned order classes of x and y. For
  `CMP W0,W1` the carry bit means x >= y, and zero means x == y.
  The closed decoder accepts only the six unsigned or equality conditions
  on `CSEL W0` with both argument registers, followed by `RET X30`.
  Inside each class the output is always x, y or their common value.
  These classes cover all 2^64 u32 input pairs. Compare every leaf against
  all twelve Core graphs. Require all twelve diagonal matches and exactly
  40 equivalent and 104 inequivalent ordered pairs, including the diagonal.
  Equivalent selectors can have different bytes. Identity checks are separate.
- The UIKit caller would make 131,328 calls per selector, 1,575,936 in the
  suite. The vectors contain 16 × 16 boundary pairs, all 256 × 256 byte
  pairs and 65,536 deterministic u32 pairs with forced equalities. The UI
  and local console show JSON with the manifest digest, per-key mismatches
  and call count. This is a sample, and the digest identifies test inputs.
  It supplies no device attestation.

## Independent Core and bit-vector replay

For machine-independent review without Xcode, generate the objects in a
fresh directory. A full Xcode output can be checked instead by passing
`--build "$OUT/device"` or `--build "$OUT/sim"` to the same proof script.
Keep the entire build directory for that replay.

```sh
python3 -I -B "$D/build.py" --root "$PWD" --sdk iphoneos --objects-only --output "$OUT/objects"
python3 -I -B "$D/prove.py" --root "$PWD" --build "$OUT/objects" > "$OUT/proof.json"
```

The second command needs a Python environment with the repository's HIA
dependencies and Z3. It reassembles each source with the original assembler,
compares the canonical bytes and checks the actual object or linked leaves
using [the independent bit-vector model](../pair12_model.py). The inputs
are arbitrary 64-bit argument registers, including the high halves.
Each SAT result includes a witness. All twelve diagonal disagreements
must be UNSAT. The proof covers return values for this finite three-word
profile under the model. It does not prove the SDK, UI, loader, ABI
environment, hardware, general HIA programs or arbitrary memory safety.

## Offline regression

On a Linux host with Python 3.9+ and a C11 compiler run the following.

```sh
python3 -I -B "$D/test_ios.py" --root "$PWD"
```

Optionally append `--lld /path/to/rust-lld` for a multi-flavor LLD with a
Darwin driver. That test makes 26 synthetic unsigned executables for parser
coverage and never runs them. The other tests include all 132 wrong original
object identities, rejection of unmodeled instructions and an intentionally
incorrect C stub. Host stubs exercise the caller's success and failure paths.
Only native execution on the intended device can establish device behavior.

## Observed SDK results

Apple Clang 21.0.0 (clang-2100.5.3.3) built both targets twice on
Apple silicon with SDK 27.3. The decoded reports matched between builds.
The linked files from the second build were transferred to a separate
Linux verifier along with their property lists, archives and exact reports.
The verifier regenerated the input objects and Core graphs locally, checked
the bundle and archive bindings and ran Z3 4.15.4 on the linked bodies.

| Target | Linked bundles | Per-target query results |
| --- | ---: | --- |
| [iPhoneOS](iphoneos.json) | 13 | [12 required diagonal equalities, 40 equalities overall and 104 distinct pairs with witnesses](proof-iphoneos.json) |
| [Simulator SDK](iphonesimulator.json) | 13 | [Same counts on the simulator platform](proof-iphonesimulator.json) |

Both SDKs refused the opposite-platform link. Each build also rejected
2,304 modified object bodies, 2,304 modified linked bodies, 24 incorrect
object platforms and 13 incorrect executable platforms. All five host
unit tests passed with the Mach-O LLD fixtures enabled. The public JSON
records contain summaries and witnesses. Rechecking final file identity
requires the original linked bundles. No app was signed, installed or run.
Neither Mac had an available iOS simulator runtime during acceptance.
A physical iPhone run remains open.
