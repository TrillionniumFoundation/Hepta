# Finite A64 object containers owned by HIA

## Scope

This separate opt-in API composes two operator-selected HIA components. The
existing A64 encoder owns instruction bytes. The new object-container component
owns every ELF64 or Mach-O header, section record, symbol record, string-table
byte and padding byte. Both images run on Linux x86-64 LP64 and must name the
same compiler SHA256. The returned object targets Android AArch64 or macOS 13
arm64; this is not an ARM-hosted compiler.

Python still owns Core admission, one-block SSA and stack-slot traversal,
typed packet marshaling, file custody and publication. Neither component is
automatically selected by the ordinary CLI, MCP worker, default producer or
wide Linux AArch64 backend. Whole-backend self-hosting, target execution,
machine refinement and loaded-Python correspondence remain false in the
profile and receipt.

This implementation is a newly authored candidate based on a published source
commit. It is not a recovery of the unavailable earlier local container
worktree, and none of that worktree's qualification results belong here.

## Public API and selection

The public module is `hepta.hia_arm64_scalar_native_object`.

- `arm64_scalar_native_object_profile(target)` returns detached discovery.
- `emit_arm64_scalar_object_with_native_owners(program, *, target,
  encoding_manifest, encoding_manifest_sha256, container_manifest,
  container_manifest_sha256, machine_plan=None, foreign_buffer_exports=())`
  accepts an immutable current primitive VerifiedProgram.
- `build_arm64_scalar_object_with_native_owners(document, output, *, target,
  encoding_manifest, encoding_manifest_sha256, container_manifest,
  container_manifest_sha256)` admits Core and publishes to a new path.

The exact targets are `aarch64-linux-android` and `arm64-apple-macos13`.
The Core profile remains primitive v8, one function and block, one unsigned
u8/u32/u64 result, at most six parameters and 64 operations, and only constants
plus unsigned wrapping add, subtract and multiply. It has no effects, imports,
calls, relocations, machine plans or foreign-buffer exports. Public function
names retain the existing Core identifier and reserved-export checks.

Each supplied SHA256 is the SHA256 of the **manifest's original bytes**.
Each exact manifest binds schema, source SHA256, image path, image SHA256 and
compiler SHA256. The components reject mismatching compiler identities before
either native byte-producing call. Every selected manifest, source and image
is checked again during emission and publication. The package Python-source
snapshot covers the newly introduced bridge and API.

Nonempty ambient `HEPTA_HIA_*_MANIFEST` selections are rejected, never cleared
or replaced. An active pinned worker scope does not gain a registered helper
or permission to load these images.

The build entry rejects an existing output and an already resolvable symlink
parent before creating directories. It rechecks before and after directory
creation and uses the existing verified publication/withdrawal mechanism.
This remains ordinary trusted local filesystem custody, not a claim of
eliminating all concurrent filesystem or CPython assumptions.

## Strict native build

Both official builders consume the same compiler and the same completed
current-source cold report:

~~~sh
python -B tools/build_hia_arm64_encoding.py \
  --compiler /absolute/qualified/compiler.bin \
  --cold-report /absolute/qualified/cold.json \
  --output /absolute/new-encoder

python -B tools/build_hia_arm64_object_container.py \
  --compiler /absolute/qualified/compiler.bin \
  --cold-report /absolute/qualified/cold.json \
  --output /absolute/new-container
~~~

They delegate to the original `build_hia_json_preflight.build` admission.
That admission retains all eleven cold checks, B1/B2/B3 equality with the
selected compiler, the complete current source contract, input readback and
the original build limits. A component image or a development selection alone
is not an exact-source cold qualification.

The source is `examples/hia_bootstrap/arm64_object_container.hepta`.
Its manifest schema is `hepta.hia.arm64-object-container-native.v1`.
The public object profile is `hepta.hia.program.arm64-scalar-native-object.v1`.

## Private raw byte ABI

The existing six-argument byte ABI receives three nonoverlapping,
caller-owned buffers: immutable source, mutable output and mutable workspace.
They must be valid process memory for their declared lengths. The high-level
bridge allocates all three separately for every call. The native image is
trusted code in the existing anonymous immutable RX mapping; it is not an
untrusted-code sandbox or a sealed ELF mapping.

