# iOS 16 device scalar objects

The standalone Python API emits a single ARM64 Mach-O object for
`arm64-apple-ios16.0`. The input is the same explicit primitive Core v8
accepted by the [macOS](HIA_DIRECT_ARM64_SCALAR.md) and
[Android](HIA_DIRECT_ANDROID_ARM64_SCALAR.md) scalar routes. The common
`hia build` CLI and installed MCP producer lists retain their existing targets.
This API is separate from the [iOS NEON scan experiment](../experiments/hia_ios_scan/README.md).

## Build and check

Run from the source checkout. The following example selects one member of
the existing eleven-program portable scalar workload. Both output paths
must be new.

```sh
python -B - <<'PY'
from pathlib import Path
from hepta.hia_ios_arm64_scalar import build_ios_arm64_scalar_object
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures

source = canonical(fixtures()[0]["document"])
with Path("portable.core.hepta").open("xb") as stream:
    stream.write(source)
report = build_ios_arm64_scalar_object(source, "portable.ios.o")
print(report["target"], report["artifact_sha256"])
PY

# Requires z3-solver==4.15.4.0
python -B tools/check_hia_arm64_scalar_object.py \
  --source portable.core.hepta --object portable.ios.o \
  --target arm64-apple-ios16.0 --output ios-proof
```

`ios_arm64_scalar_object_profile()` describes the limits. For an in-memory
object use `emit_ios_arm64_scalar_object(verify_program(source))`.
The builder itself uses Python for admission, direct A64 encoding, the
Mach-O container and verified publication. It refuses selected native
helper manifests. It invokes no external compiler, assembler or linker.

## Scope

* One effect-free public function, one straight-line block and one result.
  Up to six unsigned register arguments and 64 operations. Types are
  `u8`, `u32`, `u64`. Operations are `const` and wrapping add, subtract and
  multiply. Calls, memory arguments, floating point and SIMD are excluded.
* The scalar lowerer uses x0–x5 for inputs, preserves x18, constructs a
  frame record and normalizes narrow arguments and the value returned in
  x0. Local slots use at most 560 bytes in addition to the saved FP/LR pair.
* The independent object reader requires `CPU_TYPE_ARM64`, subtype 0,
  `MH_OBJECT`, platform 2, minimum OS 16.0, one underscore-prefixed
  public symbol covering the text, no imports and no relocations. The
  simulator, arm64e and macOS are different targets.
* The [standalone validator](HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md)
  separately consumes the exact supplied bytes. Its five SMT checks cover
  a satisfiable caller precondition, modeled stack safety, integer state
  preservation, normal return and result equivalence. A successful result
  has status `smt_validated_not_executed`.
* SDK linking, signing, installation, device execution, runtime mappings,
  full ABI conformance, LAN transport and application delivery remain
  outside the result.

## Regression tests

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_ios_arm64_scalar.IOSArm64ScalarSourceTests
python -B tools/run_hia_unittest_gate.py tests.test_hia_ios_arm64_scalar.IOSArm64ScalarProofTests
```

The source tests emit each of the eleven unchanged programs for Linux
x86-64, Linux AArch64, Android ARM64, macOS ARM64 and iOS ARM64. They
compare Core identities and symbols across all five, then check that
Android, macOS and iOS share the same scalar instruction bytes. The two
Apple objects differ only in the platform and minimum OS fields. The
proof tests require the pinned solver, validate the eleven iOS objects
and check a changed result against its original object.
