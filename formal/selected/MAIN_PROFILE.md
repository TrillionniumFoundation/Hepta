# Selected Core proofs for the certificate-extended source profile

This optional profile adapts the twelve PR1313 additions to the certificate-extended exporter frozen at source commit `4e49ae94601dfc000218a929ac12c354da412134`. It connects actual raw Core and the unchanged Python exporter to the PR1313 Lean source models. This author revision has Source-only validation; its new Lean qualifications have not been run. Historical native-branch receipts, PR1313 `.main.v1` receipts and the new `.certificate-extended.v1` receipts are not interchangeable.

## Accepted mathematical and data domain

The independent projection accepts a standalone version-6 Core document containing exactly one function, two `u32` arguments, one `u32` return, no effects, one straight-line block and 1 through 128 operations. Its operations are constants, wrapping addition and ordered wrapping subtraction. SSA names remain explicit in the source model; the target uses positional registers. Duplicate names, undefined uses, unmodeled attributes and malformed returns are rejected.

The actual production interface remains the existing `export_program` function in `tools/qualify_hia_selected_formal.py`. Its original fixed-specification obligations and `tools/hia_selected_certificate.py` are unchanged. The new `tools/hia_selected_complete_export.py` accepts only the complete certificate-extended Lean text and closed five-field mapping, including `ssa_certificate`. It reconstructs the entire extension and metadata with the unchanged helper, which re-reads the exact four proof-source sizes and SHA-256 values. Full text and canonical metadata must match; arbitrary suffixes, extra keys and legacy four-field inputs are rejected.

Only after that complete check does the adapter expose the original closed register declaration and four-field `register-map.json` to the existing named/model-bridge checks. `production-export.lean` and `production-map.json` retain the full original output. `complete-export-adapter.json` records the reconstruction and states that neither the certificate nor fixed-specification kernel obligation was checked by that operation. Projection does not replace the original output with a truncated file. The profile invokes neither the Core interpreter nor machine-code paths.

The first general theorem proves correctness of the Lean named-to-positional compiler for every program it accepts. The second model bridge proves source-semantics agreement and that an accepted certificate implies the exact named-compiler result. The implication is one-way; certificate-generation completeness is not claimed.

For each of two actual raw inputs, the extended certificate requires concrete certificate acceptance and exact equality to the actual exported target before applying those general theorems. The second input changes the first addition to subtraction and is a valid source-binding subject. It does not replace the old fixed `x+y` specification's changed-source rejection control.

## Independent entry points

| Entry point | Receipt schema | Positive axiom outputs |
| --- | --- | --- |
| `tools/qualify_hia_selected_main_translation.py` | `hepta.hia.selected-named-translation.certificate-extended.v1` | 28 per actual input |
| `tools/qualify_hia_selected_main_model_bridge.py` | `hepta.hia.selected-model-bridge.certificate-extended.v1` | 96 per actual input |

Launch the selected entry in a newly created trusted Python process using `python3 -I -S -B`, with explicit `--lean` and a new `--output-directory`. An optional `--core` selects the raw data input. The qualification process refuses present `HIA_` or `HEPTA_` selection variables and any active native-helper scope. The existing main helper presence query and intake selection guards are checked directly; no historical runtime module is restored or substituted.

Each qualifier retains two positive Lean invocations and one derived wrong-return invocation, each with the original 60-second limit. The model-bridge negative keeps the actual raw source and actual production map. It requires the two designated failed equality proofs, exactly five affected dependency outputs containing `sorryAx`, and the other 91 dependency outputs equal to the positive run. No accepted proof may depend on `sorryAx`; the derived negative is retained as a failure.

The 1 MiB stream rule is the existing completed-stream acceptance limit, not a real-time output termination mechanism. The original source and tool observations run in `finally`, including after a failure.

## Declared source and import observations

The named profile observes 34 source paths; the model bridge observes 40. The four added dependencies are the complete-output adapter, the original certificate helper and its two component proof files. Both retain the same exact Lean 4.19 binary lock and 781 support-file inventory. The seven PR1313 mathematical model texts and existing top-level seven-model/114-theorem inventory are unchanged; no proof source or allowed axiom was edited.

The qualifier does not use the separate historical loaded-source recorder. Its `checker_source_observation` records 13 actual checker modules, their normal `SourceFileLoader` origins, full present source-file bytes and physical file observations. The adapter additionally checks the normal origins of the named helper and certificate helper. The full declared source inventories include those dependencies and the component proof bytes. These are source observations, not executed-code attestation; `executed_python_code_attested` remains false.

The mathematical launch checks isolated mode, disabled site loading, ignored Python environment configuration, disabled bytecode writes, no alternate bytecode-cache prefix, and no current bytecode caches for the declared Python paths. A fresh private source materialization and a new process are required by the execution observer. These conditions do not prove an arbitrary process's prior history or authenticate a hostile interpreter/import hook. No custom loader or import-hook substitution is installed.

The actual Python checker, JSON parsing, independent projection, complete-output reconstruction, Python exporter and import execution remain explicit trusted computations. Full source bytes and per-input output equalities are observed; their general implementation correctness is not proved by Lean.

## Controls and evidence requirements

`tests/test_hia_selected_main_model_bridge.py` has five data methods and three evidence methods. A complete eight-method pass requires `SELECTED_MAIN_MODEL_BRIDGE_EVIDENCE` to name the actual completed model-bridge output directory. A run that skips the three evidence methods is only a data-control result.

`tests/test_hia_selected_main_translation.py` retains the separate named-profile data and evidence controls. Its evidence directory variable is `SELECTED_MAIN_NAMED_EVIDENCE`. The two schemas are distinct. `tests/test_hia_selected_complete_export.py` adds eight finite Source methods using the real complete exporter: exact retention, complete-tail rejection, closed metadata/hash/type rejection, source/cross-input mismatch, pinned-proof mismatch, explicit legacy-format rejection, the broader named data domain, and dependency/alias boundaries. These methods do not run Lean or establish any theorem.

The evidence readers recreate the actual export and compare every retained input, output and complete kernel stream. They reject removed checker observations, deleted source rows, changed maps, promoted loaded-code claims and missing process observations. One data-output control rewrites and restores a generated mapping; only restored bytes, not unchanged inode timestamps, are asserted for that mutable output. Source and tool inputs retain their strict complete before/after observations.

The original fixed-specification qualifier, its two actual-Core negative cases, four certificate dependency restrictions, existing formal models and existing CI gates are unchanged. Arbitrary accepted named-source inputs need not satisfy the old `x+y` specification: their complete export retains that obligation as data, while the new translation input checks the source-to-target relation without invoking it. The old fixed-specification gate must still run separately on its intended selected program and both mutations. No Source result is a proof that either fixed-specification or new translation theorems passed.

This isolated integration does not merge PR1312, update SUPPORT by hand, or establish a whole-repository clean merge. Official source inventory generation and any new kernel/product qualifications remain separate. Generic proof receipts, earlier source bindings and the new certificate-extended binding retain their own identities and outcomes.

## Remaining proof boundaries

Neither adapted profile proves a general JSON parser, Python checker or Python exporter refinement. It does not establish LLVM or instruction-set semantics, ELF/ABI conformance, loaded-image identity, memory/FFI/concurrency safety, installed rebuilding, or safety of the complete language. The receipt is evidence about the stated finite source/model relation and does not authorize execution.
