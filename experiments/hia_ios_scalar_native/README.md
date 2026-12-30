# Native HIA scalar backend for iOS device objects

Four Linux x86-64 executables built from HIA turn a primitive Core v8
document into one ARM64 Mach-O relocatable object. The host runs the
compiler, the Agent and the four stages. iOS 16 is the object target.
[build.sh](build.sh) builds and exercises all four stages using only
the two G3 executables, checked source, Bash, GNU patch and file utilities.
No Python, LLVM, external assembler, SDK or linker participates in this
sample build. The [audit](audit.py) uses Python and Z3 separately.

## Source and interface

[ios.patch](ios.patch) specializes four files copied from
[hia_bootstrap](../../examples/hia_bootstrap). It leaves the originals
and installed tools untouched. The numbered HIA modules use the private
`selfhost_exec` standard I/O entry. Each runs as a separate process.
The host must stop if a stage fails. It must submit exactly the same
source bytes to admission and packet extraction.

1. `core_admission` checks the Core document and returns empty output
   on success. Only the entry module name changes.
2. `arm64_scalar_packet` extracts the scalar records and the original
   function name from the HIA parser arena. Private packet `HIAIOS01`
   holds the name length in the little-endian u64 at offset 40.
   The name follows the 192-byte header and the 432-byte records.
3. `arm64_scalar_lowering` checks the packet and emits the A64 body.
   It writes the private `HIAA64O1` envelope for command 3 directly,
   followed by the name and instructions. The host never constructs
   or edits either packet.
4. `arm64_object_container` admits only command 3, checks the export
   spelling and reserved names, and writes the whole object with
   `PLATFORM_IOS` 2, minimum 16.0, no imports and no relocations.
   Its stdout starts with the Mach-O header.

The closed corpus has one function, one block, no effects, one result,
zero to six parameters, up to 64 operations, and an export of 1–128
bytes. It covers unsigned 8-, 32- and 64-bit constants, wrapping
addition, subtraction and multiplication. Both seeds share implementation
history. Matching outputs measure repeatability under the pinned inputs.
The host, seeds, private files and process scheduling remain trusted.
The packet interfaces assume inputs from the previous stage.

## Reproduce

Use Linux x86-64 and the G3 directory from the
[private seed build](../hia_seed_release/README.md). It contains
`compiler` and `exec` matching [inputs.sha256](inputs.sha256).
The script checks the inputs, [specialized HIA](sources.sha256),
[binaries](products.sha256) and [sample object](sample.sha256).
It builds each executable twice using the compiler and the Agent's
`assemble` command. The sample [portable.json](portable.json)
is the first canonical portable fixture. A separate Python environment
with the repository dependencies and z3-solver 4.15.4 reproduces the
retained [result](result.json).

~~~sh
set -eu
D=experiments/hia_ios_scalar_native
base=$(mktemp -d)
bash "$D/build.sh" "$REBUILT/service/bootstrap/private/g3" "$base/native"
python -B "$D/audit.py" "$base/native" > "$base/observed.json"
cmp "$base/observed.json" "$D/result.json"
~~~

On two clean builds on one Linux host, all 11 portable fixtures and
three boundary cases matched the [hosted emitter](../../hepta/hia_ios_arm64_scalar.py)
byte for byte. The supplied-object checker discharged five modeled
obligations on each of the 14 objects. All 25 refusals returned the
expected status and empty stdout and stderr. The separate
[device ABI experiment](../hia_ios_scalar_abi/README.md) describes
cross-linking and emulation for the 11 shared objects.

These observations cover the fixed corpus and modeled machine state.
A proof over all programs, the full backend, installed CLI and MCP
delivery, SDK linking, signing, installation and physical device tests
remain open. Simulator, arm64e and general app packaging are out of scope.
