# Universal register results for the twelve AArch64 pair selectors

[PairSelect12.lean](PairSelect12.lean) decodes the three complete
little-endian instruction words. The first and last must encode
`CMP W0,W1` and `RET X30`. The middle word must be a 32-bit
`CSEL W0` using different sources from W0 and W1, with one of EQ, NE,
LO, LS, HI or HS. The decoder extracts Rn, Rm and cond, then checks every
fixed bit. The twelve literal definitions use the same relation and
operand-order indices as the HIA encoder.

The theorem `PairSelect12.all_inputs` quantifies over every initial state
of the model. The comparison constructs a widened sum with complemented
second input and carry-in one. Its wrapped difference supplies the zero
flag. Unsigned carry means no borrow, including equality. Both input
registers can have arbitrary high halves. At entry to RET, the complete
X0 contains the zero-extended selected u32, PC has advanced eight bytes
modulo 2⁶⁴, and NZCV reflects the comparison. X1–X30, SP, vector registers
and data memory have their original values in the model.

[CrossPair.lean](CrossPair.lean) imports the two machine models.
`CrossPair.same_descriptor` allows different high halves on each ABI
when the low input words agree. The complete X0 and RAX return values
agree at their respective return instructions. The stronger
`CrossPair.classification` also covers pairs with different descriptors.
Equal inputs always yield the same value. In either unequal ordering,
each unsigned comparison selects a fixed operand. The two choices on
(0,1) and (1,0) therefore characterize the function. A disagreement on
either ordering supplies a counterexample using an explicit initial state.

## Replay

Use the project's trusted Lean 4.19.0 distribution, Python environment
and a clean checkout. From this directory, with the absolute path to
the Lean executable in LEAN, run the following commands.

```sh
"$LEAN" -j1 -DwarningAsError=true --run CheckPairSelect12.lean
python3 -I -B replay_lean12.py "$LEAN"
```

The first command checks the axiom reports and requires nine distinct
edits to fail at their intended theorem. These change the comparison,
signed-condition acceptance, bit 31, carry-in, carry on equality, operand
order, upper-half write, stack pointer and PC advance. The second command
matches all twelve proof literals to newly emitted HIA bytes, the Clang
reference and the archived cross-target matrix. It regenerates both proof
modules in a temporary directory, then checks one proposition per matrix
row. Lean must reject two additional statements that reverse a known
equality and a known inequality. The original matrix compared a verified source graph against one ARM
model. This replay compares the corresponding x86 and ARM machine models.

## Trust and scope

Lean checks each proof against definitions in these files and Init. The
reported dependencies are the standard propext, Classical.choice and
Quot.sound axioms or subsets. The model assumes the stated instruction
effects, little-endian fetch of the literal at a valid entry address, and
ordinary execution without asynchronous interruption or faults. Changes
outside the model, including system and security state, remain unmodeled.
The observation occurs before RET executes. The proof gives no return-target,
loader, executable-memory, device, timing or production-release guarantee.

The HIA source interpretation, actual encoder execution, binary extraction,
matrix provenance and matching Python checks remain separate trusted steps.
Rebuild [the matrix](README.md) for object, linked-image and emulator evidence.
The proof does not certify a general assembler or the correctness of every
HIA program.
