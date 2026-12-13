# Native HIA ARM64 scalar object pipeline

`hia-arm64-scalar-object TARGET` accepts one Core JSON document on standard input
and emits the complete object on standard output. The two closed target names
are `aarch64-linux-android` and `arm64-apple-macos13`.

The executable is a Linux x86-64 ELF containing five HIA-compiled owners:
current Core admission, scalar packet/name construction, whole-function ARM64
lowering, container-input validation, and ELF/Mach-O construction. The HIA
packer emits its syscall carrier through the existing structured x86-64
encoder. Its carrier is authored in HIA; it is not a captured assembler blob.
The produced program needs no Python, external compiler, assembler, linker,
shell, or child process. This is cross-compilation, not ARM target execution.

## Domain and failure behavior

The retained scalar domain is program v8, one function and one block, unsigned
u8/u32/u64 values, zero through six parameters, and one through 64 operations.
The function name contains 1–128 ASCII identifier bytes. Raw input is bounded
at 8 MiB. The existing 70-slot, 560-byte frame and 2,464-byte text limits remain
unchanged. Core admission executes before any downstream lowering.

No object is published on admission, packet, lowering, or container refusal.
Exit statuses are 0 for success, 2 for rejected input, 3 for the input/output
space boundary, 4 for an I/O failure, and 64 for an unsupported argument list.
The stdout write loop retries interrupted system calls and handles partial
writes. An output-device failure can occur after a partial successful write;
callers that need a file transaction must stage and commit the returned bytes.

The container-input owner checks full 64-bit fields, lengths, reserved words,
identifier bytes, metadata padding, text/frame alignment, and the untouched
lowerer-output tail before writing its result. It does not treat an arbitrary
header or a truncated length as successful lowering.

## Current actual execution evidence

On 2026-12-13 the complete gate
`tools/qualify_hia_arm64_pipeline.py` passed on the AI MAX Linux host, in
`/home/qq/hia-continuation-6945/arm-pipeline-native-r1`.

| Observation | Actual result |
|---|---|
| Fresh B1/B2/B3 compiler images | All 646,696 bytes; SHA256 `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03` |
| Complete pipeline executable | 878,051 bytes; SHA256 `b500dc0b2232e43a69810b997a8e510e02c786c10b44944d2ebf219076f75bd5` |
| Complete packer replay | Native-produced bytes equal independent HIA VM carrier plus the five actual images |
| Original-bound source/native gate | All 6 declared tests passed, zero skips; 8.967 seconds within 180 seconds |
| Actual process observations | 44: 22 exact successful objects, 14 input refusals, 1 input-space refusal, 7 argv refusals |
| Process ownership | Every invocation completed cleanup with kernel ECHILD; no descendant was killed |
| Runtime process trace | Each invocation, with empty PATH, executed only the produced pipeline ELF |
| Terminal inputs | Complete source, compiler, packer, executable, and five embedded images unchanged |
| Report | 19,022 bytes; SHA256 `eb539bc412389342b3dc486c7fe17f95b65cab212e309b9a472dccb3eabedfbd` |

The local scratch run preserved its failed trace observations: that host denied
`PTRACE_TRACEME` before the target ran. The complete unchanged trace gate was
then executed on the AI MAX host, where tracing is available. The observation
adapter uses a declared pre-trace exec wrapper only for the empty-argument
control; it does not change the existing process owner's argument contract.

The qualification bootstrap explicitly exposes its development Python B0
boundary. Component success does not qualify a new cold source generation,
installed package, Worker lifecycle, execution on Android/macOS, or the whole
native rewrite. Those flags remain false in the result.

## Native release construction

`tools/generate_hia_arm64_pipeline_release.py` authors the complete
`release_stage_arm64_scalar.hiastd` recipe. The native release DAG captures all
its input owners, compiles each twice, compares the actual complete images,
packs the executable in HIA, independently compares every resulting byte,
recaptures all source inputs, then publishes `hia-arm64-scalar-object`.
Catalog registration and installed-package qualification must use the new
complete source authority; the previous 1,890-source release has no authority
for this new product.
