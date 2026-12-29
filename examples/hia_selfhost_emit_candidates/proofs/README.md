# Symbolic checks for the self-hosted emission helpers

After the [native rebuild](../README.md), use the repository's pinned Z3
Python environment. Run from the source checkout. Both scripts read only
the three pinned HIA sources from the build.

```sh
proofs=examples/hia_selfhost_emit_candidates/proofs
python -I -B "$proofs/prove.py" "$WORK/native"
python -I -B "$proofs/negative.py" "$WORK/native"
```

The observer parses the actual HIA modules to verified Core. It follows
their operation and control flow, including short-output recursion via f25.
The interpreter handles a restricted instruction set with unsigned LP64
arithmetic, byte arrays and checked shifts. A failed memory bound stops the
current invocation before that access. All successful prefix stores remain
in the final arrays.

For each partition the solver must first find a possible input. It must
then decide every conditional and memory bound uniformly over that input
domain. Unsupported operations, ambiguous branches, unresolved loops,
timeouts or unknown answers fail the check. A separate query rules out an
uncovered capacity. The final query asks whether the actual return or a
byte anywhere in either complete output map can differ from an independent
bytewise model. The position of a possible difference is unconstrained.
The actual trap status must also equal the expected status.

| Helpers | Symbolic inputs and assumptions |
| --- | --- |
| f26 and f38 | Any u64 write value, offset and length. Four little-endian bytes in order, including any prefix before a bounds trap. |
| f39 | Any u64 offset and length. Four-byte little-endian result, zero extended. Short input traps. The split at eight bytes covers the optional masked load. |
| f45 and wrappers f23 and f24 | Separate mutable output and workspace. Arbitrary value, initial byte contents and 32-bit cursor. Workspace length at least 64, output length from 0 to 1 MiB. Phases 0, 1 and 2. Width 0 through 8 for f45, 8 and 4 respectively for its wrappers. |

Each of the three compilers passed 121 symbolic partitions. Of those, 48
returned and 73 reached the expected bounds trap. The negative controls
change a byte shift, the load mask and the width dispatch in well-typed
source. They must be rejected by disagreement with the model.

The observer models ordinary memory with exclusive mutable access. It
compares final arrays, return values and bounds traps. It does not check
intermediate observations by external devices, prove all callers satisfy
the assumptions, establish compiler refinement, or prove machine behavior.
The Python model, Core parser and solver remain trusted here.
