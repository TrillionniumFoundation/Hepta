# Experimental iOS 16 ARM64 scalar objects

The Python API below takes an admitted HIA program and returns immutable
Mach-O object bytes. Discovery lists `ios-arm64-scalar-object-hosted` in
`hepta.hia_routes.route_inventory()`. Only this explicit in-memory API is
available. The installed CLI, general `build_core`, MCP producer and public
ARM64 supplied-object proof service retain their prior target sets.

```python
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_ios_arm64_scalar import emit_ios_arm64_scalar_object

source = """hia-asm.v2 hepta.hia.program.v8 mobile
fn increment(x:u32) -> (u32) effects() entry(start)
block start(*)
  one:u32 = const 1
  y:u32 = int.add.wrap(x,one)
  ret(y)
end
"""
image = emit_ios_arm64_scalar_object(assemble_program(source))
print(image.target, image.sha256, len(image.object_bytes), image.exports)
```

## Scope

The shared Apple and Android lowerer requires one exported, effect-free v8
function with one block, zero to six scalar arguments, one scalar result
and up to 64 operations. The admitted types are `u8`, `u32`, and `u64`.
The operations are constants and wrapping addition, subtraction, and
multiplication. The function uses register arguments, a 16-byte-aligned
frame and the Darwin C symbol convention. The lowerer leaves x18 untouched.

The producer writes the existing device layout directly. It checks the
complete text, single external definition, zero relocations, and
`LC_BUILD_VERSION` with platform 2 (iOS device), minimum 16.0, SDK field
zero (unspecified) and zero build tool records. The hosted source snapshot
covers the installed Python package files. This is an object layout check.
It confers no semantic proof, execution authority, or installation receipt.

Run `python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_scalar.IOSArm64ScalarSourceTests`
to render each of eleven portable programs once and pass the same admitted
assembly to five explicit object producers. Linux x86-64 and AArch64 use
the direct ELF producers. The iOS, macOS and Android scalar producers
must emit matching A64 function bytes in their own object layouts.
These controls do not execute ARM64. Simulator, arm64e, Xcode SDK linking,
a signed app, native call results, and install, upgrade and rollback on a
device remain separate qualification steps.

## Optional verification of supplied iOS objects

The experimental Python function
`hepta.hia_arm64_object_validation.validate_ios_arm64_scalar_object`
accepts exact Core JSON bytes and exact Mach-O bytes. It checks the device
platform and consumes the complete supplied function without running the
emitter. Its dedicated result schema is
`hepta.hia.ios16-arm64-scalar-object-validation.v1`.
The regular two-target validator and the installed proof tools keep their
original target sets.

With `z3-solver==4.15.4.0` installed, the example above can continue with
the following check.

```python
from hepta.hia_arm64_object_validation import validate_ios_arm64_scalar_object

core = assemble_program(source).canonical_bytes
result = validate_ios_arm64_scalar_object(core, image.object_bytes)
assert result["ok"] and result["status"] == "smt_validated_not_executed"
```

The [bounded ARM64 model](HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md) checks
that a valid caller state exists. It then looks for a stack fault, an
integer register or SP preservation failure, a return-path failure, and a
full-width result differing from Core. All five obligations must succeed
within one deadline. This model trusts the Python decoder and solver and
assumes a private aligned stack and a valid return address. The result covers
the supplied object only. Linked and loaded bytes, platform execution, the
full Darwin ABI and end-to-end application safety remain outside its scope.

Run `python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_object_validation`
for the common eleven programs, wrong-platform controls and a valid
alternate function body checked against both matching and differing Core.
