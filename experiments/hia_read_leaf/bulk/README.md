# One iteration of the measured x86-64 token loop

[prove.py](prove.py) rebuilds the [measured object](../results/measurements.json)
from the HIA source generator and [Agent plan](../results/plan.json).
It checks the object, Core and text digests before decoding. Its own small
decoder reads the object text bytes directly. It needs no disassembler or
producer instruction trace. No bytes supplied by callers are executed.

The byte interval [308, 904) contains 127 instructions, including the 117
on the back edge and ten in the alternate successor shuffle. The [solver
record](proof.json) includes 15 unsatisfiable negations. At entry assume
RSI is the index and the slots at RBP minus 56, 48, 72 and 80 contain
the input pointer, length, count and previous character mask. All are
arbitrary 64-bit values. Each accessible eight-byte word is arbitrary.
The frame is live and disjoint from the readable input, whose address
range must be valid without wrapping for physical execution.

* The two unsigned guards trap exactly for an out-of-bounds eight-byte
  read. Both jump to offset 6721 before the read. The one read on the
  other path uses the address in the Core semantics. The frame write
  set is checked separately and excludes the input descriptor.
* For an admitted load, both implementations choose the same edge.
  At the back edge all five input words are re-established. On exit
  the descriptor in slots -192 and -184 and RBX, R12, R13, R14, R15
  match the seven machine words for the Core partial block.
* Trap, loop, and exit conditions are each satisfiable. Nine changes
  to instructions yield satisfiable disagreement queries. Five further
  changes fail the restricted structural decoder. Neither group is run.

[lanes.py](lanes.py) also checks the intended prefix rule without using the
machine decoder. With an incoming byte whose top bit records an open name,
compare all eight lanes to ASCII tests for letters, underscore, decimal digits,
dot, space, line feed and the fast punctuation set. Count new tokens up to
the first unsupported byte. That byte and the remainder are deferred to
the other blocks. The [32 checks](lanes.json) include the stop position,
continuation into the next word and a separate all-input multiplication
lemma for summing eight single-bit counters. Only the high bit of the
outgoing carry has lexical meaning. The other bits can vary.

From this directory with the repository Python dependencies and Z3 4.15.4,
replay both and compare against the recorded results.

```sh
set -eu
out=$(mktemp -d)
python -I -B prove.py > "$out/proof.json"
python -I -B lanes.py > "$out/lanes.json"
cmp proof.json "$out/proof.json"
cmp lanes.json "$out/lanes.json"
```

These are conditional bit-vector checks for one object and two edges.
The trust base includes the checked Core, manually reviewed entry and
successor locations, the Python models, instruction semantics and Z3.
The proof ends at the branch destinations. It does not establish the
entry invariant in the prologue, the behavior of the trap handler,
the other lexer blocks, the ABI wrapper, the linker or the loader.
