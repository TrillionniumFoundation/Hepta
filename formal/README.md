# Retained abstract proofs and final-machine-byte validation

The top-level formal inventory contains ten Lean model files. They are
executable proof inputs, not a claim that the complete HIA implementation is verified. The
`HIA formal and final machine bytes` workflow replays these exact files on
every pushed or proposed head, checks every theorem's axiom dependencies,
and retains the kernel's positive and deliberately broken-model output.
Five Lean sources under `selected/` belong to the separately qualified
named-SSA source-to-model profile described below. `HiaCountedLoopControl.lean`
and `HiaCountedControlBindings.lean` belong to the additional counted call/CFG
control profile. These sources
are separate from the top-level ten-model inventory.

## Current model inventory

| Source | Property proved within its explicit model |
| --- | --- |
| `HiaSelectedCore.lean` | Composition of a selected straight-line wrapping-u32 register machine |
| `HiaRegisterSafety.lean` | Defined register reads, total selected-machine execution, and dead-literal preservation |
| `HiaCapabilityRenaming.lean` | Injective capability renaming, closed graphs, and finite-trace rank preservation |
| `HiaCapabilityLifecycle.lean` | Structural preservation of allocation, borrowing, and release transitions |
| `HiaCapabilityBorrow.lean` | Guarded borrow compatibility, suspended-parent access, and trace exclusivity |
| `HiaCapabilityCalls.lean` | Parameter/returned-loan context conditions, exact frame projection and safety under capability-list permutation |
| `HiaCapabilityCallCfg.lean` | Preservation across recorded operation/call/CFG edges and arbitrary finite repetition of a certified resource cycle |
| `HiaInitializationPrefix.lean` | Initialization prefixes, exact completed bounds, and incomplete/strided counterexamples |
| `HiaNduBudgetErasure.lean` | Budget erasure for a finite deterministic tree of nonnegative scalar costs |
| `HiaScalarRecursivePrefix.lean` | Composition of explicitly bounded scalar event prefixes, actual call/return continuations, first-trap precedence and semantic cutoff reasons |

The call/CFG additions describe recorded capability states. A valid call must
include its guarded parameter binding, returned-loan relation and actual body
trace. The graph theorem preserves the three stated capability invariants over
every finite admitted walk. These model premises do not establish scalar branch
feasibility, a heap/stack implementation, a concrete interpreter execution or
termination; the exporter-to-model correspondence remains a separate obligation.

The combined replay expands the reviewed local imports directly from source
and uses no cached project `.olean` files. A missing or newly added model is a
failure until the inventory is explicitly reviewed. Standard axiom dependencies
are limited to `propext`, `Quot.sound`, and `Classical.choice`; custom axioms and
`sorryAx` cannot qualify a positive theorem. A semantic change to capability
kind renaming must be rejected at the intended preservation theorem. Separate
mutations of the scalar-prefix first-trap rule and call-depth cutoff must also
be rejected at their named theorems, while the original models' axiom
dependencies remain unchanged.

Lean elaboration can execute metaprograms. This command is therefore **not a
sandbox for arbitrary Lean input**: the ten reviewed model source hashes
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

The scalar-prefix model is a separate finite relation. Its explicit entry
`verify_scalar_recursive_prefix` may return `prefix_verified` only for the
declared event and call-depth limits. The existing acyclic scalar verifier and
optimized-artifact builders retain their original refusal of recursion. The
new relation makes no whole-program, termination, recursive-native or adoption
claim; see [its semantic and evidence contract](../docs/HIA_SCALAR_RECURSIVE_PREFIX.md).

## Selected source-to-model profile

The [selected main profile](selected/MAIN_PROFILE.md) has its own
`HIA certificate-extended selected proof` workflow and proof-source bindings.

| Source under `selected/` | Role within the selected profile |
| --- | --- |
| `HiaNamedSelectedCore.lean` | Named SSA semantics and correctness of its accepted translation to positional registers |
| `HiaSelectedSsaBridgeSpec.lean` | Selected source and mapping specification used by the model bridge |
| `HiaSelectedSsaBridgeProof.lean` | Named/source semantic agreement and the selected mapping bridge |
| `HiaSelectedSsaReflection.lean` | Explicit reflected mapping checks and their selected obligations |
| `HiaSsaCertificateSoundness.lean` | Soundness of the accepted mapping evidence for the selected register model |

The executable intake is limited to a standalone v6 Core with two `u32`
parameters, one `u32` result, one straight-line block, 1--128 operations and
only constants, wrapping addition and ordered wrapping subtraction. The general
Lean model theorems and the binding of two actual raw inputs have distinct
roles. Neither establishes correctness of the whole Python exporter, general
Core verifier or native backend. The top-level inventory retains the original
126 theorem declarations and adds 11 explicit scalar-prefix theorems, for 137
outputs per complete replay. Those outputs
and this profile's 28/96 outputs per positive input overlap in dependencies;
they are not independent counts of language features or a coverage percentage.

### Observed qualification at the audited commit