The input begins with eight little-endian unsigned 64-bit words:

| Byte offset | Field | Accepted value |
|---:|---|---|
| 0 | Magic | ASCII HIAA64O1, interpreted little-endian |
| 8 | Command | 1 = Android A64 ELF64; 2 = macOS 13 arm64 Mach-O64 |
| 16 | Name byte length | 1 through 192 |
| 24 | Text byte length | 4 through 2464, divisible by 4 |
| 32 | Reserved | 0 |
| 40 | Reserved | 0 |
| 48 | Reserved | 0 |
| 56 | Reserved | 0 |

Name bytes immediately follow the header, then exactly the declared raw text.
The name grammar is `[A-Za-z_][A-Za-z_0-9]{0,191}`. These raw-container name
bounds do not expand the public Core identifier limits. Total input length is
exactly `64 + name_bytes + text_bytes`, at most 2720. The object container treats
text as opaque bytes; the raw ABI does not itself prove instruction semantics.

Output length must be exactly 4104: an eight-byte little-endian object length
followed by 4096 bytes of capacity. Workspace length must be exactly eight.
All source lengths, full 64-bit header values, reserved words, name characters
and resulting object bounds are checked before the first output or workspace
write. No header field is narrowed before validation.

A protocol refusal returns `0xfffffffd` and leaves the entire output and
workspace unchanged. Success returns zero, writes the object length plus
exactly that many object bytes, and records `8 + object_length` in the workspace
cursor. Unused output capacity remains unchanged. The Python bridge verifies
the complete native return word, exact layout-dependent length, cursor,
source readback and unused-output sentinel. Other return values or malformed
success output are errors, not fallback requests.

The bridge input contains no pre-encoded object header, section table, symbol
table or requested instruction word.

## Closed container layouts

ELF output is AArch64 ET_REL, machine 183. It contains one .text section,
an empty .rela.text, a null symbol, a local section symbol, the local $x
mapping symbol, one complete global function symbol, .strtab, .shstrtab
and an empty nonexecuting .note.GNU-stack. There are seven section headers
including the null entry. Text begins at byte 64 with alignment 16; the empty
relocation and symbol region is aligned to eight. No import, relocation,
program header or executable entry is emitted.

Mach-O output is arm64 MH_OBJECT, with one __TEXT,__text section and four
load commands: segment, macOS 13 build version, symbol table and dynamic
symbol table. Text begins at byte 320 with alignment 16. The symbol table has
one external section symbol; Darwin adds one underscore to the supplied
C name. There are no undefined symbols or relocation entries, entry command,
initializer, arm64e feature or shared-image claim.

For name length N and text length T:

| Format | Final byte length | Maximum |
|---|---|---:|
| ELF64 | `align8(align8(64+T) + 96 + N + 5 + 60) + 448` | 3336 |
| Mach-O64 | `align8(320+T) + 16 + N + 3` | 2995 |

All padding is zeroed by HIA within the final object extent. The section names,
mapping symbol and Mach-O command constants reside in the generated HIA
program. The runtime bridge's length formula checks only output shape; it
does not build any object fields.

## Evidence and qualification boundaries

The source and native test families preserve separate evidence:

1. Source controls use the independent Core VM for complete packets, format
   equality, full-width refusal values and no-write rejection.
2. Native controls require an explicit matching cold report or an explicitly
   labelled development selection. They call the actual Linux x86-64 HIA
   images and retain compiler, source, image and manifest identities.
3. The ordinary eleven portable scalar fixtures produce 22 objects across the
   two targets. Production forbids the retained Python instruction encoder and
   both retained object writers while comparing actual output bytes.
4. Packaging controls build a real sdist and wheel, install it privately and
   invoke the installed API with authoring imports and retained producers
   forbidden. Both owner identities and ordinary-file drift checks remain.
5. Native malformed packets compare the complete 4104-byte output and eight-byte
   workspace on refusal. Maximum-size and padding cases retain all bytes.

A future independent supplied-object checker can consume the exact returned
object and original Core under its own finite proof profile. Byte equality
with the prior hosted object alone is not a new solver result, target-machine
execution, whole-backend proof, universal safety guarantee or new cold pass.
No qualification of this candidate is claimed merely by generating its
HIA source or adding these controls.
