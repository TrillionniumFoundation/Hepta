# Explicit compact AArch64 compiler profile

This profile closes a concrete development blocker: the retained host4 AArch64
compiler emitted a 2,085,056-byte flat compiler, while the ordinary cold owner
admits at most 1,048,576 compiler bytes. The new complete compiler source emits
974,184 bytes under the original one-MiB output and workspace ceilings. Actual
physical Android self-compilation, a changed encoder, and the complete original
finite Core scenarios have been exercised at the explicitly named development
source identities below.

This document does **not** qualify the original common cold owner, GNU AArch64
host gate, installed native distribution, MCP service, or all possible Core
programs. A matching public-commit replay must be recorded separately from the
development executions. No old host4 source, bound, selector, or existing
distribution guard is changed by this profile.

## Retained bounds and source relationships

| Item | Compact profile |
| --- | ---: |
| Maximum HIA source | 1,048,576 bytes |
| Maximum compiler image and produced output | 1,048,576 bytes |
| Compiler workspace | 1,048,576 bytes |
| Functions / blocks / operations | 128 / 1536 / 8192 |
| Complete compiler source usage | 127 / 1535 / 8128 |
| Original appended-function witness usage | 128 / 1536 / 8129 |
| Complete compiler source | 475,855 bytes |
| Actual complete compact compiler | 974,184 bytes |
| Actual compact flat-CLI executable | 975,696 bytes |
| Native CPU / invocation wall | 10 seconds / 20 seconds |
| Address space / stack / file output | 256 MiB / 8 MiB / 16 MiB |
| File descriptors / core dumpability | 32 / disabled |

The independent wire profile permits **one MiB plus a 32-byte four-u64 header**.
That framing allowance does not increase source admission, image output, or
workspace limits inside HIA. The fixed adapter still sets and reads back each
resource bound before accepting input. It uses an RX executable segment,
separate anonymous RW workspace, a nonexecutable stack, and the same checked
three-buffer ABI. Its algorithm is retained exactly; only the named profile
constants and generated module/path differ from the original host4 author.

The new pack-frame magic is `HIAACM01`; an old `HIAAHC04` frame is rejected.
The physical campaign retains the original 31 case identities, including the
appended `f127` witness. The source-overflow input remains one MiB plus one byte
and the original transport-overflow input remains four MiB plus one byte. The
packer-overflow case is evaluated at the new smaller declared output ceiling.
Two additional cases test the compact framing bound and rejection of the old
magic. No old positive case is replaced by the stronger encoder mutation.

## Compact code generation

`tools/hia_selfhost_aarch64_compact_codegen.py` supplies two machine selectors.
All semantic checker, ownership, lifetime, effect and source-admission routines
remain in the complete compiler. The selector source is lowered to HIA and then
executed inside the native compiler; Python does not emit successor A64 code.

`a64_constant` chooses a shortest MOVZ/MOVN initializer plus necessary MOVKs.
It counts zero and all-one halfwords over the full 64-bit pattern. Equal costs
select MOVZ. MOVN complements only its initial 16-bit immediate; subsequent
MOVKs use the original halfwords. The comparison default remains all ones even
after the first MOVN, so later default halfwords are correctly omitted. Zero
and all ones still emit one real instruction.

`mem` uses scaled unsigned 12-bit addressing for aligned offsets 0 through
32760, signed unscaled 9-bit addressing for -256 through 255, and immediate
ADD/SUB for address construction up to magnitude 4095. Larger offsets retain
the original materialize-address fallback. Register 31 has distinct roles:
wide moves and load/store data operands name XZR; address bases and ADD/SUB
address destinations name SP. Tests and the independent decoder keep those
roles separate.

Memory-selector equivalence has an explicit **internal precondition**. The
complete retained author has exactly 29 direct `mem` calls, each with a literal
opcode from `{137, 139, 141}`. The author rejects a dynamic opcode, a new invalid
literal, or a first-class alias of `mem`. Outside that domain the new helper
rejects before emitting bytes; the old helper could emit an address prefix
before reporting failure. No equivalence for those invalid private parameters
is claimed. User-facing invalid HIA and CLI rejection cases remain exercised.

