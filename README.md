# HIA Core

Typed abstract assembly and structured Core for AI agents. HIA checks explicit
control flow, types, capabilities, ownership and borrowed resources before
machine-code generation. The removed high-level source language and its
compatibility migration frontend are not part of this tree; explicit assembly
normalization is a same-Core representation change.

All retained HIA source files use the lowercase `.hepta` suffix. Assembly has
canonical `hia-asm.v1` text and explicit `hia-asm.v2` authoring text; structured
Core keeps its explicit primitive or composite schema. A suffix is not the
source format. Paired JSON projections use `.core.hepta` to avoid filename
collisions.
The `hia` command and `hepta.hia.*` protocol schemas retain their names.
See [source naming and migration](docs/HIA_SOURCE_SUFFIX.md).

The [current implementation and acceptance status](docs/CURRENT.md) is the
single current-state index. Historical observations retain their exact commit
identities and do not qualify a later candidate.

The current worker-policy candidate composes native request/report/wire images
under an explicit administrator bundle pin; its hosted custody and durable
service/runtime dependencies are not yet retired. See
[worker policy and custody](docs/HIA_WORKER_REPORT_NATIVE.md).

## Agent entry

```sh
python -m pip install .
hia capabilities
hia check-assembly examples/hia_bootstrap/bytesum.hepta
hia verify examples/hia_program/counter.hepta
```

### Learn the source language before selecting a backend

Start with [HIA assembly, canonical Core and source locations](docs/HIA_AGENT_ASSEMBLY.md).
Its complete `add_three` v2 example is the checked-in assembly regression
fixture and is a small explicit scalar program to study. The
`check-assembly` and `verify` examples check representations, not execution: `bytesum.hepta` is v8 assembly for a
bootstrap helper with buffer parameters; `counter.hepta` is **Core v1 JSON**.
The shared file suffix does not make them the same input format or imply that
either is an executable for a selected native profile.

Next read [the generated language and target registry](docs/HIA_LANGUAGE_REGISTRY.md)
and [the primitive Core rules](docs/HIA_PROGRAM.md). Use the actual installed
`hia capabilities` and command help; an agent using the paired service obtains
its current catalog/profile identities with `hia_describe`. Source syntax,
admitted Core, target emission, proof and execution are distinct scopes. The
developer compiler-author APIs below are not an alternate Agent tool catalog
or another way to import a user's HIA program.

### Developers authoring the fixed selfhost compiler

These routes are for developers of the original compiler, not a beginner's
HIA program. They are explicit entry points in the source-tree Python module
[`tools.generate_hia_selfhost`](tools/generate_hia_selfhost.py); the ordinary
`document()` remains separate. Select the guide for the actual bounded
profile and its existing qualification program:

| Developer route | Guide / existing observer |
| --- | --- |
| `document_native_seven_owner` | [Seven-owner author API](docs/HIA_NATIVE_AUTHOR_SEVEN_OWNER_API.md); [seven-owner qualification](tools/qualify_hia_author_seven_owner_api.py). Composes seven existing selected native helper roles around the original author. |
| `document_native_eight_owner` | [Numeric author-layout API](docs/HIA_NATIVE_AUTHOR_LAYOUT_API.md); [eight-owner qualification](tools/qualify_hia_author_eight_owner_api.py). Adds the selected numeric layout owner to the seven-role composition. |
| `document_native_totality_memo_expression_canonical_ast_liveness_forwarding_fold` | [Canonical AST receipt API](docs/HIA_NATIVE_AUTHOR_CANONICAL_AST_API.md); [canonical AST qualification](tools/qualify_hia_author_canonical_ast_api.py). This distinct six-owner profile keeps both legacy and canonical receipt families. |
| `document_native_original_author_source` | [Original-source native ingress qualification](tools/qualify_hia_original_author_source_native.py). This closed developer route consumes the fixed original compiler-author source—not an arbitrary user-authored `.hepta` program—and observes the original-source native parse/serializer stages with six downstream selected owners. |
| `document_native_eight_owner_branch_edges` | [Inline branch numeric edge API](docs/HIA_NATIVE_AUTHOR_INLINE_BRANCH_API.md); [branch-vector qualification](tools/qualify_hia_author_inline_branch_api.py). Explicit eight-owner layout with additional branch argument-vector relay. |
| `document_native_original_author_source_layout` | [Original-source layout qualification](tools/qualify_hia_original_author_source_layout_native.py). Distinct closed original-source and eight-owner author composition. |
| `document_native_original_author_source_layout_branch_edges` | [Original-source branch qualification](tools/qualify_hia_original_author_source_layout_branch_api.py). Distinct fourteen-owner composition with inline numeric branch vectors. |
| `document_native_original_author_source_layout_branch_residual` | [Residual-expression API](docs/HIA_NATIVE_AUTHOR_RESIDUAL_EXPRESSION_API.md); [residual qualification](tools/qualify_hia_author_residual_expression_live.py). Explicit original-source branch/residual action profile, distinct from combined statement/residual. |
| `document_native_original_author_source_statement_action` | [Statement-action qualification](tools/qualify_hia_original_author_source_statement_action_native.py). Distinct fifteen-owner original-source native statement-action composition. |
| `document_native_original_author_source_statement_residual` | [Combined statement/residual qualification](tools/qualify_hia_original_author_source_statement_residual_native.py). The current explicit Wave29 sixteen-owner original-source developer composition. |

