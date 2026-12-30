# Local conditions for the four-way histogram machine code

This independent [reader](decode_lanes.py) and [Z3 check](prove_lanes.py)
cover the reachable body of the private x86-64 histogram function from the
[four-way experiment](../hia_leaf_lanes/README.md). Both the ELF object and
the linked shared library must match the [measurement](../hia_leaf_lanes/results.json)
by SHA-256. The checker imports neither the HIA assembly frontend nor its
machine emitter.

The two files contain the same 746 reachable bytes starting at the first
instruction of `__hia_native_fn_0`. Their SHA-256 is
`d06f02ef9d5822ad3cf70382d01c05f3b7a057a05c4dd474ac315fb0058e8ec3`.
The reader checks executable placement, excludes overlapping relocations,
matches the exact instruction forms, decodes the relevant immediates and
operands, and checks each relative branch. Both normal and error returns
restore saved registers. The final jump returns to the loop header, leaving
the trailing abort stub unreachable.

## What the [record](checks.txt) establishes

Each of 28 local obligations required satisfiable premises and an unsatisfiable
counterexample query. Ten after-digest mutations were rejected. They cover
bad capacity, branch targets, stack offsets, loop strides, byte displacements,
wrong increments and the merge condition. Repeated probes reuse only results
for identical formulas already discharged in the same process.

The argument tracks one arbitrary bin. Its index ranges from 0 through 255.
Disjoint scaled addresses ensure that an update of a different bin leaves
this one unchanged. The checked index and address conditions allow valid
unaligned buffers.

1. The entry accepts exactly a 2,048-byte output and zero seed. The initial
   scan index is zero. Both return words are checked in the reader.
2. The two stack probes cover the 6,192-byte frame. Three 2,048-byte private
   arrays end before its 48 bytes of saved state. At index `j` of the zero
   loop, lower private bins are zero. The checked increment reaches 256.
3. The aggregate for the selected bin is the public value plus its private
   counters modulo 2^64. Each decoded eight-byte body updates this aggregate
   by the number of matching input bytes. The ordinary unrolled body and
   scalar tail use only the public bin. The input is a symbolic byte array.
   Each successful loop guard ensures the accesses fit, and each step strictly
   decreases the unsigned number of remaining bytes.
4. At merge index `j`, the public bin equals the aggregate for lower indices.
   Higher bins and the current bin still need their private contributions.
   Skipping a zero delta preserves this invariant. The exit at 256 leaves
   every public bin updated. The remaining scalar exit requires index equal
   to input length.

## Limits

The local formulas and their composition rely on the hand-written instruction
interpretation, x86-64 unsigned semantics, Python, Z3 and the pinned ELF
layout. The argument assumes a correct private call frame, valid disjoint
input, output, stack and return storage, ordinary memory with no concurrent
access, and non-wrapping address ranges. The existing wrapper supplies a
chunk limit of 1 MiB. The checker does not prove the wrapper, loader, library,
arbitrary HIA programs, compiler correctness or end-to-end machine refinement.
These conditions leave the experimental qualification flags unchanged.

## Replay

From the repository root, use Linux x86-64, Python 3.11 or later, the recorded
toolchain for byte-identical linkage and a Python environment with
`z3-solver==4.15.4.0`. The producer writes a new directory. With the original
two files already present, only the second command is needed.

```sh
out=$(mktemp -d)
python3 -IB experiments/hia_leaf_lanes_verify/rebuild.py "$out/images"
python3 -IB experiments/hia_leaf_lanes_verify/prove_lanes.py "$out/images"
```

A different linker may change the shared library digest even if the checked
loop remains the same. The checker rejects any such image.