Two source abbreviations make room for those selectors without increasing the
128/1536/8192 limits:

1. Ninety-four adjacent literal `emit4` pairs call one private helper. The helper
   calls the original `emit4` **twice in the same order**. It does not coalesce
   the stores into `emit8`; short-output prefix writes and traps remain owned by
   the original emitter. An independent complete AST expansion restores the
   two original calls and must equal the complete pre-abbreviation AST.
2. The exact one-call wrapper `emit8(o,w,x) -> emit_bytes(o,w,x,8)` is expanded at
   its 67 callsites, preserving argument order. Only that exact definition may
   be removed. The original `emit_bytes` and `emit4` functions remain intact.

The generated report records the complete retained-author hash, unchanged
function-source hashes, the 29-call opcode domain, abbreviation proof, exact
function-name mapping and resource counts. The wrapper remains `f13`.

### Branch and fixup accounting

The source-author relationship retains the original A64 relocation and fixup
functions. `relocation` records the actual byte cursor `get(w,56)` and emits one
four-byte branch placeholder. `fix_all` reads the recorded byte offsets and
actual function/block positions; it computes `(target_position - branch_position)
>> 2`. It does not infer a constant instruction count per materialized value or
memory access. The same retained `emit_bytes` owns cursor updates in both layout
and emission phases. The complete compiler fixed point and original finite
branch/call/recursion/word-memory programs test the resulting variable-size
layout on the physical target. These observations are not a proof over all
possible source programs or all A64 instructions.

## Independent qualification components

The components require complete source/report/artifact pins. Payload and source
reads retain bounded regular-file, no-symlink, single-link admission. They do
not choose an inherited compiler as a fallback. Device effects use a fresh
owner-marked private directory, real `adb shell -T` exit status, a 20-second
native timeout and a 30-second controller timeout. An unknown controller result
is not automatically retried. The successful campaigns check all input bytes
again and verify removal of their own directory.

| Component | Scope and required observations |
| --- | --- |
| `build_hia_aarch64_compact_selfbootstrap` | Fresh Python/ld x86 B0 trust boundary, native x86 B1/B2/B3, HIA cross compiler and HIA packer, compact C0/P0. No physical claim. |
| `qualify_hia_aarch64_android_compact` | 33 physical invocations: complete C0/B1/B2/B3, P1, original appended-function chain, restoration, new program, 12 negative controls. |
| `qualify_hia_aarch64_compact_selectors` | Actual native HIA selector components with complete halfword families, independent instruction-effect decoding and output-preimage checks. Hosted component scope. |
| `qualify_hia_aarch64_compact_codegen` | 16 physical invocations: change the actual `f13` SUB-SP encoder constant from 64 to 80; require D1 != D2 == D3, two-generation restoration and independently executed transformed programs. |
| `qualify_hia_aarch64_compact_abi` | Original 2048-call ABI caller and two deliberate corruption controls; complete raw instruction decoding with pinned LLVM MC, including the embedded HIA images. |
| `qualify_hia_aarch64_compact_finite` | All original 34 Core scenarios are compiled by phone B3 and executed with the original C callers: 354 positive calls, 25 trap processes, two negative controls. |

The finite caller keeps the original Core documents, projected input relation,
C source and linker-script bytes. Rendering the verified Core as HIA assembly
is source serialization; the output-mode module is explicitly selected as
`selfhost_elf`. Only the actual phone HIA compiler emits each Core object.

Host Clang constructs the independent C caller and resource-entry assembly;
LLD performs the final test link. The sole C preprocessing change renames its
unique `_start` definition to `hia_finite_caller_start`. The independent `_start`
shim sets and reads back the original resource bounds and disables core dumping
before entering that unchanged caller body. This host test instrumentation is
reported separately from target HIA code generation. It is not a claim that
LLD or Clang is part of the HIA machine-code backend.

The finite qualifier compares the submitted shim's complete bytes with
`tests/hia_aarch64_compact_finite_entry.S` in the admitted clean source tree,
in addition to its explicit SHA256. Both paths are checked again after the
campaign. An altered shim with its own correct hash is rejected before host
construction or device execution. The earlier development replay used those
same committed shim bytes; its older observer record is retained unchanged.

