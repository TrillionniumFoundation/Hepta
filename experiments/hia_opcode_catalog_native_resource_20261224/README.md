# Explicit native opcode catalog byte resource (Linux x86-64, no default routing)

The frozen public CLI opcode-catalog **data**, not its admission authority,
dispatch, parser or service, is now independently emitted by native HIA in
seven bounded read-only source slices. The exact checked v8 and v9 JSON files
are independently matched against actual Python `opcode_catalog` plus
`output_json` pretty serialization including trailing newline, not against
handwritten equivalent JSON. The byte identities are in `pins.json`.
The slice order is fixed by catalog version and offset; each slice is at most
8192 bytes. The existing bounded pure resource author is unchanged. New
catalog-specific exports and module names do not replace the original
descriptor profile or its pins. The HIA code uses ordinary v8 scalar Core;
the data includes both v8 and v9 catalog metadata.

An independent structural checker verifies the actual admitted Core for each
slice, not merely the author output or prior resource proof. Every valid
unsigned 64-bit index is covered by a disjoint comparison interval and every
word literal is independently checked against the exact bytes, including
zero padding. The complete invalid interval returns zero in the Core shape.
Four changed but independently admitted Core programs are refused by this
exact-data proof: one word, invalid return, length and partition pivot.
Optimized Python refuses before work. This is a source-level proof of the
finite literal query, not universal machine ISA refinement.

## Actual native bounded qualification

Exact parent #1547 commit `602a667de5125103ae3155b8437ac2fd89a03887`,
tree `962612386ae81e0de91d56c3e659bf860b413adc`. The original
`admit_cold_build` admitted the actual prior PASS on that exact source and
B3 SHA b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96.
A later same-source cold repeat **failed**, retained separately. No claim
that the cold gate is stable or this new experiment tree is itself
cold-qualified. Inputs are explicit external source slices relative to that
prior admitted compiler.

Actual B3 native direct invocation emitted all seven ELF objects twice with
identical bytes; every short-output capacity control was transactional.
GNU ld linked actual object bytes only, no foreign imports, relocations,
initializer or host code generation. The seven separately owned sealed
native observer processes compared complete original object/linked/live RX
text before/after, refused unrelated sealed inodes and read every word.
All 6,174 valid words, 14 length/count and 35 full-width invalid-index calls
passed (6,223 total). Complete v8 23,816 and v9 25,575 bytes recovered
exactly, with one checked zero padding byte. Outer owner passed under the
unchanged 180+3s budget, children under 20+3s, no orphaned children.
An earlier development harness import failure under isolated Python had no
native observations, and the corrected rerun is separately reported.
The precise proof rows, executable identities and outcomes are retained in
`evidence/observed-catalog-resource.json` without private paths.

Run `author.py --source-root <exact-parent> --check` and
`check_shape.py <exact-parent>`, then `test_shape_controls.py <exact-parent>`.
Run `qualify.py build --source-root <exact-parent> --compiler <actual B3>
--cold <exact passing report> --repeat-failed-cold <exact failed repeat>
--output <new private output>` under the original process owner budget.
The explicit admission checks and original cold report digest refuse changed
or failed evidence.

This is one native static data component. No default CLI/MCP/install route
changed; no admission authority granted by catalog inclusion, no whole-stack
HIA, general machine refinement or production claim.
