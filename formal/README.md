# Retained HIA proof models and machine validation

This directory contains small, explicit mathematical models used by HIA
qualification. The current source inventory is listed below. A proof about one
of these models does not by itself prove the production verifier, exporter,
assembler, loader or complete HIA language correct. Historical qualification
results retain their original source identities; they do not qualify a later
checkout.

## Current Lean sources

| Source | Model and proved properties | Boundary |
| --- | --- | --- |
| `HiaSelectedCore.lean` | Positional-register `u32` literals and wrapping addition/subtraction; execution composes over appended instruction lists | Straight-line register model; the Python Core exporter is outside the definition |
| `HiaRegisterSafety.lean` | Defined register reads, total execution of well-formed code, logical register growth, and preservation by an unused final literal | Appended to the selected model by its qualification tool; no owners, memory, loops, traps or machine-code theorem |
| `HiaCapabilityRenaming.lean` | Capability name/root/parent relations, injective renaming, permitted projection, rank preservation and absence of parent cycles | Abstract capability identities and supplied structural premises |
| `HiaCapabilityLifecycle.lean` | Fresh owners and loans, guarded removal, structural/uniqueness invariants and traces | Extends the capability-renaming definitions; not allocator or pointer provenance |
| `HiaCapabilityBorrow.lean` | Compatibility, borrow suspension/restoration, access exclusion and preservation over traces | Extends the capability model; not an implementation correspondence or concurrency proof |
| `HiaInitializationPrefix.lean` | Prefix initialization, completion, independence of prior bytes and negative examples for omitted writes | Mathematical memory and natural-number indices; production loop recognition and machine lowering require separate checks |
| `HiaNduBudgetErasure.lean` | Minimum-cost selection on a finite tree and erasure of a redundant remaining-budget state | Nonnegative additive cost model; not arbitrary NDU optimality or measured economic benefit |

The capability files are dependent Lean modules. Do not treat an isolated
file, the absence of a textual placeholder, or a successful Python unit
test as a completed Lean qualification. A reproducible run must identify the
complete assembled proof input, imported support files, actual Lean binary,
theorem axiom dependencies and applicable negative controls.

`HeptaMemory.lean` and `HeptaCore.lean`, described by earlier versions of this
README, are no longer present in this tree. Their historical theorem counts
and retired harness results are not current-source proof coverage.

## Available qualification entry points

The pinned toolchain is Lean 4.19.0. Its executable and archive identities are
in [toolchain-lock.json](toolchain-lock.json); transitive support modules are
listed in [proof-dependencies.txt](proof-dependencies.txt). The optional installer
requires Python `zstandard`, fetches the official archive and verifies its hash.

Use new output directories. These commands are the retained reproduction
interfaces, not a claim that this checkout has already passed them:

```sh
python -B tools/bootstrap_verification.py --lean-only --directory /tmp/hia-proof-tools

python -B tools/qualify_hia_selected_formal.py \
  --lean /tmp/hia-proof-tools/lean-4.19.0/bin/lean \
  --output-directory /tmp/hia-selected-core

python -B tools/qualify_hia_register_safety.py \
  --lean /tmp/hia-proof-tools/lean-4.19.0/bin/lean \
  --output-directory /tmp/hia-register-safety

python -B tools/qualify_hia_initialization_prefix.py \
  --lean /tmp/hia-proof-tools/lean-4.19.0/bin/lean \
  --output-directory /tmp/hia-initialization-prefix
```

The selected-Core runner exports the actual admitted Core into the independent
register model and checks a separately written arithmetic requirement. Its
optional `--clang` execution is a separate finite observation.
The register-safety runner combines the selected and safety models and checks
an actual original/candidate rewrite with rejected mutations.
The initialization-prefix runner retains its own positive input and negative
controls. Each runner's source and executable identity checks remain required.

`tools/qualify_hia_ndu_budget_erasure.py` is a separate finite-model/native
comparison campaign. Its successful Python result must not be reported as a
Lean-kernel execution of `HiaNduBudgetErasure.lean`.

Details: [selected register safety](../docs/HIA_REGISTER_SAFETY.md),
[capability lifecycle](../docs/HIA_CAPABILITY_LIFECYCLE.md), and
[borrow/access model](../docs/HIA_CAPABILITY_BORROW_ACCESS.md).

## Common exit accounting

`hia_exit_accounting.py` independently models byte allocations, empty owners,
loans, release and stopped-prefix counters over mathematical integers:

```sh
python -B tools/verify_hia_exit_accounting.py --output /tmp/hia-exit-accounting
```

With Z3 available, the runner retains inductive/exit queries, their nonvacuity
checks and countermodels to broken rules; unknown results fail. It does not
import the production interpreter. Aggregate counters do not prove
individual-owner borrow safety, machine-integer overflow or implementation
correspondence. This is solver evidence, separate from Lean-kernel results.
See the [shared observation contract](../docs/HIA_COMMON_EXIT_OBSERVATION.md).

## Actual Core-to-machine validation

The independent Safe Core consumer lives in
`hepta/hia_safe_core.py`, `hepta/hia_safe_core_x64.py` and
`hepta/hia_safe_core_elf.py`. It checks exact supplied Core, ELF object and
final linked bytes rather than treating producer hashes as a semantic proof.

Its bounded unsigned, acyclic, single-function Linux x86-64 profile checks a
nonvacuous caller contract and four all-input violation obligations: memory
bounds, SysV stack/register preservation, terminal model outcomes and agreement
of return/abort/caller-memory effects. The independent Python semantics, Core
verifier, identified Z3 implementation and stated loader/caller contract remain
trusted. It is not a Lean proof of the complete ISA.

See [Safe Core machine validation](../docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)
for exact operation/ABI/resource bounds, immutable input rules, solver pinning,
negative controls and reproduction commands. The actual consumer must
separately bind verified bytes to authorized loading and execution.

## Remaining proof obligations

The models above do not establish whole-language soundness or absolute system
safety. Closing those claims requires explicit correspondence for the
production checker, source-to-Core mapping, lowering/encoding and target ISA;
the complete program also needs allocator, FFI, lifetime, concurrency and
runtime contracts. Hardware, fault and side-channel assumptions must be stated
for each claimed property.

A self-hosting fixed point shows agreement of compiler images under that
bootstrap experiment. It does not replace these semantic obligations.
Each target needs its own ABI, object-format, loader and execution qualification.
Results from another backend, emulator or target do not transfer automatically.

The [current implementation index](../docs/CURRENT.md) tracks product
acceptance separately from these mathematical and experimental profiles.
