# Checked stack fallback for the straight-line HIA emitter

The [register-only CLI](REGISTERS.md) stays register-only. Use
[pressure.py](pressure.py) with an explicit stack limit to permit the
second HIA emitter. Both use the same source profile and public ABI.
A caller offering zero bytes gets no memory operands in the function
body. The return instruction always uses the ordinary SysV return slot.

## Selection and emission

1. Count last reads from the admitted expression trace, including the
   final return. For each operation count live values and a destination
   when the left input survives. This demand is specific to the current
   left-to-right, two-address strategy.
2. At demand up to nine, select the original register object. Otherwise
   use [the spill program](spill.hia.inc) if a positive budget was offered.
   The builder inserts these routines into the pinned register source,
   reserves R10 and R11, and inserts the final stack restoration. FRAMES
   directly emits a 34,376-byte HIA executable. The host provides only
   ordered Core to this executable.
3. Seven registers hold long-lived values. A fresh overflow result in R10
   is pushed one word at a time. Later operations may load the value
   using RSP plus a nonnegative displacement. If the left operand dies on
   this instruction, its register or slot can be reused. Other dead stack
   slots are retained up to return. This choice simplifies validation
   and can consume more stack than an allocator recycling every dead slot.
4. [The independent checker](machine.py) tracks the SSA identity in every
   register and every initialized word. It admits only the specified
   RSP addressing form within already allocated aligned words. Each
   push must preserve the explicit budget. A single exact restoration
   must end the body before the width-specific return. The checker also
   binds the full ELF envelope, operation order and returned value as in
   [the original path](REGISTERS.md). A declined check yields no object
   and cannot implicitly switch to another backend.

The caller must offer a private, contiguous, readable and writable stack
below entry RSP. The maximum accepted offer is 65,536 bytes. Each of at
most 8,192 operations may push at most one word. The checker binds the
actual high-water mark. The return address, operating system, linked
image, exception unwinding, asynchronously shared state and stack
provisioning outside the function remain caller and platform obligations.
The new emitter produces leaf functions without unwind metadata.

## Model and tests

[The local bit-vector and array checks](spill_rules.py) use symbolic byte
memory and 64-bit addresses, with entry RSP far enough from the ends of
the address space. They justify the stack indexing relation, an existing
word's address after a push, little-endian load after store, preservation
of a different word and the return address, and restoration of RSP.
[The results](spill_rules.json) include nine unsatisfiable difference
queries, a feasible nonempty case and two deliberate errors with
counterexamples. Together with the [integer projection rules](register_rules.json)
they support the instruction model. They do not mechanize the decoder
or establish semantic correctness of the surrounding runtime.

The [functional suite](pressure_runs.py) varies arity-six computations
over the four word types, with sliding live sets, randomized pairings,
repeated operands and returns of earlier values. It compares each result
with the interpreter and the ordinary backend and reads the loaded
candidate text before and after all calls. All products are fixed test
cases. Neither user-facing emitter invokes its submitted function.

[Results](pressure_runs.json) cover 256 source cases, 192 distinct objects,
53,684 operations and 2,048 calls on each of the new, ordinary and
interpreter paths per host. Sixty cases retain the register route.
All 196 cases outside the nine-register policy take the checked spill
route. Demand reaches 515 and observed frames range from 24 to 4,064
bytes. The verifier accepts every exact frame budget and declines each
one-byte-short budget. The CLI also checks the original ten-value example
at 0, 23, 24 and 65,536 bytes. The last two produce identical bytes.
Aggregate candidate text is 996,292 bytes versus 1,354,693 bytes.
No timing or universal speedup follows from these size comparisons.

### Boundary of the operation profile

[The limit test](pressure_limit.py) reaches the full 8,192 operations
on two u64 programs. One holds a running sum and requires two registers.
The other retains a 4,096-term level before a reduction and requires
4,097 values at peak. It pushes 4,090 words, with a 32,720-byte frame.
[The receipts](pressure_limit.json) matched on Xeon and Ryzen. On each
host all 16 calls agree with both a closed formula and the interpreter.
In both cases an extra operation still fits the input byte limit and
is rejected specifically by the operation budget. The exact stack
budget passes and one byte less is rejected for the wide case.

## Replay

Use the [same environment and paths](REGISTERS.md) and a fresh working
directory D. The two register-only replays must be unchanged.

```sh
set -eu
for suite in spill_rules pressure_runs pressure_limit register_runs register_checks
do
  "$P" -IB "$L/$suite.py" "$C" > "$D/$suite.json"
  cmp "$D/$suite.json" "$L/$suite.json"
done
"$P" -IB "$L/pressure.py" "$C" --max-stack 4096 --format receipt < "$D/core"
```
