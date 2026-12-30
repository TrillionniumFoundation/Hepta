# Masked byte scans on Linux x86-64

[This replay](check.py) covers the 768 fixed `both` functions in the
[HIA scan experiment](../hia_mask_scan/products.json). The model assumes
a SysV caller, a stable readable slice of 0 through 65,535 bytes, AVX-512F,
AVX-512BW, POPCNT and operating-system support for the required register
state. It counts bytes equal to a chosen unsigned byte and bytes whose two
high bits differ from `10` in binary. The latter is a byte test independent
of whether the input is valid UTF-8.

[The record](result.json) contains the text identities, offsets, checked
rules and proof dependencies. All offsets count bytes from the start of
`.text`. The low byte of the needle immediate is at offset 60.

| WORDS | Bytes per group | Code bytes | Instructions | Masked load offset | Needle choices |
|---|---:|---:|---:|---:|---:|
| 1 | 64 | 222 | 60 | 168 | 256 |
| 2 | 128 | 342 | 84 | 288 | 256 |
| 4 | 256 | 442 | 102 | 388 | 256 |

## Evidence

1. [The decoder](decode.py) assembles the pinned [GNU reference](../hia_mask_scan/oracle.S)
   for every pair of parameters. It checks the ELF64 function, absence of
   text relocations, every instruction encoding, immediate, register,
   mask, branch target and compressed load displacement against the three
   exact function layouts. It also cross-checks instruction boundaries
   and mnemonics with GNU objdump on both sets of retained samples.
   The family digest hashes successive records of the one-byte needle
   and the raw SHA-256 of the corresponding text, in increasing needle order.
2. The HIA side uses the three retained `vN.o` objects for needle 10.
   The replay reconstructs each family's other object bytes in memory by
   changing the single immediate byte. It recreates the 768 requests
   and the complete ordered request, object and text digest ledger.
   That digest must match the pinned producer receipt. All 768 text
   sections must independently equal the GNU assembly products. This
   check reads the emitter identity and never runs generated native code.
3. [The local model](obligations.py) checks 37 Z3 obligations. All
   assumptions must be satisfiable. `VPCMPB` predicate 5 is signed
   greater-than-or-equal. Its threshold `0xc0` represents −64, so it
   excludes exactly bytes 128 through 191. With 1 through 63 bytes
   remaining, the x86 shift and decrement sequence sets exactly those
   bits in `k3` whose lane number is below the remaining length.
   The zero-masked load and both masked comparisons exclude all other
   lanes, including when the needle is zero. A remainder of zero
   skips the tail. Length 64 goes through a full load.
4. The model checks the wrapper statuses, relative and absolute read
   intervals, mask population bounds, individual 32-bit additions,
   pointer progression, remaining length and packing into zero-extended
   RAX. Seven deliberately false claims have counterexamples. Seven
   altered instruction streams also fail the offline decoder.
5. [The Lean model](MaskCounts.lean) proves ten theorems. It constructs
   a 64-bit predicate mask as a list of lane bits and proves that its
   population equals the count on the active prefix. Induction over the
   chosen vector group and remaining input proves that each result fits,
   the low 16 bits equal the needle count, the high 16 bits equal the
   second count and the result is less than 2³². The checker builds
   with trust level zero, rejects warnings and restricts theorem
   dependencies to Lean's standard `propext`, `Quot.sound` and
   `Classical.choice`.

## Boundary

The mapping from the checked instruction grammar to Z3 and from the local
obligations to the Lean recurrence is explicit and manually specified.
Lean has no model of the complete x86 instruction set or the HIA compiler.
The memory conclusion relies on the architectural rule that inactive
`VMOVDQU8` mask lanes perform no data access, and the rule that masked
comparisons write zero to disabled result bits. The proof checks where
those masks are applied and which lanes are enabled. It does not verify
hardware fault suppression, speculative behavior, cache traffic,
concurrency, the linker or deployment on a particular device. The
checker, solver, GNU tools and Lean distribution remain trusted.

## Replay

Use the pinned project interpreter with `z3-solver==4.15.4.0`, Debian
GNU binutils 2.44 and the project's Lean 4.19.0 checker. `ROOT` is
the trusted Hepta tree containing `formal/toolchain-lock.json` and
`formal/proof-dependencies.txt`. `LEAN` is the Lean binary. `OBJECTS`
is the private output of [the mask producer](../hia_mask_scan/check.py)
containing `mask` and `v1.o`, `v2.o` and `v4.o`. Pass `--scan DIR`
and `--mask DIR` if the two experiments are outside the sibling
directories `hia_agent_scan` and `hia_mask_scan`.

~~~sh
set -eu
D=experiments/hia_mask_model
"$PYTHON" -IB "$D/check.py" "$ROOT" "$LEAN" "$OBJECTS" > replay.json
cmp replay.json "$D/result.json"
~~~

The replay uses temporary storage and needs no AVX-512 host CPU.
