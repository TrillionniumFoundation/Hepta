# Reading a HIA proof result

Every element of `hia_verify.result.checks` is a complete
`hepta.hia.agent.proof-result.v1` record. Keep that record intact when displaying,
exporting or consuming a conclusion. This rule applies to `proved`, `refuted`,
`unknown`, `unsupported` and `not_run`.

`proved` means the identified checker established the stated property for the
exact subject, within the stated profile, under the listed assumptions. It does
not establish global safety and does not grant permission to execute or adopt
an artifact. An operation's top-level `completed` means the request ended.

## Discover complete tool schemas before writing a request

Call `hia_describe(section="manifest")`, then read the returned manifest through
`hia_read`. Its `resources.tool_catalog` is an immutable copy of the **exact**
server tool catalog bytes: the artifact SHA-256 equals the returned
`catalog_sha256`. Read every page until `next_cursor` is null and verify that
digest before using the complete JSON document. Each catalog tool has its
original `inputSchema` and `outputSchema`, including every `oneOf`, `allOf`,
conditional requirement, bound, and closed-object rule. No repository checkout
or access to an installed filesystem is needed.

A connector may present a lossy type projection, such as
`unknown & unknown & unknown`, instead of those JSON schemas. That projection
does not replace the server contract. Validate requests and responses against
the discovered catalog; do not guess missing fields or remove constraints to
make a request pass.

The manifest's `resources.verification_examples`, also returned by
`hia_describe(section="examples")`, contains three schema-checked request
templates: `canonical_lowering`, `core_equivalence`, and `emitted_native`.
Each template lists the JSON-pointer fields to bind to complete actual values
returned by `hia_context`, `hia_candidate`, and `hia_emit`. The visibly
`unissued-example-*` references are placeholders; never submit them as issued
identities. Replace the request key with a unique key, then retain that exact
key and body for accepted or unknown recovery. The catalog and profile hashes
in a template belong to this discovered installation.

These are valid request **shapes**, not fabricated proof responses or execution
permissions. The canonical example explicitly asks a lowering claim that the
current profile reports as `unsupported`. Core equivalence requires a non-null
baseline. The emitted-native example binds both the actual native artifact and
its build receipt; its encoding and independent-refinement claims have distinct
meanings and remain subject to the discovered validation profile.

## Fields that carry the conclusion

| Field | Meaning |
| --- | --- |
| `subject` | Exact candidate reference and canonical Core hash, optional exact base reference/hash, immutable context and target profile, plus the selected canonical lowering, Agent plan or native artifact/build receipt |
| `property` | Stable property ID and the actual proposition being checked; `claim` remains the acceptance-policy ID |
| `profile` | Validation profile ID and content hash; the compatibility field `validator` has the same value |
| `domain` | The checker's concrete quantified or bounded domain and its result-specific diagnostic |
| `assumptions` | Explicit premises with stable IDs; an assumption is not a proved obligation |
| `checker` | Method and entry point, installed worker/backend/catalog hashes, Python implementation/version, and actual SMT checker/binding/library hashes when used |
| `unproved_obligations` | Properties left open by this method, distinguishing model-level machine obligations that were checked from complete hardware ISA refinement, caller/loader validity, resources and side channels that remain open |
| `evidence_artifact` | Retained checker evidence, including a complete binding to this result's scope and conclusion |
| `assumptions_artifact` | Retained copy of the exact subject, property, profile, checker and assumptions |
| `global_safety_proved`, `execution_authority_granted` | Always false |

The worker hash identifies the actual installed source inventory, including the
proof contract implementation. It is not a claim that the checkout is clean.
The optional SMT identity names the library and Python binding actually used,
not merely a requested solver version.

## What each existing method establishes

| Method | Positive conclusion | Obligations that remain open |
| --- | --- | --- |
| Core admission | The installed whole-program verifier accepts the exact canonical Core bytes | Soundness of that verifier, behavior relative to a base, native behavior and all external execution assumptions |
| Canonical Core identity | The exact admitted base and candidate bytes are identical; reflexivity under the same Core model | Model soundness, native execution and termination outside the stated profile |
| Complete finite domain | All declared-width inputs in the supported pure scalar acyclic domain have equal return status, values, first trap and Core resource observations | Interpreter/model soundness and every native-level property; a partial enumeration is `unknown` |
| Compositional scalar/effect checking | The pinned structural Core v1-v7 profile discharges all required scalar/effect/trap obligations with the identified solver | Checker/solver soundness, unsupported rewrites, native behavior and VM instruction-tick equality |
| Explicit machine choices | The exact plan preserves the checked canonical CFG, value lifetimes and path effects relative to canonical lowering | Correctness of canonical lowering, encoder/relocations and actual hardware execution |
| Canonical lowering refinement | This Agent profile returns `unsupported` | The requested Core-to-machine refinement has not been established |
| Encoding check | Exact retained native bytes and object identity match complete reemission/linkage by the same installed implementation | Common encoder/lowering defects, independent ISA validation, ABI/FFI/loading safety and native resource bounds |
| Independent native refinement | Exact retained shared ELF refines its single-function unsigned scalar acyclic Core in the independent Core/x86/ELF model, with modeled memory bounds, SysV saved state and terminal outcome coverage | Soundness of the models/solver, full hardware ISA refinement, real caller/stack/loader/abort validity, real resource exhaustion and side channels |
| Independent selfhost scalar refinement | Exact retained no-import shared ELF refines its effect-free primitive v8 unsigned/bool scalar Core for every argument word, including arbitrary unused high bits, with at most six ABI words | Soundness of the models/solver, hardware ISA refinement, real caller/stack/loader validity, resources and side channels; service execution and slot lifecycle remain disabled |

