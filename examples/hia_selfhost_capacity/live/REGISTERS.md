# A direct HIA register backend with independent object checking

An agent may explicitly request this experimental Linux x86-64 SysV
backend after choosing the source graph. The [HIA program](registers.hia.inc)
reads ordered Core, determines operand lifetimes, allocates registers and
writes an ELF64 relocatable object. It requires neither an assembly
printer nor an external assembler or linker for emission. The standard
backend is unchanged. This experiment does not select or install code.

## Rebuild

From the repository root use Linux x86-64, Python 3.12 with the Hepta
dependencies, Z3 4.15.4 for the rules and GNU ld for the fixed call tests.
Use the second compiler from [FRAMES](../frames/bootstrap.sh).
The private directory below must be new.

```sh
set -eu
L=examples/hia_selfhost_capacity/live
P=python3
C=/absolute/path/to/frames/second/compiler
D=$(mktemp -d)
"$P" -IB "$L/grouped.py" "$C" --helper combine --format core < "$L/grouped.v4.fixture" > "$D/core"
"$P" -IB "$L/registers.py" "$C" --format receipt < "$D/core" > "$D/receipt"
"$P" -IB "$L/registers.py" "$C" --format object < "$D/core" > "$D/reduce.o"
for suite in register_rules register_runs register_checks
do
  "$P" -IB "$L/$suite.py" "$C" > "$D/$suite.json"
  cmp "$D/$suite.json" "$L/$suite.json"
done
```

[The driver](registers.py) assembles a pinned emitter by joining the
register source with the string routines of [share.hepta](share.hepta)
and the [object writer](../../../experiments/hia_multi_leaf/native/object.hepta).
The 29,540-byte tool has SHA-256
`f940ad7be2725bed57d327cec06d93d5ad2dd401792b0d059c4017a481bade27`.
The driver checks public Core admission, types, structure, length and the
tool identities. It passes the exact Core in canonical member order,
without offsets, register assignments or instruction templates. Request
only a receipt or the verified object. Neither mode calls the submitted
function. Unaccepted requests have status 2 and no object output.

## Contract and proof boundary

- One v8 public function, 1–6 parameters and a single return, one common
  u8, u32, u64 or 64-bit usize type, one pure block, 1–8,192 operations,
  input and ordered representation each at most 1 MiB. The driver also
  limits names and wire encoding. Only wrapping add, subtract, multiply
  and binary bitwise AND, OR, XOR are admitted.
- Scan definitions and last uses, including the return. On the second
  pass reuse a dying left input, otherwise occupy a free caller-saved
  register. No operation reordering, callee-saved registers, stack,
  memory operands, calls or control flow within the body. The nine
  available registers are RAX, RCX, RDX, RSI, RDI, R8–R11. This policy
  can refuse a graph which a different allocator could handle.
- [The checker](machine.py) independently reconstructs every byte of the
  ELF envelope including symbol, section sizes and empty relocation
  section. It decodes the exact instruction stream. Parameter i starts
  in its ABI register with ID −1−i. A copy preserves an ID. Each
  arithmetic instruction must read the two IDs of the next source
  operation, in order, and produces its operation ID. The final RAX
  ID must match the return and the width-specific return sequence must
  match exactly. By induction the low w bits of each live value agree
  with its source node. [The local bit-vector rules](register_rules.py)
  justify low-bit projection and zero extension for these operations.
- [21 rules](register_rules.json) check unsatisfiability of a difference
  for all operands, including arbitrary upper bits. Five deliberately
  incorrect statements admit counterexamples. The Python checker, the
  opcode and ABI model, the public verifier, the toolchain used to run
  these checks and the machine remain assumptions. No theorem here
  establishes arbitrary x86 behavior, whole-process safety, or a proof
  about arbitrary linked or deployed images.

## Results

[The generated suite](register_runs.json) matched byte for byte on Xeon
and Ryzen hosts. On each, 168 programs (126 distinct objects) contributed
45,092 operations and 540 register moves. There were 1,344 calls with
interpreter comparisons, plus 1,280 calls to standard objects. The test
[reads loaded function text](register_runs.py) before and after calls.
For the 160 programs also emitted by FRAMES, total text shrank from
288,667 to 39,504 bytes. Eight more were accepted by this path. Four
separate pressure cases were declined by this path and emitted by FRAMES.
The ordinary object has no register-trace certificate from this test.
These sizes do not measure latency or throughput.

[Further checks](register_checks.json) also matched on both hosts. The
[driver](register_checks.py) exercises 393,216 u8 calls per host over the
full two-argument domain of each operation, checks eight functions
returning earlier inputs, rejects 16 different well-typed source claims
for the same objects and tests the command boundary. Only fixed test
products are linked and called.

In the [grouped case](GROUPED.md), two records contain 124 scalar
arguments. The private call expansion and the decoded object share
the same 123-operation trace
`b9113a34fbbc4c12a125730c99faf698ae34743ec689df2bee7455bf978e6dec`.
The new text takes 373 bytes with one move, down from 2,223 bytes in the
ordinary object. The complete new object takes 1,040 bytes. Both forms
of Core and the machine function agree on all eight input pairs.
