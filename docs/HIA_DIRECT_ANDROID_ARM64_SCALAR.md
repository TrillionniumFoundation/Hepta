# Hosted Android arm64 scalar object route

This explicit current Core API emits finite unsigned scalar A64 functions in
ELF64 relocatable objects. Discovery names
`android-arm64-scalar-object-hosted` in `hepta.hia_routes.route_inventory()`.
The Python APIs are
`hepta.hia_android_arm64_scalar.emit_android_arm64_scalar_object` and
`hepta.hia_android_arm64_scalar.build_android_arm64_scalar_object`.

The only target is `aarch64-linux-android`, and the default producer is hosted Python.
The hosted CLI and common Core API explicitly select backend
`android-arm64-scalar-object-hosted` with this target:

```text
hia build source.core.json --backend android-arm64-scalar-object-hosted --target aarch64-linux-android -o program.o
```

The equivalent API is
`hepta.hia_core_api.build_core(program, output, backend="android-arm64-scalar-object-hosted", target="aarch64-linux-android")`.
This route accepts only object output, without linker or extra build options.
Native CLI/helper selections are refused before admitting the input; the
dispatcher preserves the operator's selection. The separately selected
installed Agent object/proof route is described in
[HIA_AGENT_ARM64_OBJECT_V1.md](HIA_AGENT_ARM64_OBJECT_V1.md).
Object publication does not establish an ARM selfhost compiler, Android
App/JNI/Bionic delivery, or GPU/NPU execution. Its discovery
record is not an execution permit or a proof receipt. A separate finite device
qualification cannot establish an entire language, ABI or shared release.

## Exact supported Core and publication

The existing current `verify_program` rechecks the immutable input. Exactly
primitive Core v8, one function, one block, zero to six unsigned scalar
parameters, one result, no effects and at most 64 operations are admitted.
Types are u8/u32/u64, operations are `const` and wrapping add/subtract/multiply,
and the terminator is `ret`. An admitted program outside this smaller profile
is refused. Machine plans, foreign-buffer exports and nonempty native-helper
manifest selections are refused. There is no implicit producer fallback.

The producer shares the existing finite Mac A64 lowering: arguments x0–x5,
normalization at every parameter, intermediate result and return, bounded
sixteen-byte-aligned stack slots, and saved/restored x29/x30. It leaves x18 and
x19–x28 untouched. ELF objects expose exactly the admitted function, no imports
and no relocations. Numeric instructions and ELF bytes are written directly;
an external compiler, assembler or linker does not generate HIA instructions.

The existing new-path-only verified publication mechanism is retained. Exact
installed Python file snapshots must remain stable before and after emission
and publication. This is a file identity check; CPython, imported dependencies,
and loaded-Python correspondence remain trusted. No formal backend refinement
or old branch loaded-source protection is claimed.

## Source provenance