The later original-source layout, branch, residual and statement qualification
sources in these rows require the exact CPython 3.12.16 legacy profile; do not
infer 3.14.4 receipt compatibility from the separate canonical AST or earlier
original-source ingress observations.

Keep a complete exact source checkout for source-support validation. The
[bounded developer source-archive membership procedure](docs/HIA_NATIVE_AUTHOR_SEVEN_OWNER_API.md#verify-the-bounded-developer-source-archive)
and [direct/sdist-derived wheel payload parity check](docs/HIA_NATIVE_AUTHOR_SEVEN_OWNER_API.md#compare-direct-and-source-archive-derived-wheel-payloads)
are read-only developer diagnostics. They check exact declared membership and
actual wheel payload/RECORD bytes, respectively; neither is a runtime
qualification. An ordinary pip sdist is not the full checkout, and the
production wheel excludes external developer tools. These packaging artifacts
do not supply the exact historical selected-helper manifests, images or
receipt inputs. Do not invent missing selections or transfer a receipt between
profiles.

The distinct [complete source-support export](https://github.com/TrillionniumFoundation/Hepta/pull/2214)
is not that bounded pip sdist: its 5,521-file export passed the original full
source validator on the actual extraction. It separately observed the explicit
sixteen-owner original-source qualification once with the source package and
once with the actual Wave29 sdist-derived wheel. This does not change the pip
sdist's full-source refusal or make the full-support archive a runtime release.

For the actual bounded evidence, [Wave20](https://github.com/TrillionniumFoundation/Hepta/pull/2167)
observed the seven-owner developer route under CPython 3.12.16 and the
canonical AST route under CPython 3.12.16 and 3.14.4, from the extracted
archive and its derived isolated install. The separate
[Wave21 source candidate](https://github.com/TrillionniumFoundation/Hepta/pull/2174)
retains 22 selected source/installed process receipts, including four
original-source ingress observations under both runtime profiles and two live
eight-owner observations under CPython 3.12.16. It is not qualification of every
combination: the eight-owner evidence is not a CPython 3.14.4 observation.
The later [Wave21 integration](https://github.com/TrillionniumFoundation/Hepta/pull/2177)
has separate source derivation and archive/wheel identity checks; it does not
inherit those 22 process receipts as a new execution qualification.

For the current developer API family, the separately qualified
[Wave29 source parent](https://github.com/TrillionniumFoundation/Hepta/pull/2211)
recorded 34 scoped source/installed groups (ten old four-family/control and
24 developer), including the combined sixteen-owner route; that is not 34
sixteen-owner runs and does not establish every runtime/profile combination.
The separate full-support export above has its own two sixteen-owner results.
The later [Wave29 offline archive/wheel integration](https://github.com/TrillionniumFoundation/Hepta/pull/2227)
records 38 packaging fixtures, an actual source archive with 2,416 exact
declared members and 3,478 regular files, and two 655-member wheels with exact
payload and RECORD parity. It does not rerun or inherit the 34 prior selected
source/installed groups or the separate complete full-support qualification.

Keep [live17 memo-operation materialization](https://github.com/TrillionniumFoundation/Hepta/pull/2219),
[ordered envelope fragments](https://github.com/TrillionniumFoundation/Hepta/pull/2221)
and [ordered operation JSON fragments](https://github.com/TrillionniumFoundation/Hepta/pull/2222)
as distinct detached donor evidence. They are not selected author modes in the
composed Wave29 API or a live combined serializer, and do not establish a
current cold, installed, default, ordinary Agent or production route. None of
these profiles establishes whole-product native-only closure.

### Selected implementation profiles

The `hia` entry is currently a Python-hosted bridge. An explicitly selected
[two-image HIA CLI owner](docs/HIA_NATIVE_CLI_CONTROL_RECOVERY_20261111.md)
now controls all fifteen actions, argument/help/error presentation, sequencing
and current selfhost-build selection. Semantic action bodies, file policy and
successful JSON presentation remain named foreign owners; this is not a
standalone wholly native CLI.
The independently built
HIA-native stdio application supports `capabilities`, `verify`, `compile`,
`render-assembly`, direct HIA-source `assemble`, and `check-assembly` on
Linux x86-64 without Python at runtime; see [native stdio](docs/HIA_AGENT_STDIO_NATIVE.md).
The ordinary `hia build --backend selfhost` route can explicitly select an
operator-pinned HIA compiler for bounded primitive Core v8/v9 ELF objects. Its
native frontend and code generator execute without the Python emitter or an
external linker; the CLI, admission and publication bridge remain hosted.
See [native compiler selection and its supported profile](docs/HIA_PROGRAM_SELFHOST_BUILD.md).
The separate [native patch application](docs/HIA_CORE_PATCH_CLI.md) performs
snapshot-bound edits with native whole-Core checks of both base and candidate.
The [native patch-result application](docs/HIA_CORE_PATCH_RESULT_CLI.md) also
constructs the complete diagnostic bytes. Its explicit ordinary Agent route
consumes and stores opaque payload bytes, preserving the existing request journal.
An explicitly selected [native nominal type session](docs/HIA_COMPOSITE_TYPES_NATIVE.md)
owns declaration checks, generic binding, finite layouts and partial-record
obligations for all four composite versions, source-level returned-loan origins,
parameter admission and task-protocol checks. A separately selected
[native task-helper generator](docs/HIA_TASK_HELPERS_NATIVE.md) constructs the
complete start, poll, cancel, join and close Core functions. The selected
[complete function bundle](docs/HIA_COMPOSITE_FUNCTION_NATIVE_DESIGN.md) owns
nominal SSA/CFG, record/enum/partial/task operations, terminators and generated
entry-name loan binding in HIA. The [complete selected nominal route](docs/HIA_COMPOSITE_NATIVE_INTEGRATION.md)
also moves constructor admission, ordered signatures, complete function/helper
aggregation, late limits, exports and primitive schema selection into HIA.
Its five explicit owners use eleven images; the surrounding bridge retains
foreign-object and packet custody. The default route and durable Agent remain
hosted. Native normalization preserves the existing primitive Core recheck.
An explicitly selected [native worker request kernel](docs/HIA_WORKER_REQUEST_NATIVE.md)
owns ordinary JSON, finite binary64 canonical bytes, request digests and envelope
admission while preserving the existing service's durable request identity.
An explicit [native journal owner](docs/HIA_AGENT_JOURNAL_NATIVE.md) supplies
reservation, replay, conflict and unknown decisions and canonical response/cost
instructions; SQLite durability and tool effects retain their existing owners.
The [pinned helper bundle](docs/HIA_NATIVE_HELPER_WORKER.md) selects existing
kernels and that journal through ordinary worker callers. Selected
[execution budgets](docs/HIA_EXECUTION_BUDGET_NATIVE.md) preserve the original
SQLite accounting and unknown-outcome fencing. Selected
[candidate attempt budgets](docs/HIA_CANDIDATE_BUDGET_NATIVE.md) preserve the
original context counter, request replay and committed charges. Selected
[slot and lease state](docs/HIA_SLOT_LEDGER_NATIVE.md) also owns adoption's
evaluation-completion, outcome and net-benefit decisions, while the existing
store retains SQLite effects, receipt binding and request replay. Selected
[retirement state](docs/HIA_RETIREMENT_STATE_NATIVE.md) owns release decisions
while the original process retains actual foreign resources and system calls.
The separate [native release installer](docs/HIA_RELEASE_INSTALL_NATIVE.md)
checks and publishes a bounded immutable release from an operator-pinned bundle.
It does not select the active worker or replace the service journal.
The [native release selector](docs/HIA_RELEASE_SELECTION_NATIVE.md) verifies
installed release bytes and provides explicit status, compare-and-swap
activation and previous-release rollback. Its durable selection is independent
of the ordinary worker; default service migration remains open.
Full native Agent editing/persistence, modules/build, runtime and installation
acceptance are still open. No interpreter, Rust or LLVM fallback is selected by
the Agent entry. Standalone Core research backends remain explicitly scoped.

## Source and native qualification

```sh
python -B tools/check_hia_core_only.py
python -B tools/generate_hia_selfhost_contract.py --check
python -B tools/replay_hia_selfhost_cold.py --output /var/tmp/NEW-hia-cold.json
python -B tests/test_hia_selfhost_language_coverage.py --output /var/tmp/NEW-hia-language.json
```

Cold qualification preserves original and modified-source native fixed points,
independent reference controls and resource refusal witnesses. Source contracts
are identities, not correctness or release approvals. Old high-level-specific
CI projections are retired, not reported as passed. [Scope](docs/HIA_CORE_ONLY_SCOPE.md).

Repository cleanup: [current audit](docs/CURRENT.md#repository-ownership-and-cleanup).
Native rewrite: [current implementation and remaining owners](docs/CURRENT.md).
Runtime integration: [compatibility and upgrade requirements](docs/CURRENT.md#remaining-product-acceptance).

The selected [HIA JSON wire](docs/HIA_JSON_WIRE_NATIVE.md) owns bounded graph and encoding decisions, with explicit foreign-object transport and unclosed option domains. See [current status](docs/CURRENT.md) for source-bound qualification and remaining whole-product owners.
