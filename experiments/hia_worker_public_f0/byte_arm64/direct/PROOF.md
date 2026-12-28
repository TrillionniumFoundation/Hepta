# AArch64 translation validation for the direct byte-graph backend

The recorded run validated all 62 saved images from `rebuild.py`. It decoded
2,996 function-body words and checked 1,037 instance obligations plus 28
shared stack lemmas. The 19 result-producing operations include calls. The
corpus has 63 call sites, 40 conditional branches, 29 jumps and 146 returns.

## Replay

Use Python with `z3-solver==4.15.4.0` and `unicorn==2.1.4`. The corpus
driver imports the existing rebuild helpers, which import Unicorn. Only
the original rebuild performs emulation. The validator uses Z3 and Python.
From the Hepta root, set `SEED` to the absolute path of the previously
qualified standalone seed. The first command sequence creates fresh outputs.

```sh
directory=experiments/hia_worker_public_f0/byte_arm64/direct
work=$(mktemp -d)
python3 -B "$directory/rebuild.py" --seed "$SEED" --output "$work/images" > "$work/rebuild.json"
cmp "$work/rebuild.json" "$directory/rebuild.json"
```

Given those existing outputs, the remaining commands only read evidence and
run local checks. Each of the 62 names must have its original `.wire`,
`.elf` and `.out` in the images directory. The replay reassembles the v9
inputs and checks the saved output digests from the pinned rebuild.

```sh
python3 -B "$directory/prove_a64.py" --images "$work/images" > "$work/validation.json"
cmp "$work/validation.json" "$directory/a64proof.json"
python3 -B "$directory/test_a64proof.py" -v
```

For one in-memory result, add the direct directory and the Hepta root to
the import path. Call `a64proof.verify_program(program, image)` with the
original verified v9 graph and immutable ELF bytes. This entry readmits
the graph and reconstructs the canonical input. The lower-level
`a64proof.verify(wire, image)` establishes correspondence only to the
supplied typed wire. Both fail on a counterexample, unsupported encoding,
timeout, unresolved solver query or malformed input. Errors must propagate.

## What is checked

The validator compares all 256 envelope and harness bytes against the fixed
layout after separately checking both ELF segment sizes. It decodes every
remaining little-endian word and consumes the entire body in record order,
including unselected paths. Each allowed encoding fixes the relevant
register fields. The decoder extracts immediates, offsets and conditions
from the image. It never invokes either emitter.

Each block starts with arbitrary well-typed inputs. A live stack slot stands
for an arbitrary canonical unsigned byte or boolean. For each defining
operation the source side uses 8-bit or 1-bit arithmetic. The instruction
side uses 32-bit data paths, including carry and zero flags from a 33-bit
addition for comparisons. The result must equal the zero-extended source
value, including all high bits, prior to the next fresh-slot abstraction.
The abstract state permits values beyond those reached on the 256 test
inputs. The check also requires the canonical template when two encodings
agree on all admissible values.

The validator sign-extends actual branch immediates at the instruction PC,
checks both conditional destinations and the exact argument slots, and
binds every call to its designated function entry. A call uses a typed
uninterpreted function to compare arguments and results for any pure callee.
All callee bodies undergo the same checks. Strict forward edges allow this
induction to start at the leaves. Static checks enforce the BL continuation,
saved X30, matched SP updates and return sequence.

Stack lemmas cover a 16-byte-aligned incoming SP with sufficient writable,
non-overlapping stack space. They establish separation of up to four
128-byte frames and preservation of the link at offset 120 for every
32-bit store to any of the 27 local slots. The largest entry bound is
512 bytes, excluding the caller. The validator rejects uninitialized reads.
Z3 checks a disjunction of counterexamples per image and a separate shared
stack query. Only unsatisfiability permits a successful report.

The replay includes 41 negative controls outside the original-image hash
gate. Z3 finds counterexamples for 26, including a branch to another valid
block, a call into a body and changed arithmetic. Structural or canonical
checks reject the remainder. The unit tests also flip each of 1,952
function-body bits individually across three images.

## Limits

The trusted base includes v9 admission, the wire normalizer and type checker,
the handwritten decoder, the compositional proof rules, the Python runtime
and Z3. The report records a reproducible solver run. It contains no
independently checked proof certificate. The theorem assumes ordinary
little-endian AArch64 instruction semantics, properly typed entry arguments,
a valid caller return address, separate immutable code and an available
stack. It excludes faults, concurrent interference and side channels.
The fixed caller, syscalls, loader, source normalization, and the correctness
of the emitter on other inputs remain outside the theorem. This check grants
no execution or release authority.