The pure ELF writer is retained from the same repository at
[a4bc3058714120355fa18611cf9f041c92edc416](https://github.com/TrillionniumFoundation/Hepta/tree/a4bc3058714120355fa18611cf9f041c92edc416),
blob `de0a5ff9a07500b6b741d28cf5271c99b87c21a9`. Its functions/classes retain
the original AST; the absent branch-specific loaded-module registration is not
imported or claimed. No license notice was removed or new license asserted.
The public route accepts a smaller zero-relocation scalar domain even though
the reusable pure writer also knows the CALL26 relocation representation.

The shared lowerer extraction preserves all eleven previously observed Mac
object and text hashes from commit
[316ce4a6979d32a068a16358718b86fafc66a90b](https://github.com/TrillionniumFoundation/Hepta/tree/316ce4a6979d32a068a16358718b86fafc66a90b).
These frozen regression receipts protect source behavior; they do not confer
that older candidate's native execution on this new whole source tree.

## Source controls and finite device qualification

Run the separate strict source gate:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_android_arm64_scalar
```

It follows public discovery to actual ELF bytes, checks current admission and
finite boundaries, preserves refusal/publication behavior, compares the eleven
original Mac objects and texts, and checks the unchanged 22 portable Core/case
files against the independent current Core interpreter. Parser fixture checks
are synthetic source controls; no source test executes A64, ADB or a phone.
The original source/reference suite and the separate Mac source gate remain.

`tools/qualify_hia_android_arm64_scalar.py` is a separate explicit experiment.
It requires a complete reviewed relative-path/SHA256 manifest and exact Git
tree, the previously observed compiler/linker/ADB binaries and unique device
transport/boot/build binding, and those exact 22 fixture files. It verifies the
whole ordinary source inventory and Git tree before and after execution.
Ordinary source files may have Git mode `100644` or `100755`; the reconstructed
tree binds each file's owner execute bit as Git does. Changing that bit fails
the same exact tree comparison. All-nonexecutable source trees retain their
original identity. An operator-provided manifest is an identity input, not
proof of trusted origin.
Selected tool executable hashes do not cover their shared libraries or OS.

The existing compiler first runs 24 bounded C parser controls on the operator
host. These cover actual mapping parser behavior on complete, truncated,
overlapping, overflowing and incorrectly permissioned data; they are source
controls and establish no Android execution. The cross compiler then builds
the independent freestanding C and assembly observer. Existing LLD links this
consumer with eleven direct HIA
objects. No NDK installation or App packaging is required. The consumer uses
the Linux AArch64 syscall ABI, not Android libc/JNI. Its syscall declarations
follow the Linux v6.6 UAPI; the assembly integer observer retains its original
repository provenance from a699bd03 / blob
`206f32fb2f4ed535eb234fd434b6d54a82474395`.

The qualifier compares whole HIA text extents in object and final executable,
checks declared ELF segments/nonexecuting stack, and verifies the executable's
full SHA256 on the device before and after its one invocation. The observer
compares actual loaded function bytes before and after all calls. Version 2
also reads its existing /proc/self/maps before and after the calls, with a
128 KiB bound and complete EOF. Every whole HIA function extent must lie in
one private r-xp mapping. The actual function address, length, mapping bounds
and permissions are captured, and the verifier requires identical records
before and after execution. Missing, partial, writable, shared or changed
mapping records are refused. The observer never changes mappings or their
permissions. This observation trusts the device kernel and procfs; it is not
a formal mapping proof or a claim about every mapping in the process.

The observer also records x0, x18, x19–x29 and SP. FP/SIMD is not observed.
ELF segment declarations remain a separate static check. This finite integer
observation is not a formal proof of the complete ABI. Historical version 1
reports remain identified by their original source and retain
loaded_mapping_permissions_observed=false; their text-only transcripts
cannot satisfy the version 2 mapping protocol.

Each device run uses the same eleven programs / 868 logical calls as the Mac
and Linux reference experiment: three intermediate arithmetic stages for each
width, all 256 u8 inputs per stage, explicit u32/u64 boundary cases, six u64
parameters and a zero-parameter constant. This is functional qualification,
not a performance comparison. Outcomes from different complete source trees
must remain separately identified.

The one original whole deadline is 240 seconds, including source checks,
operator parser controls, building, transfer, execution, evidence collection and private-directory
cleanup. C and assembly compilation each have a 35-second cap, linking 45,
device execution 20; shorter identity/transfer commands also consume the same
deadline. The existing capture primitive reserves its three-second cleanup
inside that deadline, retains bounded failure prefixes and never retries an
invocation. The device observer requires set/readback of CPU 10 seconds,
stack 8 MiB and core size zero, default/unblocked SIGALRM, and a twenty-second
wall timer. No device settings, installed Apps or unrelated processes change.
Only this run's known-created directory and fixed file may be removed, after
the same device identity is confirmed. Uncertain creation does not grant
cleanup ownership; uncertain native execution is never retried. Cleanup is
attempted within the original reserved budget and its result is recorded
separately from any original failure. Detached-descendant containment is not
asserted, and cooperative clock checks do not replace the external job limit.

All new files belong to the existing source contract. Regenerate it normally
and retain the actual new source tree when performing any qualification.
Neither old release pins nor historical Android branch receipts qualify a new
candidate automatically.