For `8d2c2a8cbc6f92454ccab160e86574404c23b9a6`, GitHub reports the
[formal run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654521)
and the [selected-profile run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654697)
as successful. The formal job log reports the seven-model, 114-theorem kernel
replay. The selected job log reports 29 source controls, two actual inputs for
each named/model-bridge qualifier, and seven retained-evidence controls.
The original fixed-specification gate also passed in that selected job.
These observations qualify their stated profiles at that exact commit; a
subsequent source revision requires its own workflow evidence.

The selected workflow uploads a separate artifact of original proof outputs.
The audit also reconstructed its complete log-embedded package: 379 contiguous
frames, 4,652,073 payload bytes and 96 original files, with the advertised
payload SHA256 and every original file's size/SHA256 verified. The first audit
parser mistakenly omitted two rows carrying a leading UTF-8 BOM before their
timestamps; stripping only that log-row prefix recovered both frames from the
original copy. No missing proof bytes were invented or taken from another run.
The retained named/model-bridge streams, dependency outputs, process results
and 34/40 source-file byte identities were checked for consistency. This is
readback of the original CI proof evidence, not a new local Lean invocation.

## Reproduce the kernel checks

The [counted call/CFG control profile](../docs/HIA_COUNTED_CALL_CFG_CONTROL.md)
checks the actual positive comparison, unit subtraction and simultaneous
scalar edge bindings of admitted returned-loan loops. Its independent kernel
replay combines decreasing counters and exact normal event formulas with the
existing resource graph. Its reflected scalar binding checker now has a Lean
soundness proof: accepted original constants, operation output slots and
simultaneous edge arguments connect normally completed cycles and the zero
exit to the actual input count. The original resource, selected-SSA and top-level
model gates remain required. A bounded CPython observer reads the original
invocation frames without replacing evaluator methods; each finite trace is
checked against its original instructions, simultaneous edges and nested call
intervals, and its actual counter sequence supplies a Lean witness. These
observations must match independent ordinary executions. Complete normal control cycles, finite actual VM
observations, heap execution and general implementation refinement have
separate scopes in its report.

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
and loader metadata, and asks the pinned Z3 4.15.4 solver to discharge its
stated obligations. It rejects unknown answers. The supplied-artifact route
does not invoke the producer or require canonical instruction encoding.

```sh
python -m pip install z3-solver==4.15.4.0
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_formal_inventory \
  tests.test_hia_safe_core tests.test_hia_safe_core_artifact \
  tests.test_hia_safe_core_loader_contract \
  tests.test_hia_safe_core_unsigned_casts tests.test_hia_safe_core_cmovne
```

This gate requires Linux x86-64 and GNU `ld`; a skipped test is a failure.
Its negative controls include changed arithmetic, ABI preservation failures,
borrowed-memory errors, altered relocation and loader authorities, retained
solver queries, unavailable solvers and mismatched final images. Consult
`hepta/hia_safe_core.py` for the exact admitted profile, limits and assumptions.

## Verified bytes and the loading boundary

The bounded Safe Core profile checks a nonvacuous caller contract and
all-input obligations for memory bounds, SysV stack/register preservation,
terminal outcomes, and agreement of return, abort, and caller-memory effects.
Its immutable input and execution binding rules are documented in
[Safe Core machine validation](../docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md).

An explicit [scalar-call profile](../docs/HIA_SAFE_CORE_SCALAR_CALLS_V1.md)
also checks supplied x86-64 objects and final ELF images for two to four
straight-line unsigned functions in a nonrecursive call graph. Its independent
source semantics preserves simultaneous argument binding, repeated shared
callees and propagated traps. Machine validation tracks each exact nested
call/return site. The original single-function profiles stay closed; this
extension does not establish recursive, looping, borrowed or general CFG calls.
The consumer must separately bind verified bytes to authorized loading and
execution; checking an artifact or trusting a producer digest alone does not
establish that relationship.

The separate [v9 word-memory profile](../docs/HIA_SAFE_CORE_WORD_MEMORY_V3.md)
extends the single-borrow x86-64 model with bounded 64-bit little/big-endian
loads and stores. It does not prove owned word memory or the self-hosted
word-memory lowering. The same formal workflow also checks the
[ARM64 supplied-object profile](../docs/HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md)
for a straight-line unsigned scalar subset in macOS Mach-O and Android ELF
objects. That profile verifies supplied object semantics; final linking,
loaded-image identity and target-device execution remain separate obligations.

`tools/qualify_hia_ndu_budget_erasure.py` is a separate finite-model/native
comparison campaign. Its Python result is not a Lean-kernel execution; the
combined formal inventory above performs the retained Lean proof replay.

## Remaining proof boundary

Kernel checking the abstract models does not establish implementation
correspondence for the Python checker, assembler, independent x86 decoder,
ELF/ABI model, allocator, FFI, concurrent runtime or hardware. Safe Core still
trusts its independent Python semantics and Z3. Its acyclic, bounded model is
not whole-language coverage. Neither receipt authorizes loading, execution
or adoption, and neither sets `whole_language_soundness_proved` to true.

The independent `hia_exit_accounting.py` mathematical model and
`tools/verify_hia_exit_accounting.py` retain their separate solver-based scope.
Historical references to removed `HeptaCore.lean`, `HeptaMemory.lean`, and
retired mixed-language/QEMU harnesses are not current proof entry points.
