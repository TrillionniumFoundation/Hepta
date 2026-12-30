# Portable scalar return values on x86-64

This experiment checks 11 supplied x86-64 Linux objects and their linked ELF
images. It covers the same explicitly exported, single-block Core v8 functions
as `hia_portable_assembly`. The inputs include unary `u8`, `u32` and `u64`
wrapping addition, multiplication and subtraction, a six-argument `u64`
polynomial and a zero-argument `u64` constant. The corpus digest pins all 11
documents and 868 expected example results before exports are added.

`verify.py` takes a directory containing `<name>.hepta`, `<name>.o` and
`<name>.so`. It reads the supplied artifacts and never invokes the code
producer, linker or generated functions. The in-memory entry point
`check_bytes(row, raw, obj, image)` uses `row["name"]` only to select the frozen
source and cases. The supplied assembly must parse to that exact Core document
with its sole explicit export. Both assembly spellings can denote the same
checked document. The retained report uses v1.

## What is checked

1. The existing private zero-import ELF binder checks the object, symbol suffix,
   linked executable mapping, identical text bytes, dynamic metadata and absence
   of relocations and imports. The report records offsets and hashes for replay.
2. `machine.py` consumes every byte of both text regions. It checks the wrapper
   prologue, argument stores, pointers, sole direct call to offset zero, result
   reload and balanced epilogues. Separate frames have aligned, bounded
   eight-byte cells. The body may read only initialized argument and spill
   cells, its saved result pointer and one stack probe with unknown contents.
   It writes its private frame and one designated wrapper result cell. The
   accepted encodings preserve the callee-saved registers and restore RBP and
   RSP. Unsupported bytes, different control transfers, invalid accesses and
   trailing instructions fail closed.
3. A separate evaluator uses Core's exact declared bit width. The machine
   interpreter starts from unconstrained 64-bit SysV input registers, including
   unused upper bits. It models IMUL low products, 32-bit destinations that
   clear the high half, and sign-extended immediate masks. Z3 asks whether
   the entire returned RAX can differ from the zero-extended Core result.
   Each query has no input preconditions. An `unsat` result covers every
   input in this model. The 868 examples are also evaluated independently
   against the decoded symbolic expression.
4. Five changes to both images preserve ELF binding while altering semantics.
   The checker records satisfying examples for an input mask, multiplier,
   arithmetic opcode, sixth register and constant. Seven further paired changes
   fail structural checks. A linked-only edit and a source-only edit fail
   their respective bindings.

## Replay

Use Linux x86-64, GNU ld 2.44, Python with z3-solver 4.15.4 and the matching
`z3` command. From the repository root set `BIN` to the absolute path of a
trusted private installation from `experiments/hia_portable_assembly`.

```sh
set -eu
D=experiments/hia_portable_x64_check
B=$(mktemp -d)
python -B "$D/rebuild.py" "$BIN/elf" "$B/products" --portable "$BIN/hia-assemble"
python -B "$D/verify.py" "$B/products" --queries "$B/queries" > "$B/result.json"
cmp "$D/result.json" "$B/result.json"
for expected in sat unsat; do
    for query in "$B/queries/"*."$expected".smt2; do
        test "$(z3 -T:30 "$query")" = "$expected"
    done
done
```

The rebuild step checks the G3 `elf` digest, renders the fixed test documents
as text, sends them to `elf assemble` and compares the objects with the
`x86_64-unknown-linux-gnu` route of `hia-assemble`. It then links each object
alone. For a standalone copy of the pinned G3 `elf`, omit `--portable` and its
argument. A different linker may change final file hashes or fail the closed
layout check. The first 11 counterexample searches return `unsat`. The five
mutated arithmetic or argument queries with concrete inputs return `sat`.
All 16 SMT-LIB files can be replayed without the assembler. Running the same
solver twice checks replayability only.

## Trust and limits

The entry assumptions are a normal SysV call, a valid return address, RSP
congruent to 8 modulo 16, and private mapped stack space below entry RSP
without address wrap or aliasing the image. The measured required stack
depths are 696, 808 and 1,048 bytes, including saved frame pointers and the
inner return address. The execution model assumes normal instruction behavior
without faults or concurrent interference. It observes the return register,
control flow and permitted stack accesses. It makes no timing or side-channel
claim.

The Python parser and Core checker, ELF checks, hand-written instruction
semantics, reference evaluator, Z3, ABI, loader and hardware are trusted.
The report describes the supplied shared images. It does not certify a
separately linked caller, a running process, arbitrary HIA, or the assembler
itself. The experiment grants no production admission, performs no native
execution and leaves the existing Safe Core profiles unchanged.