The new environment reader permits root-owned system-library hardlinks only
when group/other cannot write the file, and pins the full inode/link/mode/time
tuple and bytes before/after. This exception only captures actual host tools
and their `ldd` dependencies. It is never used for HIA inputs, predecessor
reports, source manifests, compiler images or private payload artifacts.

Android shell status 133 records the expected BRK/SIGTRAP termination in this
transport. It is not relabeled as a GNU Linux `wait` result of -SIGTRAP. Positive
results and both negative controls must match their exact original stdout and
allocator counters, so merely returning a nonzero status cannot pass.

## Retained development observations

These rows identify development executions and must not be transferred to a
later public source commit. Complete original reports and streams are retained
privately; public summaries may omit device serials and private filesystem paths.

| Development identity | Observation |
| --- | --- |
| `766569e6bfa4148cd11c553893c41f6eb82ac7c7`, tree `21c057ccffcba2d555c46d477c499716bc4017fc` | Fresh seed construction and all 33 physical bootstrap invocations passed. C0/B1/B2/B3 are 974,184-byte flat images, SHA256 `599a50826ecbaa913ad2d77b49c759590e3b53f9e0aec750ac3bb63369c6bc1f`; wrapped executables are 975,696 bytes, SHA256 `50d20cb9b31590875f084dcff5e96f0bc2eb4c14cdb62d6ae42fdef844028ed6`. |
| Same frozen compiler source; separately pinned external development observer | All 16 real encoder-mutation/restoration invocations passed. Report SHA256 `9010281855864c5f1e7c70438ff092742bbc5e9dcb9279f6b1a1284e5dc3d491`. |
| `789061b2c078031a380794c054bf252d6f9bf729`, tree `498119d3f9ec0be96f1a385041194b40a5e662a5` | Twenty actual native selector-component batches passed: 525,936 constants, 9,216 legal memory combinations and 144 outside-domain invalid-opcode controls. Four invalid decoder controls were rejected. |
| Frozen `766569e6...` compiler and a separately pinned finite observer | All 34 original scenarios passed in 68 physical invocations: 34 actual phone Core compilations and 34 executions. Report SHA256 `0c5a1c8798bd60817dcc5c1c6a4085aa3e18da98b7a33ae5294f246554b281bd`. |

The constant matrix includes every 16-bit value in every halfword position
against both zero and all-one backgrounds, 1296 composite patterns, and 352
register/width-boundary combinations. It covers one-, two-, three- and
four-instruction materializations. The decoder independently enumerates all
eight MOVZ/MOVN initial-halfword choices to establish minimum length; it does
not call the HIA selector to calculate an expected encoding. This finite
matrix is not exhaustive over all 2^64 constants.

Earlier rejected development work remains distinguishable: the first author
exceeded the block limit, the next version left no spare function/block for the
original marker, and the first finite execution attempt stopped before any
device invocation because a system library failed the strict artifact reader.
None of those failures is overwritten or converted into a passing record.

## Remaining product owners

The size blocker is closed for this explicit bounded compiler profile. Common
cold and installation require further implementation and new qualifications:

- `hia_native_cold_admission` still requires the original 1107-byte native
  observer and complete sixty-phase catalogue under the original 180+3-second
  budget. The compact physical campaigns do not replace that catalogue.
- `hia_selfhost_native_observer.invoke` still admits only the flat x86-64
  transport. A target-native A64 observer and matching receipt/capacity/trap
  protocol are needed before the same complete cold phases can run on A64.
- `build_hia_native_distribution` still selects Linux x86-64 frontend/bootstrap
  directories, x86-64 wheel tags and an explicit Linux x86-64 host guard. Those
  existing guards are unchanged. A complete target-specific owner must build,
  install, verify and rebuild the full product set before A64 installation can
  be declared qualified.
- This compact profile has not yet qualified the complete Core-JSON delivery
  binary or installed native MCP graph. The earlier host4 Core-JSON results are
  separate evidence and are not inherited here.

Neither a smaller image nor these correctness controls establish a universal
performance advantage over Rust/C++, complete ISA proof, or absolute safety.
Those are different claims with different evidence requirements.
