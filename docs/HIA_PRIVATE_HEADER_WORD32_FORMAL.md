# Private compiler header word-read proof

This proof workstream checks the local arithmetic and initialized-memory
obligations for the opt-in private header optimization. It preserves the
existing Lean 4.19.0 archive, executable and transitive-import lock. It uses
ordinary Nat bitwise lemmas and Omega; it adds no SAT dependency or native
decision axiom.

## Statements

The four-byte little-endian OR/shift expression fits 32 bits. An eight-byte
little-endian word fits 64 bits and, after masking with 4294967295, equals that
four-byte expression for every possible value of all eight bytes. The high
four bytes need not be zero.

The existing partial byte-memory model distinguishes initialized and absent
bytes. Filling the first 256 bytes makes every eight-byte read at an offset
at most 248 initialized. Ordinary byte writes preserve this property. A live
workspace of at least 1,048,576 bytes contains every such read.

Fourteen named theorems are printed with their axiom dependencies. The checker
rejects an unsuccessful Lean invocation, a missing theorem report, changed
source or checker files, and any reported sorryAx, native-reduction or
trust-compiler admission.

## Partial-memory read refinement

The model defines read32 and read64 as Option-valued reads from the same
partial memory. Under eight initialized bytes, both reads return a value and
masking the 64-bit result returns the 32-bit result. A third composition
theorem derives that equality after the 256-byte fill and any finite sequence
of ordinary byte writes. This joins the existing arithmetic and initialization
lemmas without assuming that absent upper bytes can be ignored. The original
eleven theorems and all their hypotheses remain unchanged.

The module experiment's canonical HIA is 477549 bytes, Git
4bba48ea35f011df44377232ba46595290298138; its complete Core JSON is 1190239
bytes, Git 4411ae7de7fb94ac192cdb5e07f388fd7016caa5. The new f127 helper uses
the internal slot and budget ABI and returns u64. The existing public borrowed
SafeCore u32-result profile does not admit that ABI. Relating this memory model
to the helper's exact 227 native bytes, its budget debit and caller invariants
remains a separate refinement obligation.

## Connection to the actual candidate

The separately observed candidate redirects 179 literal private-header reads
at offsets 0, 8, 24, 40, 56, 80, 88, 96, 112, 120, 224, 240 and 248. Eight
dynamic names-table calls retain the original byte reader. Actual entry
control-flow analysis must establish that the complete 256-byte fill precedes
these reads and that their callee closure preserves the same live workspace.
It must also establish the original private ownership and no concurrent
mutation requirements.

Original compiler source: 111838 bytes / Git 2262c014646b20267206418d4835a09c8c0da197.
Candidate source: 113722 bytes / Git 864dbd9a7c2a477b1e577af9ff16e6fa8f3a0c67.
Normal four-call evidence:
https://github.com/TrillionniumFoundation/Hepta/tree/9c51fb4c0ab87771d1fe889601721eed5dbda86d/docs/audit/evidence/native-archive-lz-branches-38b4/private-compiler-header-word-candidate-v1/native-ordinary/originals

The four actual compiler calls and their complete output/workspace comparisons
are separate execution evidence. These model theorems do not prove the HIA
parser, native emitter, machine decoder, linker, operating system, hardware or
all-input compiler correctness. They do not activate the optimization, replace
cold qualification, or authorize an installed native product.

## Reproduction

Use the existing pinned installer, then run the dedicated checker from the
exact committed source with HIA_PROOF_SOURCE_COMMIT set to its full commit.
The checker creates a new output directory, retains both Lean owner receipts,
all diagnostics and checked modules, and rereads all selected source and
installed checker files after the check. The source-dominance bridge and final
machine-code refinement remain explicit independent obligations.
