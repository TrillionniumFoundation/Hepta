# HIA mathematical models and their verification scope

This directory contains the retained HIA models. The removed `HeptaMemory.lean`
and `HeptaCore.lean` models and their old installation harness are not current
entry points. See [CURRENT](../docs/CURRENT.md) for the separate default,
native-delivery and platform identities.

## Retained theorem inventory

The seven files contain 114 named `theorem` declarations. This is a source
inventory, not evidence that a checker ran on the current source. Qualifiers
can also generate theorems for particular imported programs; those generated
declarations are not part of this fixed 114-declaration inventory.

| Model | Named theorems | Mathematical scope |
| --- | ---: | --- |
| [HiaSelectedCore.lean](HiaSelectedCore.lean) | 1 | Composition of an independent wrapping-u32 register machine |
| [HiaRegisterSafety.lean](HiaRegisterSafety.lean) | 7 | Defined register reads, total execution of well-formed selected programs, and preservation after appending a dead literal |
| [HiaCapabilityRenaming.lean](HiaCapabilityRenaming.lean) | 31 | Injective capability renaming, permitted projection, graph closure, rank and finite-trace preservation |
| [HiaCapabilityLifecycle.lean](HiaCapabilityLifecycle.lean) | 22 | Abstract owner/loan/erase transitions, unique names, graph closure and absence of parent cycles |
| [HiaCapabilityBorrow.lean](HiaCapabilityBorrow.lean) | 32 | Borrow compatibility, suspended access, exclusive accessible capabilities and preservation across admitted transitions |
| [HiaInitializationPrefix.lean](HiaInitializationPrefix.lean) | 16 | Exact sequential writes initialize a prefix and a completed fill; skipped writes and early exits do not establish full initialization |
| [HiaNduBudgetErasure.lean](HiaNduBudgetErasure.lean) | 5 | Budget erasure and minimum-feasible cost in finite deterministic trees with nonnegative scalar charges |

`HiaRegisterSafety.lean` is appended to the exact selected register model by its
qualifier; it is not a standalone file that imports those definitions.
The capability lifecycle and borrow files import their prerequisite models.

These models are useful mathematical results. They do not establish that every
production verifier, CFG transform, backend, allocator, loader or host effect
implements their definitions. The capability graph trace does not model every
instruction inside each production block. Initialization-prefix correctness
still requires the production CFG checker to establish the exact fill schedule,
allocation identity, absence of early reads or escapes, and the relevant
domination condition. NDU budget theorems do not prove actual workload costs,
agent predictions or application-wide performance improvement.

## Available default-branch proof commands

The selected-program, register-safety and initialization-prefix qualifiers
accept an existing Lean executable matching
[toolchain-lock.json](toolchain-lock.json). They bind the checker and declared
support files, inspect theorem axiom inventories, and retain targeted rejected
mutations. The pinned checker is Lean 4.19.0. The default tree does not supply
the removed proof-checker installation command.

Run each into a new output directory:

```sh
python -B tools/qualify_hia_selected_formal.py \
  --lean /absolute/pinned-lean/bin/lean \
  --output-directory /absolute/new-selected-proof

python -B tools/qualify_hia_register_safety.py \
  --lean /absolute/pinned-lean/bin/lean \
  --output-directory /absolute/new-register-proof

python -B tools/qualify_hia_initialization_prefix.py \
  --lean /absolute/pinned-lean/bin/lean \
  --output-directory /absolute/new-initialization-proof
```

The selected-program experiment proves the exported Lean program against a
fixed specification for all admitted u32 inputs. Its Python exporter and the
production verifier are hash-bound and checked, but their correspondence to
the Lean model is not itself proved. Optional native execution remains a
finite differential observation.

The later native candidates add an all-seven-file kernel inventory and native
proof-owner workflow. Those commands and results belong to their exact branch
and source identities; they must not be described as default-branch entry
points or as a theorem of complete compiler correctness. A passed kernel step
does not turn a failed later native construction or machine gate into success.

## Independent exit-accounting solver model

[hia_exit_accounting.py](hia_exit_accounting.py) models byte allocation,
empty owners, loans, release and stopped-prefix counters over mathematical
integers. With Z3 available, run:

```sh
python -B tools/verify_hia_exit_accounting.py \
  --output /absolute/new-exit-accounting
```

The runner retains 15 inductive/exit queries, their 15 nonvacuity checks and
four countermodels to broken rules. Unknown results fail. It does not import
the production interpreter. Its aggregate drop guards do not prove
individual-owner borrow safety, implementation correspondence or
machine-integer overflow. Z3 remains in this experiment's trust base; it is
separate from Lean-kernel checking. See the
[shared exit-observation contract](../docs/HIA_COMMON_EXIT_OBSERVATION.md).

## Connection to actual delivered programs

The required chain is explicit language semantics, the stated property of an
accepted program, verified lowering or independent translation validation,
the actual emitted/linked/loaded bytes, and the declared execution environment.
The separate [Safe Core machine validation](../docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)
and [agent proof results](../docs/HIA_AGENT_PROOF_RESULTS.md) describe their
finite profiles and trusted assumptions.

The 114 mathematical declarations do not prove every HIA opcode, all pointer
representations, arbitrary FFI, concurrency, OS behavior or hardware behavior.
They do not justify setting whole-language soundness, whole-compiler
correctness, whole-native delivery or unconditional safety claims to true.
