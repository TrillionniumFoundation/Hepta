# Remove total arithmetic outside the returned expression

This is an explicit, experimental source transformation before the
[checked pressure backend](PRESSURE.md). The decision to run the
transformation belongs to the caller. It operates only on the restricted
single-block, single-export, homogeneous unsigned v8 profile in
[REGISTERS.md](REGISTERS.md). Every original instruction must be total,
effect-free and one of the six admitted binary operations.

## Reproduction

Use the repository root, Python 3.12, the package dependencies and the
same trusted FRAMES compiler as the register tests. The fixed execution
suite needs Linux x86-64 SysV and GNU ld. D is a fresh directory.

```sh
set -eu
L=examples/hia_selfhost_capacity/live
C=/absolute/path/to/frames/second/compiler
D=$(mktemp -d)
python3 -IB "$L/prune_runs.py" "$C" > "$D/runs.json"
cmp "$D/runs.json" "$L/prune_runs.json"
python3 -IB "$L/prune.py" "$C" --max-stack 0 --format receipt < "$L/prune.v8.fixture"
python3 -IB "$L/prune.py" "$C" --max-stack 0 --format core < "$L/prune.v8.fixture"
python3 -IB "$L/prune.py" "$C" --max-stack 0 --format object < "$L/prune.v8.fixture" > "$D/selected.o"
```

[The CLI](prune.py) returns a single artifact on stdout after checking
the full transformation. It does not link or run the submitted function.
The example has an unused XOR between an addition and a multiplication.
Its compact ordered output has SHA-256
`b81511c080fdfa604dda2e899b717940dd8239150d1bab7b8d9cdb2a17df5700`.

## Algorithm and proof boundary

[HIA](prune.hia.inc) reads ordered Core without a host liveness map.
The builder reuses the pinned register parser and source-copy routines.
The compiler emits a 13,840-byte editor. The editor marks the returned
definition, walks operations backwards to mark both inputs of each
needed result and copies marked operations in order. The original
signature and return spelling are retained.

Inductively each marked node reads parameters or earlier marked
definitions. Removing the others preserves the value of every retained
node because all omitted operations terminate, perform no effects and
cannot trap. This argument applies to mathematical program results under
the word model. Resource use, interpreter step budgets and timing can
change. The driver separately projects the source via a name worklist,
compares the exact expected output, admits it again, checks reachability
on numeric node IDs and compares the reduced trace with the machine trace.

If the return is a parameter, no arithmetic remains. A separate
29,436-byte HIA emitter skips the instruction-collection step and uses
the original ABI return and ELF writer. The driver checks the complete
object against the selected argument register and exact width extension.
This path is reached only after the complete source checks. An arbitrary
zero-operation body is outside the input profile.

## Evidence

[The fixed suite](prune_runs.py) produced identical [receipts](prune_runs.json)
on Xeon and Ryzen. Per host, 220 cases cover four word types, all six
argument positions, earlier intermediate returns and randomized reduction
graphs. The original and transformed machine functions each ran 1,760
times, with 3,520 interpreter evaluations. Forty cases retained all their
operations. Four checked arithmetic controls raised overflow even though
the result was unused. The pass rejected all four. Eight semantically
different traces were also declined.

| Metric | Before | After |
| --- | ---: | ---: |
| Arithmetic nodes | 26,136 | 12,560 |
| Total text bytes | 436,619 | 216,679 |
| Functions requiring private stack | 208 | 32 |

Eighty-four results directly select parameters. In the largest reduction
only one of 1,098 operations affected the return, shrinking 20,035 text
bytes to ten. This is a deliberately constructed case. The mix of dead
operations is not a corpus estimate and no wall-clock claim follows.
