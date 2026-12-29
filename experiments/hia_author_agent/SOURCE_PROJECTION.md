# Pointwise check of the native source transposition

A [native size proposal](NATIVE_SIZE.md) moves argument tokens of
different lengths. A total byte count alone cannot establish whether
a comment, tab or argument was copied from the right place.
[native_projection.py](native_projection.py) tracks the original
position of each output byte for the fixed HIA copy operation.

## Replay

Use the [native size setup](NATIVE_SIZE.md) and the
[recent-result reader](RECENT.md) with the 586d7e1 Python package.
The proof driver requires the same pinned shared library as
[native_decision.py](native_decision.py). Generating the SMT text
and running the concrete controls do not require the solver.

```bash
set -euo pipefail
python3 -IB native_projection.py "$ROOT" "$NATIVE/native_size.hepta" --smt2 \
    | cmp - native-projection.smt2
python3 -IB native_projection.py "$ROOT" "$NATIVE/native_size.hepta" \
    | cmp - native-projection.json
python3 -IB qualify_projection.py "$ROOT" "$NATIVE/native_size" \
    "$COMMUTE/commute" "$RECENT/recent" | cmp - projection-controls.json
```

## Scope

The model takes a valid original source packet of at most 1 MiB.
It assumes a prefix of `h` bytes, a correct proposal table, a
selected bit, enough space for the table and the output, and
disjoint input, scratch and output views. For each site the argument
ranges satisfy `h ≤ a < b < c < d ≤ n`, where `n` is the input length.
Distinct sites have disjoint ranges. The control case where the bit
is clear must leave the corresponding source bytes intact.

The driver admits and pins the combined source and its three Core
functions. It symbolically interprets the proposal row stores, the
initial copy, the application step and two instances of the
`transfer` copy block. The second instance uses the revised offsets.
The [SMT script](native-projection.smt2) uses linear integer
arithmetic, with range obligations on the unsigned intermediates so
that wrap arithmetic agrees with those integer expressions.

For a selected site, let `A` be the left token, `B` the right token
and `G` the entire intervening byte range. The code must turn
`A G B` into `B G A`. For an arbitrary output byte, its origin is the
source address in the last copy that covered it. An untouched position
uses the initial whole-source copy. The pointwise queries check each
of the three pieces, the two unchanged sides, the empty selection
case and the two compositions with the inverse.

[The receipt](native-projection.json) records 22 unsatisfiable
counterexample queries and three satisfiable controls over 82
instruction instances. It covers the positions and bounds of the
record writes and reads, counter increments, nonoverlap of the
three consecutive copies, unchanged byte origins outside the edit,
exact byte origins within it and the inverse. Disjoint sites can be
composed because the copies read the original and each affected
interval retains its extent.

[The concrete controls](projection-controls.json) use all 144
ordered pairs of 12 identifier lengths between 1 and 128. They
generate expected source by spelling the identifiers directly,
independently of either position reader. Fourteen selections across
LF and CRLF exercise 888 exchanges, including sparse selections,
reversed order, UTF-8 comments and mixed whitespace. Reinspection
must leave exactly the unselected suggestions.

The arithmetic proof assumes correct typed views, width-preserving
casts and little-endian word transfers. It does not establish that a
scanner finds the intended sites or returns valid table contents.
The [independent comparison](RECENT.md) checks those claims for
particular inputs. No statement here proves the backend's machine
instructions or unrestricted program safety.
