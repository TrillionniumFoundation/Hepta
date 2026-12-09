# Retained abstract proofs and final-machine-byte validation

The repository contains seven Lean model files. They are executable proof
inputs, not a claim that the complete HIA implementation is verified. The
`HIA formal and final machine bytes` workflow replays these exact files on
every pushed or proposed head, checks every theorem's axiom dependencies,
and retains the kernel's positive and deliberately broken-model output.

## Current model inventory

| Source | Property proved within its explicit model |
| --- | --- |
| `HiaSelectedCore.lean` | Composition of a selected straight-line wrapping-u32 register machine |
| `HiaRegisterSafety.lean` | Defined register reads, total selected-machine execution, and dead-literal preservation |
| `HiaCapabilityRenaming.lean` | Injective capability renaming, closed graphs, and finite-trace rank preservation |
| `HiaCapabilityLifecycle.lean` | Structural preservation of allocation, borrowing, and release transitions |
| `HiaCapabilityBorrow.lean` | Guarded borrow compatibility, suspended-parent access, and trace exclusivity |
| `HiaInitializationPrefix.lean` | Initialization prefixes, exact completed bounds, and incomplete/strided counterexamples |
| `HiaNduBudgetErasure.lean` | Budget erasure for a finite deterministic tree of nonnegative scalar costs |

The combined replay expands the reviewed local imports directly from source
and uses no cached project `.olean` files. A missing or newly added model is a
failure until the inventory is explicitly reviewed. Standard axiom dependencies
are limited to `propext`, `Quot.sound`, and `Classical.choice`; custom axioms and
`sorryAx` cannot qualify a positive theorem. A semantic change to capability
kind renaming must be rejected at the intended preservation theorem.

Lean elaboration can execute metaprograms. This command is therefore **not a
sandbox for arbitrary Lean input**: the seven reviewed model source hashes
are pinned in the runner before any model reaches the kernel process. Updating
a model requires an explicit review and profile update, then a real replay;
the hash check itself is not a theorem proof. Additional lexical diagnostics
reject hidden axioms, omitted theorem declarations and unreviewed elaboration
entries such as `run_tac`. The actual positive and semantic-mutation kernel
runs remain mandatory after the source-profile check.

The original selected-Core, register-rewrite and initialization-prefix
qualification commands also run, including their original negative mutations.
The selected-Core commands reverify actual Core inputs before exporting them
to their Lean model. This binding does **not** prove the Python exporter or
verifier correct.

## Reproduce the kernel checks

The private installer authenticates the complete official Lean 4.19.0 archive
against `toolchain-lock.json` before extraction and installs the checker,
shared runtime and reviewed `.olean` support. It does not change system
directories or shell configuration. `tar` and `zstd` must be available.

```sh
python -B tools/install_hia_proof_checker.py --destination /tmp/hia-proof-checker
python -B tools/qualify_hia_formal_inventory.py \
  --expected-head FULL_40_CHARACTER_FROZEN_COMMIT \
  --lean /tmp/hia-proof-checker/lean-4.19.0-linux/bin/lean \
  --output-directory /tmp/hia-formal-inventory
```

Both directories must be new. Supply `--archive /path/to/lean-4.19.0-linux.tar.zst`
to reuse a downloaded archive; its full SHA-256 is still mandatory. The proof
receipt binds model bytes, the runner, the actual kernel, its support manifest,
the complete theorem inventory, and positive/negative diagnostics. These are
verification dependencies, not HIA program runtime dependencies.

Use the independently frozen commit for `--expected-head`. CI checks out the
pull request event's head directly, passes that exact identity to the checker,
and names evidence with it. A same-tree synthetic merge, wrong head, dirty tree,
or modified bytes hidden by Git index hints cannot satisfy this check. Both
before/after inventories are read from the raw Git tree and actual file bytes.

When supplying `--lean` directly, use the private installation produced by the
pinned-archive installer (or independently authenticate the same release).
The replay pins the kernel executable, records its support files, and requires
them to remain unchanged; recording an arbitrary pre-existing support directory
alone does not establish its publisher provenance. CI obtains that provenance
from the authenticated archive installation.

Run the original selected-input mutation gates with the same checker:

```sh
for profile in selected_formal register_safety initialization_prefix; do
  python -B "tools/qualify_hia_$profile.py" \
    --lean /tmp/hia-proof-checker/lean-4.19.0-linux/bin/lean \
    --output-directory "/tmp/hia-$profile" || exit 1
done
```

## Final machine bytes

Safe Core is a separate translation validator. It independently models the
admitted Core and supplied final ELF/x86-64 bytes, binds symbols, relocations
and loader metadata, and discharges five explicit obligations. The selected
native route uses HIA Core/machine projections and the admitted HIA CNF solver.
The Python reference route uses the independent Python models and pinned Z3
4.15.4; selected helper routes record their actual HIA and host dependencies.
Read the result's checker, solver, profile and assumptions rather than inferring
its implementation from the shared `smt_validated` status. Unknown answers
reject. The supplied-artifact route does not invoke the producer or require
canonical instruction encoding.

The exact profile remains part of the proof subject. The versions are
cumulative scalar extensions, not whole-language or cross-platform proofs:

