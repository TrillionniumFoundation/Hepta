# Three-path semantic merge candidate: prepared, not executed

Inputs are the exact base 4eb5d1242f49745f5bceb2134e2db5f189952478, main dafd797f12c3175241d5977166a243db51b2cea7 and native candidate b3ab7392cb1e4c833d94deca45d2e58bf9147f16. Main subsequently merged PR1305 as 1f42d962952a9ab76ac9d09be453d074e587b7fb; that three-path platform fix remains a separate integration input. This draft changes only the three assigned production files and adds one compatibility test module. No merged source has been imported or executed, no native test or solver has run, and no source contract or generated HIA has been regenerated.

## AArch64: two explicit APIs

The complete 38,237-byte main file is an unchanged prefix. Its original build/emit/compile names, main-reference profile, v1–v8 schemas, opcode set, exact machine type, declared-source scope and early rejection of all HEPTA_HIA_*_MANIFEST selections stay intact. The new emitter does not mutate those sets or select itself through environment state.

The separately named build_program_aarch64_direct_with_native_inputs, emit_program_aarch64_direct_with_native_inputs and compile_program_aarch64_direct_with_native_inputs retain the b3ab reference profile string hepta.hia.program.direct-linux-aarch64-reference.v1. A separate exact HIAProgramAArch64NativeInputMachine type prevents either publisher from accepting the other profile's image, even when object bytes are identical. The explicit report adds input_profile so borrowed-byte ABI naming cannot conceal which source/input policy produced it.

The new route preserves b3ab's complete fresh verification, selected-input capture, all prior observer callbacks, loaded-source readback, exact input/core identity, full object-symbol inventory, source-before/publication checks and publication rollback. Only this route receives v9 word operations. Its word implementation is copied from b3ab: compare the full offset against length, subtract only after that guard, check eight remaining bytes, then form/access the address; big-endian reversal is retained. All existing text/artifact/frame/export bounds remain unchanged. No CLI or MCP route is added. No object proof is transferred to linked/loaded/target execution.

Loaded-source registration is performed only on POSIX, the existing boundary of the input-profile custody implementation. The main hosted module is not made unimportable solely by the new optional profile on a non-POSIX host. Registration captures bytes/code only; actual identity checks remain on the explicit input route.

### AArch64 caller migration

- Keep main hepta/hia_core_api.py, ordinary CLI and tests/test_hia_aarch64_main.py on the original main API and PROFILE. Preserve the actual before-admission helper refusal test and default x64 behavior.
- b3ab tests/hia_aarch64_direct_resource_controls.py imports at lines20/58 and uses at29/50/61/66/98/151/195 explicitly inspect input_execution or declared-input custody. These must import the named native-input emitter, not alter the main default.
- b3ab tests/hia_aarch64_direct_development_controls.py imports at25/118 and uses at95–104/119/137/154/255 belong to the b3ab profile. Bind them to the named emitter and NATIVE_INPUT_PROFILE; preserve the immutable Core refusal, foreign-target/machine-plan refusals and original independent emulator assertions.
- Do not globally replace the old import throughout the repository. Main profile tests must remain on the main route. The separate word-memory fixtures retain all original version/effect/ownership checks; only their A64 producer selection changes when that producer is explicitly under test.

## Leaf: operator selection versus component build receipt

build(output, compiler, cold_report) with kind omitted retains the main operator producer API, producer-manifest.json closed schema, build.json receipt and final _Selection(...).check(). Its manifest's original eleven source names remain the same; component receipts are not converted into this schema.

build_component(..., kind=producer|shared), or build(..., kind=...), explicitly selects the b3ab producer/shared component driver. Its original hepta.hia.native-leaf-component-build.v1 schema, flat/exec receipts, image/source/compiler pins and false lifecycle/whole-delivery claims are preserved. The result file is producer-component-build.json or shared-component-build.json, not an operator-manifest filename. The CLI has an optional --kind; absence preserves the old public API.

The default executable_source retains the original unique-marker/header guard. The separate component_executable_source(source,module) retains b3ab's exact first-header check for the two closed modules. Shared does not fall through to producer.

### Cold and authoring domains

Both routes first call the unchanged admit_cold_build, before making the output directory. Legacy reports still require every original input in the complete cold map. For an explicitly admitted native-v2 report, the existing tools/hia_component_input_custody.py separately captures the actual clean Git commit/tree/blob/mode for host authoring. Every native implementation suffix must still be present in the admitted native map; missing/mismatched HIA is never accepted as host input. The native map remains the whole current map. Original compiler/cold/source/image readbacks remain and custody is independently rederived before publication and on the final readback.

The operator selector's original source_sha256 field keeps its eleven actual input pins. The new build receipt additionally records component_input_custody only for the native domain; it does not assert that Python sources acquired native cold qualification. The builder and its seven directly used cold/custody author files are included in that separate receipt. No existing cold record is relabeled, and no actual cold/build result is claimed for this draft.

### Leaf caller migration

- Main tests/test_hia_scalar_leaf_native.py and its operator fixture keep omitted kind and the existing closed-manifest consumer. Main tests/test_hia_scalar_leaf_frame_native.py may retain the same main API.
- b3ab tests/test_hia_scalar_leaf_frame_native.py:63 intends a raw component build. Its explicit component variant should pass kind="producer" and continue checking the flat image and digest. Do not point the main operator fixture at that component receipt.
- b3ab tests/test_hia_scalar_leaf_linker_native.py:263/276 should import/use component_executable_source for both explicit module names; keep the original syscall-only positive/refusal cases and pinned compiler observations.
- Existing fixture code that hard-codes outer["nested_report"] supports the legacy cold format only. If run under the native-v2 source domain, use the existing tools.hia_cold_compiler.compiler_from_cold_report/read_cold_build_inputs and real generation index; do not manufacture a hosted report or borrow an old cold conclusion.

## Scalar-module generator: preserve the independent slots ABI

The merged generator is the complete b3ab blob31c1376ec0727b8bd89bd7a4aefc8549a7a1bd88. Its SOURCE text, PROFILE, MAGIC, memory constants, REUSED list, namespace/section bytes and instruction algorithm are byte/AST-identical to main. The only main-to-b3ab change is obtaining retained support/constants/word codes from tools/hia_scalar_module_support.py rather than the evolving general selfhost author. That dependency is b3ab blob2fc7d173fc95a3d54936cc3291bce953b679c84c, 34,917 bytes, SHA256845e2352a9380108ff7f04c46bc9b9a10a57e27893bb7696c81bc636b04124a1.

The dependency deliberately retains the two-argument internal slot ABI and acyclic call checker independently of the general compiler's newer recursive-budget ABI. Preserve it as an actual authoring input and retain the original complete target/refusal/limits tests; replacing it with the general compiler body would change ABI semantics.

## Required next validation, not yet performed

The draft includes ten compatibility controls: old pre-admission refusal, v9 explicit selection, exact cross-profile image rejection, unchanged false execution claims, caller-admission/target/plan refusals, leaf default/explicit dispatch, component-to-operator refusal, delivery header boundaries and static-support independence. They are prepared only.

After complete repository integration and normal source registration/generation, run the existing main AArch64 controls plus the named-profile b3ab controls, the matching-source leaf producer/frame/linker consumers, and the original scalar-module producer/linker/installed controls. Preserve all old negative assertions and original budgets. Fresh qualification must follow the actual integrated source domains; this draft grants none.