A frozen-workload evaluation is observational evidence for those cases. Passing
that workload does not produce an all-input equivalence conclusion. An
`encoding_check` is a same-implementation reconstruction check; it must never be
presented as independent translation validation. The Safe Core validator is
invoked explicitly by `lowering_refinement` with a `native_artifact` subject.
The request must name the exact artifact and its build receipt. Its method is
`independent_safe_core_machine_validation`; canonical-lowering requests still
return `unsupported`, and plan conclusions retain their conditional scope.

## Original verification budget through publication

Both `proved` and `refuted` behavior-equivalence results spend the original
context deadline through assumption/evidence/receipt retention, output-schema
validation and publication preparation. These results do not have a machine
proof association, so the deadline is checked even when association preparation
returns no value. If one of those boundaries exhausts the budget, the request
finishes as `rejected` with `E_HIA_BUDGET`; it cannot publish a successful late
conclusion. The original attempted evidence remains diagnostic evidence. Exact
replay observes that rejection without rerunning verification or charging a
second attempt. The hosted and explicitly selected HIA request journals use
the same check before their terminal action.

An already `unknown` result stays `unknown`, including its retained incomplete
checker evidence; it is not promoted or given a renewed budget. A machine-proof
preparation that expires before terminal publication is also rejected before
entering the success-only association transaction. Original transaction and
lost-acknowledgement rules continue to apply.

If constructing the rejection is itself interrupted, both journals preserve
the original durable running intent without publishing the earlier successful
response or a completed cost. Observing that original request returns unknown
without rerunning its verifier; it does not manufacture a new terminal result.

These are observed checks at the stated boundaries. They do not promise a hard
real-time bound for a later SQL commit, filesystem operation, scheduler pause
or asynchronous interruption, nor prove the correctness of the host clock.

## Requesting independent native refinement

Read `validation.independent_native_refinement` in the discovered validation
profile and the `machine_validation_guide` resource. The Agent projection is
`hia.agent.safe-core.scalar-supplied-elf.x86_64.v1`: final shared ELF, one
unsigned scalar acyclic function, and an empty foreign export manifest. The raw
validator's borrowed-buffer support is not exposed through the Agent scalar ABI.
The profile records the raw checker ID and all fixed limits.

When an administrator selects selfhost scalar shared delivery, discovery instead
identifies `hia.agent.selfhost-scalar.no-import-elf.x86_64.v1` and the method
`independent_selfhost_scalar_machine_validation`. It uses the separate
`validate_selfhost_scalar_artifact` entry point on retained Core/object/final
bytes. This profile requires effect-free primitive v8, unsigned/bool values,
acyclic control flow, at most six integer ABI words and no imports or dynamic
relocations. The broader shared delivery's signed and seven-to-sixteen-argument
cases do not acquire an independent proof. Object-only selection stays
unsupported by the shared-image proof. Read the discovered limits and scope;
do not infer them from the producer's emission coverage.

The selfhost receipt uses its own property, assumptions and consumer source
identity, including the independent no-import ELF binder. It retains the fixed
entry budget and both total wall time and model time. Preparation expiry keeps
an `unknown` diagnostic without inventing a completed raw proof or a solver
identity. The service rebinds exact retained bytes, profiles, solver and ordered
query identities before accepting or replaying a conclusion. A selfhost proof
does not enable `hia_evaluate`, `hia_adopt` or `hia_rollback`.

After `hia_emit`, request `lowering_refinement` for the returned
`native_artifact` and `build_receipt`. The build receipt retains an immutable
`object_artifact` with the hash of the object actually emitted in that build.
The verifier reads and checks that object, the final ELF and canonical Core.
It never invokes the emitter or linker to manufacture replacement proof inputs.
Object-only output and Core/ELF/instruction shapes outside the model are
`unsupported`; missing or mismatched retained build identities are rejected.

