# Flat callee steps and stack composition

The [entry checker](HIA_SELFHOST_FLAT.md) covers the wrapper and f0 of
the original B2 image used in the B3 invocation. This extension checks
every block of the remaining 125 functions. It uses a fresh run of the
prerequisite checks on the same checkout and original image. The checker
itself does not load or execute a compiler entry.

## Local correspondence

For each of the remaining 1,468 blocks the input relation pairs its
live Core parameters with concrete frame offsets. Every buffer has at
most 1 MiB, with a nonzero base and a nonwrapping extent when nonempty.
Loans are pairwise disjoint. A mutable output can become a callee's only
mutable argument. Booleans are canonical. Other scalar inputs range over
all u64 values. No parser reachability or loop progress is presumed.
One satisfiable query checks that the domain is inhabited. A second
query rules out a difference on any input in this domain.

The checks cover 196 dynamic trap guards, 143 CMOV selections and three
constant fills outside f0. For a short guard followed by UD2 the verifier
checks the exact live condition and the byte array at the abort point.
This includes stores before a later failure. It checks the address, width
and direction of each byte and word access. A constant valid shift needs
no runtime guard. A variable shift must match its original Core guard.
On an outgoing edge the active branch, byte array, argument words and
destination domain must agree. At a normal return the result slot and
its value must agree.

## Calls and stack

Each reached call compares its target, complete argument tuple, path
condition and pre-call memory. The local continuation must hold for
every common result and byte array returned by that callee. This is
the induction hypothesis for the callee, with a matched abort ending
the caller immediately. The 1,764 calls outside f0 and all 50 f0 calls
have a checked callee body and satisfy its input domain, including the
24 interfaces that the earlier caller check left open. No unverified
external callee is used.

At f45.b10 the last Core operation calls f45 and returns its result
unchanged. The flat image transfers to b0 in the same frame. The check
compares every outgoing word and the pre-call byte array at that jump.
The incoming result pointer remains intact. This is a tail transfer
with no stack growth.

The direct CALL graph is acyclic after this lowering. Its maximum stack
use is 69,784 bytes below the public entry RSP. The bound sums the
wrapper's saved frame pointer and local area, the CALL return address
and saved frame pointer for each hidden function, and each original
probed frame size. The model assumes 70 KiB of fresh, mapped, disjoint
stack, valid SysV AMD64 entry alignment, immutable separate code and no
external interference or resource failures. The verifier checks the
argument and result areas against all live slots. A frame lemma proves
alignment and separation under the computed depth.

Under this model the local checks compose along finite Core executions.
A matched normal result or a matched terminal abort is independent of
whether the source is accepted. These checks alone establish neither
termination on arbitrary initial states nor normal return or correctness
of the emitted programs. The checker grants no release authority.

## Controls

Six separate single-byte changes require solver witnesses of a mismatch.
They alter the parser fill value, the condition tested before CMOV,
the shift limit, the word load width guard, the order of stored bytes
and the tail-call count. The in-memory changes preserve instruction
lengths and opcode classes. Original files remain unchanged.

## Reproduction

Use a clean checkout and private output directories. Set BOOTSTRAP to the
retained `qualification.evidence` directory and prepare the two supplied
original pairs as in the seed entry checks.

```sh
tool=tools/qualify_hia_selfhost_flat_bodies.py
head=$(git rev-parse HEAD)
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --bootstrap-directory "$BOOTSTRAP" \
    --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --bootstrap-directory "$BOOTSTRAP" \
        --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_flat_bodies \
    tests.test_hia_selfhost_flat \
    tests.test_hia_selfhost_fill \
    tests.test_hia_selfhost_seed_entry tests.test_hia_selfhost_tables \
    tests.test_hia_selfhost_progress tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```

Each trial adds 2,976 query replays to the 6,651 prerequisites.
The report `flat-bodies.json` binds `flat.json`, the original identities,
per-function effect and stack counts, all solver inputs and the controls.
