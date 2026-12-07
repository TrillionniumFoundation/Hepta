# AArch64 compact constant selector: a scoped symbolic check

`tools/qualify_hia_aarch64_wide_move_proof.py` checks the exact admitted
`a64_constant` author AST against a separate bit-vector model of 64-bit AArch64
MOVZ, MOVN and MOVK. It is an inspection tool. It neither emits a release nor
executes, installs or grants authority to a target program.

The admitted selector is the 2,723-byte file
`tools/hia_selfhost_aarch64_compact_codegen.py`, SHA-256
`e1cd17ee816c4e61d226a821d9a370c381913c29ab33293deec92a98f7d172d2`,
as published in source commit `2fbbbdd05c921aa901565adea047911f8a3aab60`, tree
`8796d1a35cf8c56ccdd12d1afd114ec0dcb7352c`.
Empty AST fields are explicitly retained when the Python API supports that
option; the exact structural pin is unchanged across the audited Python 3.12
and 3.14 representations. The constant function AST has its own fixed SHA-256
`2e2a48aef07cf4993c386405044236b444a38f4885e1493708a5d0bb949ff815`.
The memory selector in the same file is outside this proof.

## Property and complete domain

Each of the four 16-bit parts of a `u64` value belongs to exactly one class:
zero, 65,535, or another value. The tool saves a separate SMT query showing that
the 81 combinations cover every 64-bit input. Within each class, symbolic
execution follows the actual, pinned Python author AST with unsigned 64-bit
operations. Every symbolic branch must be decided by the complete class;
unknown solver results or ambiguous branches are errors.

For every value in each class, every destination encoding 0–31 and every initial
destination value, the checked result states:

- The author emits between one and four complete 32-bit wide-move words.
- All words name the same destination. The first initializes with MOVZ or MOVN;
  later words use MOVK and write distinct halfword positions.
- For registers 0–30, the resulting modeled register equals the requested value,
  independently of its initial contents. Destination 31 denotes XZR in this
  instruction family; it discards writes and does not refer to SP.
- The instruction count equals
  `min(max(1, 4 - zero_parts), max(1, 4 - all_one_parts))`, with the author's
  explicit tie rule. This checks this family-specific count rule. It does not
  prove global instruction optimality over all AArch64 instructions or program
  contexts, and does not establish a useful-result lower bound for XZR.

The 81 saved counterexample queries must all be `unsat`. Three deliberately
incorrect author ASTs must produce `sat`: replacing MOVN with MOVZ, replacing
MOVK with MOVZ, and shifting the halfword field by 20 instead of 21. Every saved
negative witness must use register 0–30, reproduce the symbolic words when the
mutated author is executed with concrete integers, and produce an incorrect
value under a separate integer bitfield decoder. A witness that only violates
an instruction-count or format condition is insufficient.

## Run and inspect

The observer uses Python and `z3-solver`. Run it from the repository root with
an output directory that does not already exist:

```sh
python -m tools.qualify_hia_aarch64_wide_move_proof \
  --selector tools/hia_selfhost_aarch64_compact_codegen.py \
  --selector-sha256 e1cd17ee816c4e61d226a821d9a370c381913c29ab33293deec92a98f7d172d2 \
  --output /tmp/hia-a64-wide-move-proof
python -m unittest discover -s tests -p test_hia_aarch64_wide_move_proof.py -v
```

The output includes `REPORT.json`, 85 complete SMT-LIB queries and their
expected results: one coverage query, 81 class queries, and three counterexample
queries. The selector and the observer itself are each read through a bounded,
nonblocking, single-link regular-file reader. Their complete bytes and file
identities must remain equal through the end of the run. FIFO, symlink, hardlink,
oversize sparse input, in-place input mutation, and altered encoding AST controls
exercise these refusal paths. The per-solver-query timeout is five seconds;
unknown or timed-out queries never qualify as proofs.

The original audited run used Python 3.12 and Z3 4.15.4. A separate read of the
exact selector on Python 3.14.4 found that its default AST dump omits empty
fields; requesting complete empty fields reproduced the original AST hash.
This observer makes that request explicitly and preserves the exact AST guard.
The complete corrected observer, all seven admission controls and all 85 saved
queries also passed on Python 3.14.4. The original observer refusal on that
interpreter remains in the evidence. A first audit controller prevented its own
256 MiB sparse negative fixture with an unrelated 1 MiB child file-size limit;
that failed run is retained. Only the unit-test child allowance was corrected
to fit the fixture; the observer's 1 MiB input read bound and exact AST guard
were unchanged. All 85 emitted queries were also replayed in
separate Z3 command-line processes with the expected results and empty stderr.
That replay checks serialization and a separate execution path through the same
solver. It is not an independent solver or proof-certificate checker.

## What remains trusted and unproved

The trusted inputs include the Python AST-to-bit-vector bridge, the explicit
wide-move semantic model, Python and Z3 implementations, and the execution
environment. No machine-checked ARM ISA specification or independently checked
solver certificate is supplied here. The following are expressly outside scope:

- Correct lowering of the author into HIA and correct HIA-to-machine translation.
- Emitter buffer capacities, stores, trap behavior and resource accounting.
- The memory selector, ABI, ELF loader, syscall layer, concurrency and runtime.
- Whole-language safety, all programs, all platforms or physical hardware safety.
- Native cold build, installation, MCP qualification or a universal performance
  advantage over other languages.

The actual 120-process Android component qualification belongs to the separate
source commit `2fbbbdd05c921aa901565adea047911f8a3aab60`. Adding this observer does
not transfer that qualification to a newer source commit. The proof and the
native measurements are separate evidence with explicit input identities.
