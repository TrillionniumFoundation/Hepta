# Selected Core proofs for the current main source profile

This optional profile connects actual raw Core and the current Python exporter to two proved Lean source semantics. It is separate from the native-branch profile frozen at source commit `73a75f2963c65dac83cdf7bc231ea1b9ac4641e6`. Receipts from that branch and the new `.main.v1` receipts are not interchangeable.

## Accepted mathematical and data domain

The independent projection accepts a standalone version-6 Core document containing exactly one function, two `u32` arguments, one `u32` return, no effects, one straight-line block and 1 through 128 operations. Its operations are constants, wrapping addition and ordered wrapping subtraction. SSA names remain explicit in the source model; the target uses positional registers. Duplicate names, undefined uses, unmodeled attributes and malformed returns are rejected.

The actual production interface remains the existing `export_program` function in `tools/qualify_hia_selected_formal.py`. This profile calls the current Core checker and that exporter, retains their complete raw/canonical documents, mapping rows and emitted target, then independently renders mathematical obligations. The production exporter is unchanged. The profile does not invoke its Core interpreter or machine-code paths.

The first general theorem proves correctness of the Lean named-to-positional compiler for every program it accepts. The second model bridge proves source-semantics agreement and that an accepted certificate implies the exact named-compiler result. The implication is one-way; certificate-generation completeness is not claimed.

For each of two actual raw inputs, the extended certificate requires concrete certificate acceptance and exact equality to the actual exported target before applying those general theorems. The second input changes the first addition to subtraction and is a valid source-binding subject. It does not replace the old fixed `x+y` specification's changed-source rejection control.

## Independent entry points

| Entry point | Receipt schema | Positive axiom outputs |
| --- | --- | --- |
| `tools/qualify_hia_selected_main_translation.py` | `hepta.hia.selected-named-translation.main.v1` | 28 per actual input |
| `tools/qualify_hia_selected_main_model_bridge.py` | `hepta.hia.selected-model-bridge.main.v1` | 96 per actual input |

Launch the selected entry in a newly created trusted Python process using `python3 -I -S -B`, with explicit `--lean` and a new `--output-directory`. An optional `--core` selects the raw data input. The qualification process refuses present `HIA_` or `HEPTA_` selection variables and any active native-helper scope. The existing main helper presence query and intake selection guards are checked directly; no historical runtime module is restored or substituted.

Each qualifier retains two positive Lean invocations and one derived wrong-return invocation, each with the original 60-second limit. The model-bridge negative keeps the actual raw source and actual production map. It requires the two designated failed equality proofs, exactly five affected dependency outputs containing `sorryAx`, and the other 91 dependency outputs equal to the positive run. No accepted proof may depend on `sorryAx`; the derived negative is retained as a failure.

The 1 MiB stream rule is the existing completed-stream acceptance limit, not a real-time output termination mechanism. The original source and tool observations run in `finally`, including after a failure.

## Current-main source and import observations

The named profile observes 30 source paths; the model bridge observes 36. Both retain the same exact Lean 4.19 binary lock and 781 support-file inventory. The seven mathematical model texts are the already reviewed texts; the existing top-level seven-model/114-theorem inventory is unchanged.

Main does not contain the historical loaded-source recorder. The new checker observation records 13 actual current-main modules, their normal `SourceFileLoader` origins, full present source-file bytes and physical file observations. It is deliberately named `checker_source_observation`. Its `executed_python_code_attested` field is false, as is the same claim in the receipt.

The mathematical launch checks isolated mode, disabled site loading, ignored Python environment configuration, disabled bytecode writes, no alternate bytecode-cache prefix, and no current bytecode caches for the declared Python paths. A fresh private source materialization and a new process are required by the execution observer. These conditions do not prove an arbitrary process's prior history or authenticate a hostile interpreter/import hook. No custom loader or import-hook substitution is installed.

Current main's actual Python checker, JSON parsing, independent projection, Python exporter and import execution remain explicit trusted computations. Full source bytes and per-input output equalities are observed; their general implementation correctness is not proved by Lean.

## Controls and evidence requirements

`tests/test_hia_selected_main_model_bridge.py` has five data methods and three evidence methods. A complete eight-method pass requires `SELECTED_MAIN_MODEL_BRIDGE_EVIDENCE` to name the actual completed model-bridge output directory. A run that skips the three evidence methods is only a data-control result.

`tests/test_hia_selected_main_translation.py` retains the separate named-profile data and evidence controls. Its evidence directory variable is `SELECTED_MAIN_NAMED_EVIDENCE`. The two schemas are distinct.

The evidence readers recreate the actual export and compare every retained input, output and complete kernel stream. They reject removed checker observations, deleted source rows, changed maps, promoted loaded-code claims and missing process observations. One data-output control rewrites and restores a generated mapping; only restored bytes, not unchanged inode timestamps, are asserted for that mutable output. Source and tool inputs retain their strict complete before/after observations.

The original fixed-specification qualifier, its negative cases, existing formal models and existing CI gates are unchanged. Adding this source profile does not report its execution as already passed. Generic proof receipts, earlier source bindings, this main-specific binding and whole-repository product qualification retain their own source identities and outcomes.

## Remaining proof boundaries

Neither main profile proves a general JSON parser, Python checker or Python exporter refinement. It does not establish LLVM or instruction-set semantics, ELF/ABI conformance, loaded-image identity, memory/FFI/concurrency safety, installed rebuilding, or safety of the complete language. The receipt is evidence about the stated finite source/model relation and does not authorize execution.