The retained evidence includes the raw validator report, actual solver
binding/library identities, the independent consumer's source inventory and
digest, and immutable SMT query artifacts. A proof requires the exact five
ordered obligations: caller-contract nonvacuity must be `sat`; memory bounds,
SysV state, terminal outcome coverage and Core-to-final return/abort/caller-byte
refinement must each be `unsat`. A concrete violation `sat` produces `refuted`;
an exhausted budget, missing solver or incomplete check remains `unknown`.
Even a last successful query cannot publish `proved` after the deadline.

The scoped native proof can satisfy a required `lowering_refinement` objective
only for that exact native artifact and build receipt. It does not establish
base-to-candidate equivalence or grant adoption/execution authority. Decoder,
Core model and solver soundness, the real loader and caller contract, complete
hardware ISA refinement and resources outside the model remain explicit.

## Consumption and recovery

Emission, evaluation and adoption read the server's retained receipt. The server
rechecks the exact candidate and base Core identities, context, target, selected
subject and validation profile. It validates every required scope field and
compares the result against the retained checker conclusion and assumption
record. A rewritten checker identity, weakened assumption, removed obligation,
relabelled status or receipt for another subject cannot satisfy a required claim.

Old receipts without the complete scope are rejected; rerun `hia_verify` under
the installed catalog and profiles with a fresh request key to obtain new
evidence. Cached verification responses are subject to the same scope and
retained-conclusion checks; their original journal records are not rewritten.
Old builds that did not retain the original object cannot gain an independent
machine proof by reemitting an object later; emit a new build under current
discovered identities and verify that build.
Do not patch a
serialized receipt or add a producer-supplied `verified: true`. Use
`E_HIA_PROOF_SCOPE` as a request to regenerate verification evidence, not as
permission to weaken the acceptance objective.

`refuted`, `unknown`, `unsupported` and `not_run` retain their full scope and open
obligations. None can satisfy a required proof. Even a complete `proved` record
is one input to the existing context, workload, resource and conditional
generation/epoch gates.

## Public scalar validator results

The direct Python APIs `validate_translation`, `validate_scalar_calls`,
`validate_bounded_translation`, `validate_scalar_totality` and
`validate_scalar_call_totality` use the same six mandatory concepts:
`subject`, `property`, `profile`, `assumptions`, `checker` and
`unproved_obligations`. Their additive envelope is identified by
`proof_scope_schema: hepta.hia.scalar-proof-scope.v1`; their existing result
schemas and compatibility fields remain available. Every `proved`, `disproved`
and `unknown` result carries this envelope, including invalid input, unsupported
shape, missing solver and exhausted proof budget. Unavailable identities are
explicitly null; an unknown result is not evidence that its requested property
holds.

| Direct API | Exact property and selected subject |
| --- | --- |
| `validate_translation` | All typed arguments preserve return values or the first specified Core trap for the selected before/after functions. |
| `validate_scalar_calls` | The same property for the independently traversed bounded direct-call closures, including the identities of both complete Core programs. |
| `validate_bounded_translation` | Every typed input respects the stated feedback-edge bound, and the candidate preserves the original return values or first trap. The bound is proved separately; it is not an assumption supplied by the producer. Its nested equivalence result also carries its own scope. |
| `validate_scalar_totality` | Every typed input reaches a normal return in the selected acyclic scalar function. |
| `validate_scalar_call_totality` | Every typed input reaches a normal return through the selected bounded direct-call closure. |

Subject hashes come from fresh canonical verification. The existing
`input_sha256` identity uses canonical primitive JSON; incidental JSON whitespace
is not a different primitive program. If canonical verification has not completed,
that canonical subject identity is unavailable. No validator broadens the
qualified Core v1-v7 scalar semantics merely because another Core version parses.
Equivalence of a program that traps remains possible and leaves normal-return
totality open.

`checker` names the actual Python entry point, the enumerated source-file hashes,
the Python implementation/version, and the actual Z3 binding and loaded native
library identities. The source inventory is observed before checking and
rechecked before publishing a proof or counterexample. Missing or changed
identity leaves `unknown` and clears proof claims. This remains a trusted
executable SMT checker; the source inventory does not attest imported memory or
prove the Python/SMT implementation sound. Execution of those bytes and the
absence of concurrent tampering remain explicit assumptions.

These Core queries leave compiler-to-machine refinement, ABI/FFI/loading,
physical resources, other public exports and concurrency outside their
conclusion. They never grant execution authority. Finite workloads and host
checks do not acquire this SMT proof label.

`verify_translation_receipt` and `verify_bounded_translation_receipt` reconstruct
the required query from the current verified programs and require the recomputed
scope. Receipts with missing, broadened or changed scope are rejected, including
changes to the bounded result's nested equivalence scope. Rerun the validator to
replace older unscoped evidence; do not add fields to an old serialized receipt.
