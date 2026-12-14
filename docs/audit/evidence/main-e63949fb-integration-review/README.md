# Main e639 review and ARM adapter regression

This is a read-only audit of exact main `e63949fb5030ad5f916a6626dc0ed84a0c02c94c`. The independent unified-1889 source remains `81635e24f56c18120f7430bece161452324a6718`. Neither source was changed by this evidence commit. A fix is authorized in a new isolated main-based successor; it has not yet been qualified here.

## Confirmed regression

The adapter passes an explicit environment dictionary to a capture API whose Darwin and Windows lanes require ordinary environment inheritance. That path refuses before its proof child starts. The adapter also omits the actual platform capture helper from its owner identity, while the CLI includes it and the existing consumer compares both entire owner dictionaries. Both defects must be repaired together. Exact full-file SHA256 and Git identities, line locations and the direct 7e-to-main changes are recorded beside this document. These findings are a source-level causal analysis; this record does not claim a new Mac or Windows execution.

The original main Linux CI is genuinely green: Core run 49181840276 has native job 151296340214 (90 successful steps) and source job 151296340497 (27), and formal run 49181840296 has job 151296340330 (15). All three complete original logs are retained. Those Linux jobs do not qualify the regressed cross-platform branch. The large 994 MB native artifact has not been read member by member in this audit.

## Existing implementations and distinct profiles

| Source surface | Actual implementation and observed current-main scope | Remaining boundary |
| --- | --- | --- |
| Six ARM owner chain | HIA encoding/container/lowering/packet/Core/JSON owners remain in source. Main Linux composition gates and supplied-object SMT/Agent proof gates passed. | Several Core/JSON/packet HIA bytes differ from 7e. Its retained 22-object reader is absent from main. Old 7e Mac/Android objects are not new main producer evidence. |
| Typed scalar modules | Explicit HIA graph/object/linker pipeline, finite scalar functions, exact Core admission and typed relocations. Main actual native suite passed 6 tests. | Not the same contract as 816 typed-workspace-json.v3, composite owners or enum workspace v7. A shared object-emitter HIA blob alone does not identify all adapters. |
| Scalar helper v2/v3/v4 | Explicit helper operations, native frontend and native packet profiles have actual current-main 4/3/4 test gates. | Do not erase declared effects or treat hosted Core preparation as a HIA author. |
| Borrowed modules | hia.borrowed-u64-slots.v1-linux-x86_64 has HIA frontend/object/linker, bounded mutable-buffer/u64 slots and a checked ABI descriptor. Four native tests passed, including full-width values, distinct slot values and bounds refusal. | Finite two-function surface, not unrestricted resource/loan control flow, independent machine proof or a production physical consumer. |
| Typed Agent ELF | hepta.hia.agent.typed-scalar-workspace-elf.v1 has explicit operator manifests; installed pipeline and actual Agent/worker suites each passed 3 tests. | Compile-only. Machine proof, evaluate/adopt/rollback and slot authority remain refused. No new paired Runtime or target execution is inferred. |
| v8 leaf translation | hia.v8-leaf-v7-projection-return-traps.v1 preserves the original function and requires fresh verified projection. 20 source controls and 7 SMT cases passed. | This is a hosted bounded leaf semantic proof, not final-machine-byte proof or the enum workspace v7 profile. |

## Required integration work

Main has 3,303 Git blobs and a 1,102-file hosted Selfhost-Core source identity, including 751 Python files. The 816 candidate has 11,025 Git files and the separately generated pure-HIA 1,889 authority / 1,888 cold input domain. Main does not contain that native authority or native asset directory. The old eb32 source-count issue is not asserted as a current defect.

Of the 201 paths in main's seven-commit delta from f501, 102 are absent in 816, 98 differ, and one is byte-identical. Complete three-way blob analysis finds 83 concurrently changed/add-added paths. The accompanying inventories distinguish these from actual textual merge conflicts. Production overlaps include service/worker/proof/catalog, resource registration, source authority, HIA authors and generated images.

A minimal real union must: (1) repair the platform adapter; (2) preserve a strict retained ARM subject reader with the new source roles; (3) resolve the 83-path semantic union without replacing the native authority with the hosted manifest; (4) preserve distinct scalar, borrowed, typed and enum profiles; (5) normally generate catalog/journal/resources and Runtime fixed selection; (6) derive the actual combined native input count and obtain that source's cold/post/canonical products; and (7) obtain current producer-bound ARM objects and physical consumers plus the combined ordinary/Worker interfaces. Existing main CI and 816 qualification remain valid for their respective sources and cannot be concatenated into a new combined-source qualification.

The narrowly authorized next repair changes only the adapter, meaningful existing test controls, and the normally generated hosted source contract. It does not rerun or alter the qualified 1889 cold chain, expand capture environment policy, weaken complete owner equality, or claim Windows execution.