| Profile | Scalar domain added to the preceding profile |
| --- | --- |
| v1 | Unsigned u8/u32/u64/usize, Boolean and the stated bounded borrowed-byte operations |
| v2 | u16 and checked unsigned casts |
| v3 | Checked unsigned negation and left/right shifts |
| v4 | Checked unsigned multiplication |
| v5 | Checked unsigned division and remainder |
| v6 | Signed i8/i16/i32/i64/isize and mixed-sign casts |

All six retain one primitive function, one scalar return, at most 16 acyclic
blocks and 64 operations, at most one borrowed range, and the Linux x86-64
SysV/ELF boundary. General calls, loops, allocation, owner transfer, concurrency
and other target ISAs are outside this profile. The
[complete profile specification](../docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)
defines the admitted operations, instructions, loader shape and caller contract.

The following source-tree gate includes reference API tests and explicitly
selected native decoder/CNF controls. It also requires the matching cold-built
helpers named by `HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST` and
`HEPTA_HIA_CNF_MANIFEST`. The
[formal workflow](../.github/workflows/hia-formal.yml) constructs these from its
current cold report before running this gate. Z3 installation alone leaves the
native controls unconfigured, and their skips must fail the complete gate.
Success here does not qualify an installed native checker or Worker.

Use a fresh virtual environment with the solver installed inside it: the
independent-consumer tests use Python's isolated `-I` mode, which excludes
user-site packages. In the command below, both helper selectors must already
name their actual current-source manifests; an older source's manifests cannot
qualify this checkout.

```sh
python -m venv /tmp/hia-proof-env
/tmp/hia-proof-env/bin/python -m pip install z3-solver==4.15.4.0
/tmp/hia-proof-env/bin/python -I -c 'import z3; assert z3.get_version_string() == "4.15.4"'
/tmp/hia-proof-env/bin/python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_formal_inventory \
  tests.test_hia_safe_core tests.test_hia_safe_core_artifact \
  tests.test_hia_safe_core_loader_contract \
  tests.test_hia_safe_core_unsigned_casts tests.test_hia_safe_core_cmovne \
  tests.test_hia_safe_core_unsigned_shifts \
  tests.test_hia_safe_core_unsigned_multiply \
  tests.test_hia_safe_core_unsigned_division tests.test_hia_safe_core_signed
```

This gate requires Linux x86-64 and GNU `ld`; a skipped test is a failure.
Its negative controls include changed arithmetic, ABI preservation failures,
borrowed-memory errors, altered relocation and loader authorities, retained
solver queries, unavailable solvers and mismatched final images. Consult
`hepta/hia_safe_core.py` for the exact admitted profile, limits and assumptions.

## Installed solver identity

The Python reference validators also check the complete installed solver inputs:
raw wheel RECORD entries, required native payloads, distribution provenance,
binding hashes and the library path actually loaded by ctypes. Each proof keeps
fresh bounded observations at its start and end; a missing or changed payload
produces an unavailable/unknown result. The source tests in
`tests.test_hia_solver_environment` include missing-file, symlink, race and
same-size import-time mutation controls.

This admission binds the observed installation. It does not attest loaded
Python bytecode or arbitrary native memory, and it does not establish publisher
provenance for an unsigned installation.

## Verified bytes and the loading boundary

The bounded Safe Core profile checks a nonvacuous caller contract and
all-input obligations for memory bounds, SysV stack/register preservation,
terminal outcomes, and agreement of return, abort, and caller-memory effects.
Its immutable input and execution binding rules are documented in
[Safe Core machine validation](../docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md).
The consumer must separately bind verified bytes to authorized loading and
execution; checking an artifact or trusting a producer digest alone does not
establish that relationship.

`tools/qualify_hia_ndu_budget_erasure.py` is a separate finite-model/native
comparison campaign. Its Python result is not a Lean-kernel execution; the
combined formal inventory above performs the retained Lean proof replay.

## Remaining proof boundary

Kernel checking the abstract models does not establish implementation
correspondence for the implemented checker, assembler, independent x86 decoder,
ELF/ABI model, allocator, FFI, concurrent runtime or hardware. The implemented
HIA Core/machine projections and CNF solver remain trusted on the native route;
the Python models and Z3 remain trusted where the reference route uses them.
Moving a checker or solver into HIA does not establish that correspondence.
Its acyclic, bounded model is not whole-language coverage. Neither receipt
authorizes loading, execution or adoption, and neither sets
`whole_language_soundness_proved` to true.

Closing that boundary requires a kernel-checked relation between the admitted
Core semantics, the actual instruction/ELF models and their implementations,
plus solver correctness or independently checked proof certificates. Extending
the profile requires the new operation, control-flow, memory and ABI obligations
and their negative controls. The existing loader, caller-memory and execution
authorization assumptions remain separate obligations.

The independent `hia_exit_accounting.py` mathematical model and
`tools/verify_hia_exit_accounting.py` retain their separate solver-based scope.
Historical references to removed `HeptaCore.lean`, `HeptaMemory.lean`, and
retired mixed-language/QEMU harnesses are not current proof entry points.
