# Generic soundness for the existing selected SSA certificate checker

**Status: SOURCE CANDIDATE; preparation, AST, Source controls and Lean execution
have not been performed. The component plan is disabled. V38 remains OPEN.**

This isolated addition is based on Hepta
[e3675e4e1ccec0ae3f62fc48c29591ec7affe21a](https://github.com/TrillionniumFoundation/Hepta/commit/e3675e4e1ccec0ae3f62fc48c29591ec7affe21a),
tree 0b00482636876fd128f6d140b82819d03cf25c36. It changes none of the original
3,398 leaves. In particular it does not edit the separately tested 97750
product, its workflows or the original seven-model inventory.

## The actual gap and the new statement

The existing e367 fragment defines a Boolean checkCertificate, a named SSA
interpreter and a positional-register translation target. Its checked fixed
example proves agreement by separately simplifying both interpreters against
the same addition specification. It deliberately does not establish that every
certificate accepted by that checker is sound.

This candidate states a theorem about that exact existing checker:

For every SsaProgram source and Certificate certificate, if
checkCertificate source certificate is true, then:

1. registerProgram certificate is WellFormed at arity 2.
2. For every pair x,y of BitVec 32 values, positional execution equals the
   independent executeSsa source [x,y].
3. Both interpretations terminate with the same Word value.

The main declaration is
HiaSsaCertificateSoundness.checked_certificate_soundness. The supporting
checked_certificate_semantics theorem handles any argument list whose length
is exactly two. This length premise is essential: the named interpreter binds
an exact parameter list, while the positional machine receives the supplied
register list directly.

The premise is the original Boolean checker, not a replacement relation that
assumes semantic agreement. The proof does not add an acceptance branch or
weaken a rejected case.

## Scope inherited unchanged

The accepted named language has two distinct parameter names, one through
128 instructions, u32 literals and wrapping add/sub, fresh instruction output
names and an existing returned name. The certificate checks the exact input
slots [0,1], operation index, operand positions, appended output position,
emitted opcode/literal and final return position.

The production export_program remains unchanged. It first calls verify_core
and requires an explicit primitive Core, one function, two u32 parameters,
one u32 return, no effects, one return block, one through 128 operations and one
u32 output per instruction. The fixed data renderer also checks entry-block
parameter equality. The candidate does not prove that Python implements those
conditions correctly; it proves the correspondence inside the existing Lean
representations once the actual Lean checker accepts.

No arbitrary Agent program entry or new compiler profile is exposed. No
resources, CFG branches, loops, traps, other widths, native instructions,
relocations, loader, operating-system authority or concurrency are added.

## Induction invariant and concrete proof obligations

Aligned names registers environment relates three lists position by position:
every named SSA binding contains the same Word as the corresponding register.
The proof is about the existing readSsa and register read definitions.

| Layer | New obligation |
| --- | --- |
| Name lookup | A successful position lookup is in bounds and reads the same Word on both sides. An absent name is absent in the SSA environment. |
| Parameters | bindArguments produces an Aligned environment when the list lengths agree. |
| Checked operation | Exact opcode/literal and operand checks imply the original ValidOperation and agreement of the two actual evaluators. |
| Checked row | The original checkRows conditions expose freshness, exact row index and output slot, checked operation and checked suffix. |
| Execution prefix | checked_rows_simulate inducts over the actual instruction list; both steps append the same value and preserve Aligned for the enlarged name list. |
| Whole certificate | The returned-name lookup chooses the same final value. Original execute_total supplies totality under the proved WellFormed condition. |

The induction is not restricted to the four-operation selected example.
The original lower and upper instruction bounds remain in the checker facts.
They are not replaced by a new larger bound or a runtime timeout assumption.

The last two declarations instantiate the general theorem with the unchanged
selectedCertificate and selectedSsa. They recover the original fixed external
specification through the generic agreement theorem and the old independent
named-SSA arithmetic theorem. They do not use the old fixed
selected_semantics_agree theorem as a substitute for the new induction.

The fragment defines one new proof relation and 18 theorem declarations.
It does not redefine checkCertificate, checkRows, registerProgram, either
interpreter or the original specification.

## Four added files

- HiaSsaCertificateSoundness.lean: the general proof candidate.
- prepare.py: bounded input preparation using the pinned old preparer and
  unchanged actual exporter; no Lean, subprocess or native invocation.
- plan.json: disabled, with kernel_execution, native_execution and
  product_qualification always false for preparation.
- README.md: this scope and acceptance description.

The files live outside formal/*.lean and outside all product source
registration and CI selectors. The existing counts of 114 retained declarations and 152 tests
are unchanged. Previous selected-proof, Source, Formal and Native results are
not results for these new bytes.

## Exact source and data binding

The implementation base is e367. The original content source reference stays
2f338f92064e5b67f2d3b77f15ab4469ab4a67b1,
tree 9c9c34ea948af14fa1ab79b5ea017403cf28fae8, and the original map remains
Git blob 1f2588fae7193a8cf7a04144b11416c6cbbd435a,
937,917 bytes, SHA256
a9f81917260c9b961f354fd2a61ee686f039b2c127dcf6bdf6b69d71ba7c64a3.
This deliberate parent/content-base distinction is retained.

The new preparer authenticates that map, its 3,394 unique paths, all 15 original
content source rows, all four e367 component files and the new generic
fragment. The old preparer's exact source is authenticated before loading it.
The old renderer still obtains source names and operations from verified Core,
while positional mappings come from the unchanged export_program result.

The old input_files function must reproduce its exact fixed data and original
22 dependency targets. The new preparer retains its complete three-body
prefix, inserts the new fragment, and then prints 40 dependency targets.
For each negative, it retains the old false acceptance assertion byte for
byte after the new fragment. No arithmetic specification, mapping constant or
negative predicate is rewritten.

All seven low-level file/pin/write helper bodies are copied unchanged from the
e367 preparer. Input reads preserve canonical path, regular-file, single-link,
non-writable mode, same-descriptor and before/after identity checks.
Preparation accepts no arbitrary Core path. It has the original one-MiB
per-input-file bound and a one-MiB bound for all prepared output bytes,
including its final receipt. Output files use create-only writes in a new
directory.

The after snapshots repeat both original scoped source collections and the
new fragment. References to commits are not a claim that this preparer has
read the complete Git tree or observed HEAD. A future carrier must bind the
whole exact candidate, preparer and approved plan independently.

## Preparation and future kernel acceptance

Only after an external review may a separate enabled preparation-plan copy
be passed with its exact approved SHA256:

~~~sh
python -I -B docs/audit/components/selected_ssa_certificate_soundness_v1/prepare.py \
  --source-root /ABSOLUTE/FROZEN_E367_PLUS_COMPONENT \
  --source-map /ABSOLUTE/ORIGINAL_1F2588_MAP.json \
  --plan /ABSOLUTE/REVIEWED_ENABLED_PREPARATION_PLAN.json \
  --approved-plan-sha256 EXTERNALLY_REVIEWED_SHA256 \
  --output-directory /ABSOLUTE/NEW_PREPARED_INPUT_DIRECTORY
~~~

No such command has been run while authoring this candidate. The output
receipt must say PREPARED_NOT_KERNEL_CHECKED with null actual kernel and
returncode fields.

A future kernel transport must use the original Lean 4.19.0 toolchain:
archive SHA256
6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe,
binary SHA256
92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023,
and the unchanged support inventory. Preserve the original 60-second and
one-MiB observation boundary per kernel invocation.

The positive input must exit 0 and print exactly 40 distinct dependencies:
the old 22 plus all 18 new declarations. Every dependency must remain within
propext, Quot.sound and Classical.choice, with no error or placeholder
dependency.

Each of the four retained wrong-mapping inputs must exit 1 and print 41
dependencies. The 40 unchanged declarations must match the positive reports
exactly. The only added target is that control's false acceptance assertion;
the unique expected error must be at its recorded decide site, and any
implicit failed-goal dependency is confined to that target. A global
broken=True allowance by itself is insufficient.

The old fixed carrier expected 22/23; it cannot run this 40/41 inventory without
a new, explicit reviewed binding. No carrier or workflow is modified here,
and no automatic installation, execution or retry is introduced.

A failed elaboration or timeout must remain a failed observation. This
candidate has not passed the Lean parser, elaborator or kernel. Proof-source
repairs, if needed, receive new immutable identities and review.

## Remaining open claims

Even after successful kernel checking, the result would establish soundness
of this particular accepted straight-line SSA certificate language relative
to the two existing Lean interpreters. It would not prove the Python parser,
Core verifier, exporter, serializer or their refinement into those terms.
It would not prove whole Core, arbitrary SSA/CFG translation, native code,
LLVM, ISA/ABI, loader/RX bytes, hardware, Runtime authority or hostile-host
attestation.

The source introduces no placeholder, custom assumption, native decision
escape or expanded model allowlist. Current kernel execution and all new
qualification fields remain unperformed.
