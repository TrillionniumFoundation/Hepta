# Direct iOS arm64 scalar objects for devices and the simulator

Use the hosted CLI with an ordinary new output path and no native helper
selection. Save the following as `increment.hepta`.

```text
hia-asm.v2 hepta.hia.program.v8 portable
fn increment(value:u8) -> (u8) effects() entry(start)
block start(*)
  one:u8 = const 1
  result:u8 = int.add.wrap(value,one)
  ret(result)
end
```

```sh
hia build increment.hepta --backend ios-arm64-scalar-object-hosted --target arm64-apple-ios16.0 -o increment.o
```

The matching API is `hepta.hia_core_api.build_core(document, output, backend="ios-arm64-scalar-object-hosted", target="arm64-apple-ios16.0")`.
The API accepts primitive Core or an already verified program. The CLI also
accepts HIA assembly. Select both the backend and its exact target at the CLI.
The device backend rejects a simulator triple. For the separate arm64 simulator
SDK, use the same source file and select the simulator backend explicitly.

```sh
hia build increment.hepta --backend ios-simulator-arm64-scalar-object-hosted --target arm64-apple-ios16.0-simulator -o increment-simulator.o
```

Use those same backend and target strings with `build_core`. Neither backend
accepts the other target. Both reject existing files, compiler manifests,
machine plans and native helper selections. The default build stays on Linux x86-64.

The shared Apple lowerer rechecks primitive v8 and accepts one effect-free
function, one block, zero through six parameters, one result, types u8/u32/u64
and up to 64 constants or wrapping add/subtract/multiply operations. The object
uses Apple's arm64 register calling convention within this domain. The lowerer
leaves x18 and x19–x28 untouched and restores x29, x30 and the aligned stack.
It writes numeric instructions and a Mach-O MH_OBJECT with one export, zero
relocations and LC_BUILD_VERSION for platform 2 on devices or platform 7
on the simulator. Both require iOS 16.0 or later. The object writer emits
the same instructions for each target. No external assembler, LLVM generator
or linker runs during object production.

Run `python -B -m unittest tests.test_hia_ios_arm64_scalar` in the source tree.
The portable checks compare the A64 text with macOS and Android for all eleven
fixtures and inspect both iOS platform identifiers. On a Mac with Xcode, the
iPhoneOS and iPhoneSimulator link tests compile an independent C caller and
compare each linked function with the original HIA instructions. A separate
check requires the linker to reject mismatched objects in both directions.
These SDK checks produce unsigned executables without launching them. They
establish neither simulator execution nor device execution.

Device signing, installation, iPhone execution, app lifecycle, MCP production,
linked-image semantic proofs and ARM compiler selfhosting remain separate.
The existing [NEON scan experiment](../experiments/hia_ios_scan/README.md)
has a distinct input grammar and device qualification record.
