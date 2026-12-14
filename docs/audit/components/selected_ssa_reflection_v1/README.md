# Selected SSA to positional-register reflection

**Status: SOURCE CANDIDATE. No preparation, Python AST, Source test or Lean
kernel run has been performed. V38 remains OPEN.**

This isolated component is based on Hepta commit
[2f338f92064e5b67f2d3b77f15ab4469ab4a67b1](https://github.com/TrillionniumFoundation/Hepta/commit/2f338f92064e5b67f2d3b77f15ab4469ab4a67b1),
tree 9c9c34ea948af14fa1ab79b5ea017403cf28fae8, and complete 3,394-file map
1f2588fae7193a8cf7a04144b11416c6cbbd435a. Its existing Source961 and Formal152
observations do not validate the new declarations below. This component changes
no existing file, source registration, workflow, profile or qualification count.

## The particular gap

The existing selected qualification exports verified Core SSA to a positional
instruction list and proves its result against addition modulo 2^32. Its
retained Python instruction map is not checked by that arithmetic theorem.

This candidate places a named SSA representation and an explicit positional
certificate in one Lean input. **checkCertificate** checks parameter slots,
instruction order, operand lookups, fresh output names, appended result slots,
operation/literal agreement and the returned name's exact slot. The new named
SSA evaluator resolves names in an environment; it does not call the positional
evaluator or the certificate checker.

The fixed selected-case theorem conjoins:

1. Exact certificate acceptance.
2. Existing register-machine WellFormed validity.
3. Named SSA and positional evaluation agreement for every pair of BitVec 32 inputs.
4. Agreement with the unchanged HiaSelectedCore.specification.

The candidate also uses the existing generic execute_total theorem.
These are intended kernel statements, **not completed proof observations**.

## Exact selected data

The input is unchanged
[selected_u32_bias.core.hepta](../../../../formal/selected_u32_bias.core.hepta),
Git blob 1e1e912cb6d4389771cf1881d96380a95edbd580, 1,017 bytes,
SHA256 e06a4ecd471ce2381140b51e89a08d39eed9809cea9e84788b4a7dff57d0d377.
Parameters are left → 0 and right → 1. The source returns restored → 5.

| Index | Named source operation | Operand slots | Output name / slot |
| --- | --- | --- | --- |
| 0 | int.add.wrap left right | [0, 1] | sum / 2 |
| 1 | const 17 | [] | bias / 3 |
| 2 | int.add.wrap sum bias | [2, 3] | biased / 4 |
| 3 | int.sub.wrap biased bias | [4, 3] | restored / 5 |

The original profile still requires explicit standalone primitive Core, one
function, two u32 inputs, one u32 return, no effects, one straight-line return
block, 1–128 operations and only constants/wrapping addition/subtraction. The
preparer calls the unchanged export_program, including verify_core and its
model-source guards. It does not replace them with a copied specification.

The new Lean representation has no branches, resources, other integer widths
or arbitrary Core extension mechanism. During preparation, entry-block
parameters must also equal the actual function parameters. This fixed-input
restriction does not broaden the product profile.

## Negative controls beyond arithmetic agreement

The positive fragment states that four malformed certificates are rejected.
A future kernel check must also reject four separate files asserting that
each of those certificates was accepted.

| Control | Change | Intended failed theorem suffix |
| --- | --- | --- |
| Wrong operand order | First emitted add and operand vector use [1, 0], while source names remain left, right | wrong_operand_order_accepted |
| Wrong output slot | First row claims slot 3, although the next slot after two inputs is 2 | wrong_output_slot_accepted |
| Wrong return register | Certificate returns sum at slot 2, while source returns restored at 5 | wrong_return_register_accepted |
| Wrong literal | Register literal is 18 while the source constant remains 17 | wrong_literal_accepted |

Output-slot metadata does not affect positional execution. Returning the
intermediate sum also satisfies the fixed addition requirement. Two additional
all-input declarations explicitly state that those variants still meet the
arithmetic requirement while failing reflection. Thus mapping checks add a
constraint that the old arithmetic theorem alone cannot establish.

The original selected-profile arithmetic mutations, register-safety mutations,
source allowlist and axiom restrictions remain byte-for-byte unchanged. Their
historical results are not results for this candidate.

## Files and preparation boundary

- HiaSelectedSsaReflection.lean is the fixed extension: named data, certificate,
  14 theorem declarations and four malformed certificates. It contains no
  import, command execution or native decision tactic.
- prepare.py prepares bytes only. It has no subprocess, Lean invocation,
  LLVM or native entry point.
- plan.json is disabled. Its kernel_execution, native_execution and
  product_qualification fields remain false even when preparation is enabled.
- This README states the scope and remaining obligations.

The component is outside formal/*.lean, so it does not change the existing
seven-model inventory or a CI selector. Its explicit string-valued names are
part of this separate reviewed fixed source. They do not relax the original
inventory's no-string source profile.

The preparer authenticates the complete map file and the exact 15-file read
set in its constants before importing the unchanged exporter. It checks the
same files after preparation and after writing inputs. It also authenticates
the new fragment and requires rendering the actual checked Core operations
and the existing exporter's mapping to reproduce its fixed selected-data
section exactly.

Positional operand vectors and output/return slots come from the actual
exporter's mapping, not from a recomputed Python mapping. Emitted operation
text is admitted only in the closed literal/add/sub grammar. Source names and
constants come separately from the checked Core. The remaining Python-to-Lean
data rendering is audited and hash-bound; it is not proved by Lean.

The commit/tree fields are fixed source references, not an observed Git HEAD.
The preparer checks a scoped read set, not every checkout file. A future
qualification controller must bind the full checkout and reviewed component
before launching a proof checker.

Outputs are one positive Lean input, four wrong-mapping inputs, original and
canonical Core bytes, the unchanged exporter's register input and mapping,
and a PREPARED_NOT_KERNEL_CHECKED receipt with complete pins and null kernel
results. A preparation receipt cannot establish a proof or product qualification.

## Future kernel acceptance, still unexecuted

Approve exact component bytes and an enabled preparation plan outside this
program, then use an isolated new process and a new output directory:

~~~sh
python -I -B docs/audit/components/selected_ssa_reflection_v1/prepare.py \
  --source-root /ABSOLUTE/FROZEN_2F_SOURCE \
  --source-map /ABSOLUTE/1f2588_SOURCE_MAP.json \
  --plan /ABSOLUTE/REVIEWED_PREPARATION_PLAN.json \
  --approved-plan-sha256 EXTERNALLY_REVIEWED_PLAN_SHA256 \
  --output-directory /ABSOLUTE/NEW_SELECTED_REFLECTION_INPUTS
~~~

No such invocation occurred during authoring.

A separately reviewed kernel step must retain the original Lean 4.19.0 lock:
archive SHA256 6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe,
executable SHA256 92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023,
and the unchanged 777-entry .olean list plus three original shared runtime
files. prepare.py cannot install or start that checker.

Keep the existing checker/support identity checks and original 60-second,
1-MiB-per-invocation observation boundary. Do not substitute an unpinned Lean
binary or pass new source under the old model allowlist. Reuse the existing
qualify_hia_formal_inventory.dependencies logic with the exact inventory for
this input. The positive input prints 22 theorem dependencies: eight unchanged
model declarations and 14 new declarations. Each negative adds one assertion.

Positive acceptance needs actual returncode 0, all 22 distinct dependency
reports, no errors or placeholder dependency, and only the original standard
axiom set: propext, Quot.sound, Classical.choice. Each negative needs actual
returncode 1 and an error at its intended assertion. Its 22 unchanged theorem
reports must still match the positive input. An implicit failed-goal dependency
in a rejected negative is not an accepted positive proof. Missing observations
or unexpected axioms cannot be relabeled as success.

A failed elaboration remains a failed candidate result. Source repairs receive
new bytes and review; they do not edit a retained observation.

## Open claims

Even a successful future replay would establish the explicit selected named
term's mapping and value agreement for all 2^64 input pairs under these two
Lean semantics. It would not establish:

- Python parsing, Core verification, exporter or input-renderer correctness.
- Soundness of the generic Boolean checker for every accepted program.
- Whole Core, arbitrary SSA/CFGs, loops, resources, traps, memory or concurrency.
- LLVM lowering, target instructions, relocation, ABI, loader/RX bytes or hardware.
- Runtime installation, execution permission, Native qualification or hostile-host attestation.

The fragment contains no sorry, custom axiom, admit, native_decide or widened
axiom allowlist. Existing qualification totals and V38 OPEN remain unchanged.
