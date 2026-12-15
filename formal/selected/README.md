# Named SelectedCore translation profile

This directory owns `HiaNamedSelectedCore.lean`, an explicit independent
mathematical source profile. The retained seven top-level models and their
114-theorem inventory remain owned by `qualify_hia_formal_inventory.py`.
Its file inventory, string-literal rejection and reviewed hashes are unchanged.
`formal/HiaRegisterSafety.lean` already belongs to that retained inventory;
the named profile consumes its exact existing bytes without moving it.

## What the kernel proves

`HiaNamedSelectedCore.compileNamed` converts a named SSA program to the existing
positional-register `HiaSelectedCore.Program`. The independent source
interpreter reads named values; it does not execute the compiled register list.
For every accepted named program and every pair of 32-bit arguments,
`accepted_program_total_and_refines` proves that both interpretations produce
the same value. `compile_correct` exposes the equality directly.

The accepted language has two distinct named u32 parameters, one straight-line
block, between 1 and 128 instructions, u32 literals, wrapping add/subtract and
one named return. Undefined operands, forward references, duplicate outputs,
reused parameter names and undefined returns are rejected. The retained module
also contains a nonempty four-step positive program and explicit rejection
theorems. Its 18 theorems join the eight exact existing register-model theorems.

This is a refinement theorem about an algorithm inside Lean. It does not
universally prove the production Python exporter, JSON parsing, the HIA verifier
or a machine-code implementation.

## Actual source binding

Run the independently named profile with the existing pinned checker:

```sh
python -I -S -B tools/qualify_hia_selected_named_translation.py \
  --lean /absolute/path/to/lean-4.19.0-linux/bin/lean \
  --core formal/selected_u32_bias.core.hepta \
  --output-directory /absolute/new/evidence-directory
```

The source checkout must use the portable reference defaults with no selected
HIA/Hepta native owner. This profile rejects installed-native default selection
and does not replace it. It performs no Core VM or native execution.

The raw JSON is independently projected to a named AST. The normal unchanged
`qualify_hia_selected_formal.export_program` checks the same source and emits
its real register Program and instruction map. The profile retains the entire
production export, extracts its Program using a closed grammar, checks the
mapping against both source operations and actual target fields, then copies
that exact target definition into the kernel input. A concrete `rfl` obligation
requires the proved Lean converter to produce that actual target. A second
theorem applies the general refinement theorem to all 2^64 argument pairs.

The profile checks the supplied source and a second valid source with its
first operation changed. For a constant it changes the u32 value; otherwise it
switches add/subtract. Both can be valid translations regardless of whether they
satisfy the old external x+y specification. An explicitly derived target with
a different return register must fail at the binding acceptance theorem.
This derived negative is never represented as a production exporter output.

Each of the two positive inputs prints all 28 theorem dependencies. Standard
axioms are explicitly bounded. The negative must leave the original 26
dependencies unchanged and invalidate only the two binding theorems. Every
Lean invocation keeps its original 60-second limit and retains command,
return code, timeout state, stdout and stderr. The 39 source inputs, original
input and 781 checker/support files are read before and after, including on
failure. The record is evidence under the observed source/host assumptions,
not authentication of a hostile producer or authority to execute a program.

`validate_report(report, directory)` recreates the raw projection and actual
Python export and reads the retained kernel streams. It starts no new Lean,
VM or native process. The caller must still establish who produced the
observations. `SELECTED_NAMED_EVIDENCE` lets the dedicated evidence tests read
a completed report without rerunning its kernel calls.

## Existing specification and CI

The original selected-formal qualifier, its fixed x+y theorem, and both real
changed-source negative controls remain byte-for-byte unchanged in this
candidate. The new translation profile does not run or replace that fixed
specification theorem. The canonical formal workflow has a separate
mathematical step after the retained original gates, before selecting native
proof owners. The frozen extended source is not silently given a tool it does
not contain.

The full existing formal workflow also has native and loaded-image jobs.
Adding this candidate does not mean that those jobs have run. Mathematical
profile evidence cannot qualify the entire source tree, installation, ISA,
loader, concurrency or memory behavior.

## Relationship to the external certificate work

