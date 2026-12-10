# Native typed workspace v3: non-generic acyclic nested records

This is an isolated development successor to `ecf7e1d33d5a21380b96ac0b35c618ecef38c272`. The existing eighteen frozen files and their native 159-method and machine-code results remain separate. This specification does not claim that this successor has run natively, passed a cold build, or qualified F5 or the whole language.

## Version and compatibility

The new raw JSON version is `hepta.hia.core-workspace.v3`. Its module documents remain `hepta.hia.composite.v1`: non-generic records, scalar leaves and string type references. No enum, task, generic application, owner, loan or resource type is added.

The successor native framer and type owner also accept the existing workspace v2 protocol. For v2, every old rule and refusal remains in place, including rejection of a record-valued field. The complete old 68 documents and both original test modules are retained byte for byte. Workspace v1 is not admitted by the new typed API.

The fact-table shapes are unchanged. Workspace v2 emits `HIATYP02` and requires `HIATYR02`; v3 emits `HIATYP03` and requires `HIATYR03`. The function fact/reply protocol stays `HIAMOD01`/`HIAMOR01`. The materializer recaptures the original JSON and requires the matching type-reply version. It must not accept a v2 reply for v3 facts or a v3 reply for v2 facts.

## Nominal identities and visibility

Every declaration keeps its identity `(declaring module, declaration)`; the native wire identity is still `4096 + declaration ordinal`. Two records with identical flattened scalar layouts remain distinct, including two empty records and two wrappers with distinct inner origins. Aliases select an existing origin identity and never create a new identity.

All declarations and all field, signature, block-parameter and instruction-output type occurrences are resolved before selecting entry exports or erasing nominal structure. An unused declaration with an unresolved field, a cycle, excessive layout, or an illegal exported field is rejected. A private helper may use a private record.

Type exports still name local declarations only. Import aliases cannot be re-exported. An imported type must be exported by its origin module. An exported function signature, including an unused library export, may mention a nominal type only if its origin declaration is type-exported. The current function module need not re-export an imported alias.

For v3, an exported record must also expose only scalar leaves or nominal field types whose original declarations are type-exported. This check applies to every exported record, used or unused. Applying it to every public node checks the complete transitive field graph. Private records may contain private records. There is no implicit opaque public representation in this slice.

## Acyclic layout and unchanged bounds

The HIA type owner resolves the complete by-value field graph iteratively. A node becomes ready only after all record-valued fields are ready. A pass with unresolved nodes and no progress is a recursive-layout refusal. No host resolver or recursion fallback is used.

The flattened width is the sum of scalar leaves in declaration order. A scalar, including `unit`, occupies one internal scalar slot; an empty record occupies zero. Repeated fields count separately. A nested record is never counted as one slot merely because it is one field.

All existing limits remain: 1,024 modules; 128 declarations and functions; 16 fields per declaration; 4,096 type imports and dependency entries; 65,536 references; 2,048 field references; 8 MiB raw/fact payloads; 96-byte identifiers; at most 16 expanded argument slots and six expanded result slots for internal functions. The original signature occurrence limits also remain independently mandatory: at most 16 parameters and six return occurrences, even when all record values have zero expanded width. The expanded-slot checks add to these count checks; they do not replace them. The native compiler caps remain 128 functions, 1,536 blocks and 8,192 instructions. No cap is increased to accommodate the implementation.

Nested layouts additionally enforce the existing nominal reference limits of 512 flattened fields and depth 32. Depth is the greatest number of field edges to a scalar or empty-record leaf: an empty declaration has depth zero, a scalar field contributes one, and a record field contributes one plus its target depth. The native owner applies this bound to every declaration independently of declaration order or demand-driven cache hits. These are explicit v3 field-graph rules, not claims that an unused nominal declaration was previously fully instantiated by the reference implementation.

Private layout memoization reuses the existing declaration-result array before final publication. Zero means unresolved; `(depth << 10) | (width + 1)` means resolved. Width is at most 512, so the low ten bits are sufficient. Final successful replies overwrite this private state with the original declaration identities. The caller-visible result size and workspace allocation do not grow. Refusals leave caller output untouched.

## Error order and public ABI

The existing structural checks, declarations, entry selection, exports, imports and complete reference resolution run first. V2 then follows its original signature and module-order checks. V3 inserts complete field-layout validation and exported-field visibility before signatures and module order.

New v3 type errors are `0xffffffe8` for recursive by-value declarations, `0xffffffe7` for expanded layout or depth overflow, and `0xffffffe6` for an exported record field exposing a private nominal origin. Existing unresolved-type, alias, import, export and ABI error codes are unchanged. When several faults coexist, the stated stage order determines which refusal appears; tests must not infer acceptance from a later stage that was never reached.

Nominal admission remains mandatory before scalar erasure. The materialized composite program keeps separate `tN` identities. Every function, including unused functions, passes nominal validation. The final primitive program then passes the existing independent primitive checker.

Only functions exported by the entry module become public. Their ABI remains scalar, with no nominal or `unit` parameters and at most one result. No library export becomes a public machine-code symbol. Nested record values may cross internal module function boundaries; they cannot widen the public ABI.

## Planned finite acceptance set

The new component will retain all 77 old typed tests and all 82 raw-JSON tests under the unchanged budgets, in addition to separately counted nested tests. The old 68 documents and their old v2 facts/replies remain unchanged. New vectors will include:

1. A three-module chain with an imported leaf record, an imported wrapper, an internal call and one scalar entry export; its machine-code component must return the fixed input value.
2. Same-layout records with distinct leaf origins, empty nested records, and legal alias chains; identity mismatches must be diagnosed before erasure.
3. Direct and indirect by-value cycles, an unused cycle, unresolved unused fields and imported private declarations.
4. An unused exported wrapper exposing a private local record, public imported origins used through an intermediate module, and a legal entirely private helper graph.
5. Expanded argument widths 16/17, result widths 6/7, layout widths 512/513, structural depths 32/33 and duplicate repeated-field contributions. Boundary cases are separately labelled as policy-only where later Core limits make a full linked program unsuitable.
6. Explicit v2 nested-field refusal, wrong reply versions, malformed JSON and unchanged entry-only scalar exports.

Goldens and reference evaluation are test-only. The native path must capture raw JSON, resolve type/function policies, materialize nominal JSON, run nominal admission, project entry exports and run primitive admission. Every actually executed stage and failure is recorded. The subsequent machine-code positive uses the already selected native frontend/compiler/shared linker, not a Python emitter or resolver.

This file is a fixed review snapshot. Later corrections receive a new version; this file is not edited after peer handoff.

## v2 clarification

The v1 specification is retained unchanged. This revision makes the independent original signature occurrence caps explicit and adds 16/17 empty-record parameter and 6/7 empty-record result cases. No policy, bound, or implementation was changed by this clarification.

## Frozen implementation acceptance inventory

The first proposed native component collects the original 77 + 82 methods unchanged, plus 50 new methods: 44 new documents and six controls. Among the 44 documents the planned boundaries are seven complete native-chain acceptances, eight type-policy-only acceptances, twenty type refusals, five exact nominal refusals and four framing refusals. Forty cases reach the type owner; twelve reach the function owner. The five nominal refusals include both record.make inner-origin mismatch and record.get output-origin mismatch, in addition to outer argument and unused return mismatches. These are planned counts and are not execution results. The separately planned machine-code component reuses the three-module nested positive.
