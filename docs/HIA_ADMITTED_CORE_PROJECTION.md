# Admitted Core module projection

This is an independent source-data profile. It prepares a complete relation
between a verified primitive Core and explicit module partitions. It does not
compile a new object, link an executable, grant memory ownership, execute an
image, or establish compatibility with the current compiler's recursive ABI.

The old scalar and borrowed v1/v2/v3 implementations, fixtures, selectors and
acceptance domains remain unchanged. In particular, a v9 word-load projection
cannot be supplied to the retained v8 HIABORR1 owner merely by changing a
manifest or a name.

## Existing boundary reused

The current native workspace pipeline can return the actual complete linked
Core through its --core-json mode, after its mandatory native admission step.
project_linked_core(core_bytes, partition_bytes) accepts those retained bytes.
It runs the existing full verify_program policy on the complete input once,
then projects the resulting immutable canonical program without resolving
workspace names again. It neither trusts a caller's success marker nor creates
a second general resource checker.

This is a host data adapter. It does not prove that any supplied bytes came from
a prior native invocation. A caller that needs that provenance must also retain
the original workspace, native input/output observation, roles and source
identities. Existing admission keeps its original selected-authority rules;
the accompanying source controls use the unselected portable Python profile.

VerifiedProgram has a public constructor and is not an unforgeable receipt.
Consequently the public input is immutable bytes, and check_projection always
regenerates the relation from the original complete input. CoreProjection is
also only retained data: it contains canonical_core and projection_bytes.

## Explicit transport

Partition schema: hepta.hia.core-module-partition.v1.

The closed fields are schema, scope, root and modules. Each module has a unique
name and a nonempty functions list. Each actual definition may occur exactly
once. Whole-program mode requires root=null and includes every definition.
Dependency-closure mode requires a real root and includes exactly its entire
transitive call closure. Other complete-Core definitions are still admitted;
their indexes are explicitly retained as omitted rather than silently dropped.

The output schema is hepta.hia.admitted-core-module-projection.v1. It retains:

- The full canonical Core pin and every function's canonical body pin.
- Exact partition membership, actual function bodies and actual call-site
  indexes, including block and operation positions.
- Import declarations taken only from the actual target definitions, including
  parameter and return order, effects and any return_loans field.
- Logical exports required by real cross-object calls and the selected root.
- Explicit whole-program versus subset coverage and downstream obligations.

The original 64-object limit is retained. Every object is checked against
128 local-definition-plus-import records, 1536 blocks, 8192 operations,
16 parameters and six results. The original full-Core verifier keeps its own
limits and resource rules. Representations remain bounded to 8 MiB. A passed
projection does not establish that later assembly, object or final ELF bytes
fit their separate limits.

The module programs are projections, not separately verified standalone Core
programs: external targets are actual import declarations, never invented
function bodies. The output does not use an existing native object input
schema, activate a native selector, or claim a linker profile.

## Fixed current-compiler slice

project_current_compiler_read_slice takes the entire fixed current source:

- examples/hia_bootstrap/selfhost.hepta
- 477114 bytes
- SHA256 07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f
- Git blob 939ff2b759465793faab3d48725ef51a84fb9028

The public existing assemble_program path parses and verifies the complete
original program before selection. The independent profile
hepta.hia.current-compiler-read-slice.v1 selects actual f15 and f37, with f15
calling f37. Their 2-function, 2-block, 18-operation closure uses the real v9
buffer.load.u64.le. No replacement body or historical afe63724 fixture is used.

The fixed source pin is a source binding, not permission to skip admission.
Changes to any byte are refused by this profile. A later current compiler
needs a new reviewed source relationship and normal qualification.

The source CLI is:

```sh
python -m tools.prepare_hia_current_compiler_read_projection --output /absolute/new-directory
python -m tools.prepare_hia_current_compiler_read_projection --output /absolute/new-directory --check
```

It writes only linked-core.json and projection.json. Check mode reads the
actual full assembly source again, regenerates the complete relation and
compares both retained outputs. It does not build or run machine code.

## What this actually closes

This candidate implements and checks the whole-Core-to-exact-module-data
relation that the current scalar carrier does not retain. It can accept
complete linked Core without repeating workspace resolution or importing a
separate resolver. It keeps the old object/linker checks as required downstream
work instead of deleting them.

It does not shorten the current native compiler's actual build path yet.
That next connection requires an explicit current-ABI object consumer, native
word-operation emission with unchanged bounds, actual source-to-object
correspondence, consistent caller/callee recursion budget handling, and the
original object/linker custody and relocation checks. The retained two-pointer
acyclic module ABI is not that current ABI. This candidate intentionally does
not fabricate a compatible owner or describe its data output as an object.

Current whole compiler, installation closure, formal ISA refinement and
loaded-code safety remain outside this profile. No old qualification transfers
to this candidate. Package/source-authority registration and a native handoff
are subsequent explicit integration work; this patch does not broaden the
frozen source contract.