The separately reviewed source version
`86b6350b3905692156ce584a7f29eea680316765` contains
`hia_selected_certificate.py`, a Boolean per-row mapping checker and
`checked_certificate_soundness`. That path retains an independent list-based
SSA environment. Its selected-machine helper binds only the fixed original
input to Python/Z3 final-image models and explicitly does not consume a Lean
terminal result.

This profile keeps its own functional-environment converter and does not import
that divergent branch or inherit its qualification. The smallest common data
interface is the same raw Core bytes, complete actual instruction map, exact
target Program and their digests. Connecting the two generic theorems also
requires an explicit semantic bridge between the two named environments.
Current export admission deliberately requires the retained complete export
shape; a later appended certificate export needs a separately reviewed adapter.
Neither a shared filename nor arithmetic agreement establishes that bridge.

The model bytes and concrete binding were independently verified before this
source integration, at evidence commits
`e356207b04fbbb24bb97e2a4ff20fc146b92482e` and
`d73e5b209db8d194ae094eed6cd7206c9a6f503f`. Their actual successes remain limited
to their identified source/profile and do not substitute for a new run of this
formal source candidate.

## Additional model correspondence profile

A second, explicit entry point now prepares the named translation and the
certificate model in one kernel input:

```sh
python -I -S -B tools/qualify_hia_selected_model_bridge.py \
  --lean /absolute/path/to/lean-4.19.0-linux/bin/lean \
  --core formal/selected_u32_bias.core.hepta \
  --output-directory /absolute/new/model-bridge-evidence
```

This entry point leaves the named-translation tool, its 28-dependency profile,
the seven top-level models and their 114-theorem qualifier unchanged. The
existing formal workflow is unchanged. Adding this source does not run any
workflow or grant this new profile a terminal qualification.

The four added mathematical files are exact source copies of the two reviewed
external SSA models and the explicit environment/compiler bridge. Their 63
theorems supplement the prior 26 generic theorems. The bridge's general 89
theorems were kernel-checked at evidence commit
`8306e50fdbd59d74ebe01e95172a6a025a002fc8`; that result does not by itself
qualify this new source adapter.

The adapter calls the unchanged real exporter once for each of the same two
valid source inputs. It retains every original export field and the complete
28-dependency named-binding input. The latter is an exact prefix of the extended
input. The actual instruction map supplies the certificate's input registers,
row indices, operand vectors, output registers, emitted operations and return
register. Incorrect in-range metadata is not repaired by this renderer; the
kernel must reject it. Names come from the retained independent raw-Core
projection and the proved `toSsa` conversion.

Five additional per-input theorems require certificate acceptance, exact
source decoding, equality between the certificate's register Program and the
actual emitted Program, exact compilation to that Program, and all-input
three-way semantic agreement. The last two apply the general
`checked_certificate_compiles` and
`checked_certificate_three_way_agreement` lemmas directly. Each positive
prints 96 dependencies: 89 generic, the two retained named bindings and these
five additional bindings.

The explicit wrong-return negative retains the original raw input and actual
map. It changes only the target's return register. Both the original named
acceptance equality and the new actual-export equality must fail at their
specific `rfl` sites. Exactly five dependent binding theorems may acquire
`sorryAx`; all other 91 dependencies must equal the original positive.
The negative is mathematical test data and is never called a production export.

The entry point uses the same three Lean invocations, each capped at 60 seconds,
the same one-MiB data/stream bounds and 781 checker/support files. It observes
all 45 source inputs and the original Core input before and after, including
failure. The receipt reader recreates the two exports and compares all retained
files and complete process observations; it starts no Lean, VM or native
process. `SELECTED_MODEL_BRIDGE_EVIDENCE` selects an existing completed report
for the three dedicated evidence controls. Five other controls inspect source
data without running Lean.

The generic compiler implication is one-way: an accepted certificate implies
the exact named compilation. This is not a proof that Python always generates
a certificate that will be accepted. JSON parsing, Python projection, exporter
correctness in general, receipt authenticity, ISA emission and loaded-machine
behavior remain separate boundaries. No claim about these boundaries, or about
whole-language or installed self-rebuild safety, follows from this profile.
